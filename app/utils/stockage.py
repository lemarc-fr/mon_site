"""
stockage.py — Fichiers du drive et des films, sur le disque ou dans Cloudflare R2.

Les deux classes ont la même interface. Les chemins sont relatifs, séparés par « / »
("" pour la racine). R2 n'a pas de vrais dossiers : un dossier existe tant qu'un fichier
s'y trouve.
"""

import mimetypes
import os
import time
import zipfile

from flask import current_app

TAILLE_BLOC = 1024 * 1024
DUREE_LIEN = 6 * 3600  # validité des liens signés : de quoi regarder un film en entier
DUREE_CACHE = 60  # secondes pendant lesquelles la liste des fichiers de R2 est gardée

mimetypes.add_type("text/vtt", ".vtt")


class CheminInterdit(Exception):
    """Chemin qui sort du dossier servi."""


class QuotaDepasse(Exception):
    """L'envoi ferait dépasser R2_QUOTA_GO."""


def _type_mime(rel):
    return mimetypes.guess_type(rel)[0] or "application/octet-stream"


class StockageLocal:
    distant = False

    def __init__(self, base):
        self.base = os.path.realpath(base)

    def _absolu(self, rel):
        chemin = os.path.realpath(os.path.join(self.base, rel))
        if chemin != self.base and not chemin.startswith(self.base + os.sep):
            raise CheminInterdit(rel)
        return chemin

    def est_dossier(self, rel):
        return os.path.isdir(self._absolu(rel))

    def est_fichier(self, rel):
        return os.path.isfile(self._absolu(rel))

    def lister(self, rel):
        """[(nom, est_dossier)] du dossier, dans un ordre quelconque."""
        chemin = self._absolu(rel)
        return [(nom, os.path.isdir(os.path.join(chemin, nom))) for nom in os.listdir(chemin)]

    def fichiers(self, rel):
        """Chemins de tous les fichiers sous un dossier, sous-dossiers compris."""
        for racine, _dossiers, noms in os.walk(self._absolu(rel)):
            for nom in noms:
                chemin = os.path.join(racine, nom)
                yield os.path.relpath(chemin, self.base).replace(os.sep, "/")

    def dossiers(self):
        """Tous les dossiers, racine exclue."""
        for racine, noms, _fichiers in os.walk(self.base):
            for nom in noms:
                chemin = os.path.join(racine, nom)
                yield os.path.relpath(chemin, self.base).replace(os.sep, "/")

    def lire(self, rel):
        """Contenu du fichier, bloc par bloc."""
        with open(self._absolu(rel), "rb") as f:
            while bloc := f.read(TAILLE_BLOC):
                yield bloc

    def chemin_local(self, rel):
        return self._absolu(rel)

    def supprimer(self, rel):
        chemin = self._absolu(rel)
        if os.path.exists(chemin):
            os.remove(chemin)


class StockageR2:
    distant = True

    def __init__(self, client, bucket, prefixe, quota=None):
        self.client = client
        self.bucket = bucket
        self.prefixe = prefixe  # « drive/ » ou « films/ »
        self.quota = quota  # octets, pour tout le bucket
        self._cache = (0.0, [])

    def _cle(self, rel):
        rel = rel.replace("\\", "/").strip("/")
        if any(partie in ("..", ".") for partie in rel.split("/")):
            raise CheminInterdit(rel)
        return self.prefixe + rel

    def _cle_dossier(self, rel):
        cle = self._cle(rel)
        return cle if cle.endswith("/") else cle + "/"

    def _objets(self, prefixe):
        """(clé, taille) de tous les objets : une requête facturée pour 1 000 objets."""
        pages = self.client.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=prefixe
        )
        for page in pages:
            for objet in page.get("Contents", []):
                yield objet["Key"], objet["Size"]

    def _cles(self):
        """Clés du stockage, gardées DUREE_CACHE : parcourir le drive ne coûte presque rien."""
        expiration, cles = self._cache
        if time.monotonic() >= expiration:
            cles = [cle for cle, _ in self._objets(self.prefixe) if not cle.endswith("/")]
            self._cache = (time.monotonic() + DUREE_CACHE, cles)
        return cles

    def est_dossier(self, rel):
        if not rel.strip("/"):
            return True
        prefixe = self._cle_dossier(rel)
        return any(cle.startswith(prefixe) for cle in self._cles())

    def est_fichier(self, rel):
        from botocore.exceptions import ClientError

        cle = self._cle(rel)
        if cle.endswith("/"):
            return False
        try:
            self.client.head_object(Bucket=self.bucket, Key=cle)
        except ClientError as e:
            if e.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return False
            raise
        return True

    def lister(self, rel):
        prefixe = self._cle_dossier(rel)
        entrees = set()
        for cle in self._cles():
            if cle.startswith(prefixe):
                nom, separateur, _reste = cle[len(prefixe) :].partition("/")
                entrees.add((nom, bool(separateur)))
        return list(entrees)

    def fichiers(self, rel):
        prefixe = self._cle_dossier(rel)
        for cle in self._cles():
            if cle.startswith(prefixe):
                yield cle[len(self.prefixe) :]

    def dossiers(self):
        vus = set()
        for fichier in self.fichiers(""):
            dossier = os.path.dirname(fichier)
            while dossier and dossier not in vus:
                vus.add(dossier)
                yield dossier
                dossier = os.path.dirname(dossier)

    def lire(self, rel):
        reponse = self.client.get_object(Bucket=self.bucket, Key=self._cle(rel))
        yield from reponse["Body"].iter_chunks(TAILLE_BLOC)

    def supprimer(self, rel):
        self.client.delete_object(Bucket=self.bucket, Key=self._cle(rel))
        self.oublier_cache()

    def oublier_cache(self):
        self._cache = (0.0, [])

    def lien(self, rel, telecharger=False):
        """Lien direct vers R2, valable DUREE_LIEN : les octets ne passent pas par Flask."""
        params = {
            "Bucket": self.bucket,
            "Key": self._cle(rel),
            "ResponseContentType": _type_mime(rel),
        }
        if telecharger:
            from urllib.parse import quote

            nom = quote(os.path.basename(rel))
            params["ResponseContentDisposition"] = f"attachment; filename*=UTF-8''{nom}"
        return self.client.generate_presigned_url("get_object", Params=params, ExpiresIn=DUREE_LIEN)

    def verifier_quota(self, taille):
        """R2 n'a pas de plafond de dépense : c'est le site qui refuse les envois de trop."""
        if self.quota is None:
            return
        occupe = sum(octets for _cle, octets in self._objets(""))
        if occupe + taille > self.quota:
            raise QuotaDepasse(
                f"Stockage plein : {occupe / 1e9:.1f} Go utilisés sur {self.quota / 1e9:.1f} Go, "
                f"et cet envoi fait {taille / 1e9:.2f} Go."
            )

    def lien_envoi(self, rel, taille):
        """Lien d'envoi (PUT) direct du navigateur vers R2.

        La taille est signée : R2 refuse un fichier d'une autre taille.
        """
        return self.client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self.bucket, "Key": self._cle(rel), "ContentLength": taille},
            ExpiresIn=DUREE_LIEN,
        )


def client_r2(config):
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=config["R2_ENDPOINT"],
        aws_access_key_id=config["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=config["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            # R2 ne connaît pas toutes les sommes de contrôle ajoutées par défaut
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )


def r2_actif(config):
    cles = ("R2_ENDPOINT", "R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
    return all(config.get(cle) for cle in cles)


def stockage(prefixe, base_locale):
    """Stockage de l'application courante : R2 s'il est configuré, sinon le disque."""
    config = current_app.config
    if not r2_actif(config):
        return StockageLocal(base_locale)
    stockages = current_app.extensions.setdefault("r2", {})
    if prefixe not in stockages:
        quota = int(config["R2_QUOTA_GO"] * 1e9)
        stockages[prefixe] = StockageR2(client_r2(config), config["R2_BUCKET"], prefixe, quota)
    return stockages[prefixe]


class _Tampon:
    """Fichier en écriture seule, vidé au fur et à mesure par flux_zip."""

    def __init__(self):
        self.blocs = []

    def write(self, donnees):
        self.blocs.append(bytes(donnees))
        return len(donnees)

    def flush(self):
        pass

    def vider(self):
        contenu = b"".join(self.blocs)
        self.blocs.clear()
        return contenu


def flux_zip(source, fichiers):
    """Archive ZIP produite en continu. fichiers : [(chemin dans le stockage, nom dans le ZIP)]."""
    tampon = _Tampon()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as archive:
        for rel, nom in fichiers:
            infos = zipfile.ZipInfo(nom, date_time=time.localtime()[:6])
            infos.compress_type = zipfile.ZIP_DEFLATED
            with archive.open(infos, "w", force_zip64=True) as entree:
                for bloc in source.lire(rel):
                    entree.write(bloc)
                    if contenu := tampon.vider():
                        yield contenu
    if contenu := tampon.vider():
        yield contenu
