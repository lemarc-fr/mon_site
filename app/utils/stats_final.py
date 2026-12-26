# Imports
import re
import threading
from collections import defaultdict
from datetime import datetime

import emoji
import matplotlib

matplotlib.use("Agg")  # rendu en fichiers, sans interface graphique

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from wordcloud import WordCloud

# Palette du site (gris chauds, catégories dans un ordre fixe, rampe bleue)
CATEGORIES = [
    "#2a78d6",
    "#eb6834",
    "#1baf7a",
    "#eda100",
    "#e87ba4",
    "#008300",
    "#6250d6",
    "#e34948",
]
ENCRE, ENCRE_2, TRAIT = "#1b1b19", "#52514e", "#e4e3dc"
STYLE = {
    "axes.prop_cycle": plt.cycler(color=CATEGORIES),
    "axes.edgecolor": "#c3c2b7",
    "axes.labelcolor": ENCRE_2,
    "axes.titlecolor": ENCRE,
    "axes.titleweight": "semibold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": TRAIT,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "xtick.color": ENCRE_2,
    "ytick.color": ENCRE_2,
    "text.color": ENCRE,
    "legend.frameon": False,
    "figure.facecolor": "#fcfcfb",
    "axes.facecolor": "#fcfcfb",
    "savefig.facecolor": "#fcfcfb",
}


# pyplot garde un état global : une seule analyse à la fois par processus
_verrou = threading.Lock()


def analyser_chat_whatsapp(fichiertxt, datedebut, dossiersortie):
    with _verrou, plt.rc_context(STYLE):
        _analyser(fichiertxt, datedebut, dossiersortie)


def _analyser(fichiertxt, datedebut, dossiersortie):
    lignes_stats = []
    compteur = 0
    # === CONFIGURATION ===
    FORMAT_DATE = "%d/%m/%Y, %H:%M"
    ligne_pattern = r"^\d{2}/\d{2}/\d{4}, \d{2}:\d{2} - "
    message_pattern = r"^(\d{2}/\d{2}/\d{4}, \d{2}:\d{2}) - ([^:]+): (.+)"

    # === INITIALISATION DES DONNÉES ===
    messages_par_jour = defaultdict(lambda: defaultdict(int))
    caracteres_par_jour = defaultdict(lambda: defaultdict(int))
    medias_par_jour = defaultdict(lambda: defaultdict(int))
    emojis_par_jour = defaultdict(lambda: defaultdict(int))
    heures_messages = defaultdict(int)
    jours_semaine_messages = defaultdict(int)
    timestamps = []

    plus_grand_message = ""
    auteur_plus_grand_message = ""
    taille_plus_grand_message = 0

    # === FONCTION POUR COMPTER LES EMOJIS ===
    def count_emojis(text):
        return sum(1 for char in text if char in emoji.EMOJI_DATA)

    # === CHARGEMENT ET RECONSTRUCTION DES MESSAGES ===
    with open(fichiertxt, encoding="utf-8") as f:
        lignes = f.readlines()

    messages = []
    message_en_cours = ""
    for ligne in lignes:
        if re.match(ligne_pattern, ligne):
            if message_en_cours:
                messages.append(message_en_cours.strip())
            message_en_cours = ligne.strip()
        else:
            message_en_cours += " " + ligne.strip()
    if message_en_cours:
        messages.append(message_en_cours.strip())

    # === EXTRACTION DES MESSAGES ===
    messages_parses = []
    for message in messages:
        match = re.match(message_pattern, message)
        if match:
            date_str, auteur, contenu = match.groups()
            try:
                date = datetime.strptime(date_str, FORMAT_DATE)
            except ValueError:
                continue
            messages_parses.append((date, auteur, contenu))

    if not messages_parses:
        with open(f"{dossiersortie}/statistiques.txt", "w", encoding="utf-8") as f:
            f.write(
                "❌ Aucun message reconnu dans l'export. Vérifie qu'il s'agit bien d'un export "
                "WhatsApp Android (format « JJ/MM/AAAA, HH:MM - Auteur: message »)."
            )
        return

    # Si la date de début exclut tous les messages, on analyse toute la discussion
    premier = min(date for date, _, _ in messages_parses)
    dernier = max(date for date, _, _ in messages_parses)
    if dernier < datedebut:
        lignes_stats.append(
            f"⚠️ Aucun message après le {datedebut:%d/%m/%Y} (la discussion va du "
            f"{premier:%d/%m/%Y} au {dernier:%d/%m/%Y}) : toute la discussion est analysée."
        )
        datedebut = premier

    # === ANALYSE DES MESSAGES ===
    for date, auteur, contenu in messages_parses:
        if date >= datedebut:
            jour = date.date()
            messages_par_jour[auteur][jour] += 1
            caracteres_par_jour[auteur][jour] += len(contenu)
            emojis_par_jour[auteur][jour] += count_emojis(contenu)
            if "<Médias omis>" in contenu or "<Media omitted>" in contenu:
                medias_par_jour[auteur][jour] += 1
            heure = date.hour
            tranche = (heure // 2) * 2
            heures_messages[tranche] += 1
            jours_semaine_messages[date.strftime("%A")] += 1
            timestamps.append(date)

            if len(contenu) > taille_plus_grand_message:
                taille_plus_grand_message = len(contenu)
                plus_grand_message = contenu
                auteur_plus_grand_message = auteur

    # === CONVERTIR EN DATAFRAMES ===
    def to_dataframe(dictionnaire):
        data = defaultdict(dict)
        for auteur in dictionnaire:
            for jour in dictionnaire[auteur]:
                data[jour][auteur] = dictionnaire[auteur][jour]
        df = pd.DataFrame.from_dict(data, orient="index").fillna(0).sort_index()
        df["Total"] = df.sum(axis=1)
        return df

    df_messages = to_dataframe(messages_par_jour)
    df_caracteres = to_dataframe(caracteres_par_jour)
    df_medias = to_dataframe(medias_par_jour)
    df_emojis = to_dataframe(emojis_par_jour)

    # === MOYENNE DE CARACTÈRES PAR MESSAGE ===
    df_moyenne_caracteres = df_caracteres.copy()
    for col in df_messages.columns:
        df_moyenne_caracteres[col] = df_caracteres[col] / df_messages[col]
    df_moyenne_caracteres = df_moyenne_caracteres.fillna(0)

    # === TOP 10 AUTEURS ===
    if "Total" in df_messages.columns:
        top_10 = (
            df_messages.drop(columns="Total")
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .index.tolist()
        )
    else:
        top_10 = df_messages.sum().sort_values(ascending=False).head(10).index.tolist()

    # Si aucun top_10 n'a été détecté
    if not top_10:
        lignes_stats.append(
            "❌ Aucun auteur détecté. Vérifie que le fichier contient des messages valides après la date définie."
        )
        return

    # === STATISTIQUES GÉNÉRALES ===
    lignes_stats.append("\n📊 STATISTIQUES GÉNÉRALES")
    lignes_stats.append("-" * 40)

    total_messages = df_messages["Total"].sum()
    total_jours = (df_messages.index[-1] - df_messages.index[0]).days + 1
    utilisateurs = df_messages.columns.drop("Total").tolist()
    total_caracteres = df_caracteres["Total"].sum()
    moyenne_messages_jour = total_messages / total_jours
    moyenne_longueur_message = total_caracteres / total_messages

    plus_bavard_msg = df_messages.drop(columns="Total").sum().idxmax()
    plus_bavard_chars = df_caracteres.drop(columns="Total").sum().idxmax()

    lignes_stats.append(f"🧑‍🤝‍🧑 Nombre d'utilisateurs : {len(utilisateurs)}")
    lignes_stats.append(
        f"🗓️ Période analysée       : {df_messages.index[0]} → {df_messages.index[-1]}"
    )
    lignes_stats.append(f"💬 Total messages         : {int(total_messages)}")
    lignes_stats.append(f"🧠 Total caractères       : {int(total_caracteres)}")
    lignes_stats.append(f"📈 Moyenne messages/jour : {moyenne_messages_jour:.2f}")
    lignes_stats.append(f"✍️ Longueur moyenne msg   : {moyenne_longueur_message:.2f} caractères")
    lignes_stats.append(f"🏆 Utilisateur le + bavard (messages) : {plus_bavard_msg}")
    lignes_stats.append(f"🏆 Utilisateur le + bavard (caractères) : {plus_bavard_chars}")

    lignes_stats.append("\n🚀 Le plus gros message :")
    lignes_stats.append(f"👤 Auteur : {auteur_plus_grand_message}")
    lignes_stats.append(f"📏 Taille : {taille_plus_grand_message} caractères")
    lignes_stats.append(f"💬 Message : {plus_grand_message[:300]}...")

    # === ANALYSES SUPPLÉMENTAIRES ===

    # 1. Moyenne des messages par tranche horaire (2h)
    lignes_stats.append("\n⏰ Moyenne des messages par tranche horaire (2h) :")
    tranches = sorted(heures_messages.keys())
    total_jours_uniques = len(df_messages.index)
    for tranche in tranches:
        moyenne = heures_messages[tranche] / total_jours_uniques
        lignes_stats.append(f"{tranche:02d}h - {tranche+2:02d}h : {moyenne:.2f} messages/jour")

    # 2. Moyenne des messages par jour de la semaine
    lignes_stats.append("\n📅 Moyenne des messages par jour de la semaine :")
    for jour in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
        count = jours_semaine_messages[jour]
        occurences = sum(1 for d in df_messages.index if d.strftime("%A") == jour)
        moyenne = count / occurences if occurences > 0 else 0
        lignes_stats.append(f"{jour} : {moyenne:.2f} messages")

    # 3. Délai moyen entre deux messages
    if len(timestamps) >= 2:
        timestamps.sort()
        delais = [
            (t2 - t1).total_seconds() for t1, t2 in zip(timestamps, timestamps[1:], strict=False)
        ]
        moyenne_delai = sum(delais) / len(delais)
        minutes = moyenne_delai / 60
        lignes_stats.append(f"\n⏳ Délai moyen entre deux messages : {minutes:.2f} minutes")

    # === ACTIVITÉ PAR JOUR ===
    # Barres empilées : les 8 participants les plus actifs (une couleur chacun,
    # toujours la même d'un graphique à l'autre) et les autres regroupés en gris.
    fig, axes = plt.subplots(4, 1, figsize=(14, 15), sharex=True)
    principaux = [a for a in top_10 if a in df_messages.columns][: len(CATEGORIES)]
    AUTRES = "#c3c2b7"

    def barres_empilees(ax, df, titre, ylabel):
        dates = pd.to_datetime(df.index)
        base = pd.Series(0.0, index=df.index)
        for i, auteur in enumerate(principaux):
            if auteur not in df.columns:
                continue
            ax.bar(
                dates,
                df[auteur],
                bottom=base,
                width=0.8,
                color=CATEGORIES[i],
                edgecolor="#fcfcfb",
                linewidth=0.6,
                label=auteur,
            )
            base = base + df[auteur]
        reste = df["Total"] - base
        if (reste > 0).any():
            ax.bar(
                dates,
                reste,
                bottom=base,
                width=0.8,
                color=AUTRES,
                edgecolor="#fcfcfb",
                linewidth=0.6,
                label="Autres",
            )
        ax.set_title(titre, fontsize=13)
        ax.set_ylabel(ylabel)
        ax.grid(axis="x", visible=False)

    barres_empilees(axes[0], df_messages, "Messages par jour", "Messages")
    barres_empilees(axes[1], df_medias, "Médias par jour", "Médias")
    barres_empilees(axes[2], df_emojis, "Emojis par jour", "Emojis")

    # Une moyenne ne s'empile pas : une seule série, tous participants confondus
    axes[3].bar(
        pd.to_datetime(df_moyenne_caracteres.index),
        df_moyenne_caracteres["Total"],
        width=0.8,
        color=CATEGORIES[0],
    )
    axes[3].set_title("Longueur moyenne d'un message (tous participants)", fontsize=13)
    axes[3].set_ylabel("Caractères")
    axes[3].grid(axis="x", visible=False)

    poignees, libelles = axes[0].get_legend_handles_labels()
    fig.legend(
        poignees,
        libelles,
        loc="upper center",
        ncol=min(5, len(libelles)),
        bbox_to_anchor=(0.5, 1.0),
        fontsize=10,
    )
    fig.autofmt_xdate(rotation=45)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # === NUAGES DE MOTS ===
    texte_complet = " ".join(
        [re.sub(r"[^a-zA-ZÀ-ÿ\s]", "", m.split(":", 1)[-1]) for m in messages if ":" in m]
    )
    wordcloud = WordCloud(
        width=800, height=400, background_color="#fcfcfb", colormap="Blues"
    ).generate(texte_complet)
    plt.figure(figsize=(10, 5))
    plt.imshow(wordcloud, interpolation="bilinear")
    plt.axis("off")
    plt.title("Nuage de mots")
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # === ACTIVITÉ HEURE × JOUR (HEATMAP) ===
    heatmap_data = pd.DataFrame(
        0,
        index=range(24),
        columns=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    )
    for t in timestamps:
        heatmap_data.loc[t.hour, t.strftime("%A")] += 1
    plt.figure(figsize=(10, 6))
    sns.heatmap(
        heatmap_data, cmap="Blues", linewidths=0.5, linecolor="#fcfcfb", annot=True, fmt=".0f"
    )
    plt.title("Activité par heure et jour de la semaine")
    plt.ylabel("Heure")
    plt.xlabel("Jour de la semaine")
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # === TEXTES VS MÉDIAS ===
    total_medias = df_medias["Total"].sum()
    total_textes = df_messages["Total"].sum() - total_medias
    plt.pie(
        [total_textes, total_medias],
        labels=["Textes", "Médias"],
        autopct="%1.1f%%",
        startangle=90,
        colors=[CATEGORIES[0], CATEGORIES[1]],
    )
    plt.title("Répartition Textes / Médias")
    plt.axis("equal")
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    # == Auteurs ==
    top_auteurs = df_messages.drop(columns="Total").sum().sort_values(ascending=False).head(10)

    plt.figure(figsize=(10, 6))
    sns.barplot(x=top_auteurs.values, y=top_auteurs.index, color=CATEGORIES[0])
    plt.title("Top 10 des auteurs par nombre de messages")
    plt.xlabel("Nombre de messages")
    plt.ylabel("Auteur")
    plt.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.savefig(f"{dossiersortie}/image_{compteur}.png")
    compteur += 1
    plt.close()

    with open(f"{dossiersortie}/statistiques.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lignes_stats))
