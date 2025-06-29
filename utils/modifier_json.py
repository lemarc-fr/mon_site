import json
import os
# Chemin vers le fichier JSON
file_path = os.path.abspath("../json/status.json")

# Charger le fichier JSON
with open(file_path, 'r') as file:
    data = json.load(file)

# Modifier le paramètre 'truth' pour tous les ordinateurs
for computer in data:
    computer['last_update'] = "N/A"
    computer["last_online"]= "N/A"
    computer["is_online"] = False
    computer["truth"] = True

# Sauvegarder les modifications dans le fichier JSON
with open(file_path, 'w') as file:
    json.dump(data, file, indent=4)

print("Le paramètre 'truth' a été modifié pour tous les ordinateurs.")
