import os


def generate_tree(path, prefix="", output_file=None):
    tree_output = ""  # Variable pour stocker l'arborescence générée

    # Liste des fichiers et dossiers à explorer
    entries = os.listdir(path)
    entries.sort()  # Tri pour que l'ordre soit correct (facultatif, mais utile)

    # Parcours chaque élément dans le répertoire
    for i, entry in enumerate(entries):
        full_path = os.path.join(path, entry)

        # Si c'est un dossier
        if os.path.isdir(full_path):
            if i == len(entries) - 1:
                # Dernier dossier dans la liste
                line = f"{prefix}└── {entry}\n"
                tree_output += line  # Ajouter à la variable de sortie
                # Appel récursif pour explorer les sous-dossiers
                tree_output += generate_tree(full_path, prefix + "    ", output_file)
            else:
                # Dossier intermédiaire
                line = f"{prefix}├── {entry}\n"
                tree_output += line  # Ajouter à la variable de sortie
                # Appel récursif pour explorer les sous-dossiers
                tree_output += generate_tree(full_path, prefix + "│   ", output_file)

        # Si c'est un fichier
        else:
            if i == len(entries) - 1:
                # Dernier fichier dans la liste
                line = f"{prefix}└── {entry}\n"
                tree_output += line  # Ajouter à la variable de sortie
            else:
                # Fichier intermédiaire
                line = f"{prefix}├── {entry}\n"
                tree_output += line  # Ajouter à la variable de sortie

    return tree_output  # Retourner l'arborescence générée


def main():
    # Demander à l'utilisateur le répertoire à explorer
    directory_to_explore = input("Entrez le chemin du répertoire à explorer : ").strip()

    # Vérifier si le répertoire existe
    if not os.path.isdir(directory_to_explore):
        print("Le répertoire spécifié n'existe pas.")
        return

    # Créer ou ouvrir le fichier de sortie
    output_file_path = os.path.join(os.path.dirname(__file__), "arborescence.txt")
    with open(output_file_path, "w", encoding="utf-8") as output_file:
        # Générer l'arborescence et la sauvegarder dans une variable
        tree_output = generate_tree(directory_to_explore, "", output_file)

        # Afficher l'arborescence complète dans la sortie standard
        print(tree_output, end="")  # Affichage en une fois

        # Écrire l'arborescence complète dans le fichier
        output_file.write(tree_output)

    print(f"L'arborescence a été générée dans le fichier : {output_file_path}")


if __name__ == "__main__":
    main()
