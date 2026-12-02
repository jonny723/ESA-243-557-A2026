# ESA — T10 + T13

Commence par le mode démonstration sur ton PC, sans broker ni matériel.

Extrais le ZIP dans un nouveau dossier. Ouvre PowerShell à la racine du projet :

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements_t13.txt
.\.venv\Scripts\python.exe pc_supervision\main.py --demo
```

Compte de démonstration : **123456** (12,50 $). La borne simulée démarre hors service.

Ensuite, lis **docs/T13_Supervision_MQTT.md** pour le banc MQTT et le raccord à rpi/main.py.

Le thème est une réalisation PyQt6 originale inspirée de l'aperçu choisi. 

Les commandes mécaniques générales sont simulées dans le banc et non raccordées en mode intégré : le contrôleur global et les trames ARRET_RPI/REARMEMENT_CMD restent à intégrer avec l'équipe. L'accès du PC au broker de classe reste à résoudre. T10 est conservé.
