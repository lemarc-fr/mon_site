# Chemin du fichier d'entrée
$fichier = "C:\Users\marcb\Developpement\mon_site\dev_utils\concatenation.txt"

# Chaine à rechercher
$chaine = "import"

# Chemin du fichier de sortie
$fichierSortie = "C:\Users\marcb\Developpement\mon_site\dev_utils\concatenation2.txt"

# Lire le fichier, filtrer et sauvegarder
Get-Content $fichier | Where-Object { $_ -match $chaine } | Set-Content $fichierSortie
