from modules.fichier_comptes import FichierComptes

fichiers = FichierComptes()

try:
    print(fichiers.charger_operations())

except ValueError as erreur:
    print("Erreur de coherence :", erreur)