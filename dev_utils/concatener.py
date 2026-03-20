import os


def concatener_fichiers(dossiers, extensions_autorisees, output_file, sous_dossiers_exclus):
    with open(output_file, "w", encoding="utf-8") as out_file:
        for dossier in dossiers:
            # Parcours de tous les sous-dossiers et fichiers
            for root, dirs, files in os.walk(dossier):
                # Exclure les sous-dossiers spécifiés
                dirs[:] = [d for d in dirs if os.path.join(root, d) not in sous_dossiers_exclus]

                for fichier in files:
                    # Vérification de l'extension du fichier
                    if any(fichier.endswith(ext) for ext in extensions_autorisees):
                        chemin_fichier = os.path.join(root, fichier)

                        # Écrire la ligne de séparation avec le chemin du fichier
                        out_file.write(f"#### {chemin_fichier} ####\n")

                        try:
                            # Lire le contenu du fichier et l'écrire dans le fichier de sortie
                            with open(chemin_fichier, encoding="utf-8", errors="ignore") as f:
                                contenu = f.read()
                                out_file.write(contenu + "\n")

                            # Ajouter la ligne de séparation après le contenu du fichier
                            out_file.write(f"#### {chemin_fichier} ####\n\n")

                        except Exception as e:
                            print(f"Erreur lors de la lecture du fichier {chemin_fichier}: {e}")


# Exemple d'utilisation
dossiers_a_parcourir = [r"/home/Marc/Developpement/Web/site_scout"]
extensions_autorisees = [".kt", ".xml", ".py", ".json", ".html", ".js", ".css"]
fichier_sortie = "fichier_concatene.txt"
sous_dossiers_exclus = [
    "C:\\Users\\marcb\\Developpement\\Web\\mon_site\\drive",
    "C:\\Users\\marcb\\Developpement\\Web\\mon_site\\fiches",
]
sous_dossiers_exclus = [
    r"/home/Marc/Developpement/Web/site_scout/.venv",
    r"/home/Marc/Developpement/Web/site_scout/.idea",
    r"/home/Marc/Developpement/Web/site_scout/__pycache__",
    r"/home/Marc/Developpement/Web/site_scout/Utils_all_project",
    r"C:\Users\marcb\PycharmProjects\mon_site\webpack\myFourierEpicycles\node_modules",
    r""
]
concatener_fichiers(
    dossiers_a_parcourir, extensions_autorisees, fichier_sortie, sous_dossiers_exclus
)
