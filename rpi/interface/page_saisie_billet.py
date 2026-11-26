"""Page T05 reutilisable; T04 reste responsable de la validite metier."""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton
from modules.lecteur_code_barres import LecteurCodeBarres


class PageSaisieBillet(QWidget):
    numero_saisi = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lecteur = LecteurCodeBarres()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Scannez le billet ou saisissez ses six chiffres"))
        self.champ = QLineEdit()
        self.champ.setPlaceholderText("Exemple : 000001")
        self.champ.setStyleSheet("font-size: 28px;")
        layout.addWidget(self.champ)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        bouton = QPushButton("Consulter le montant")
        bouton.setAutoDefault(False)
        bouton.clicked.connect(self.traiter_saisie)
        layout.addWidget(bouton)
        self.champ.returnPressed.connect(self.traiter_saisie)

    def traiter_saisie(self):
        numero = self.lecteur.traiter_saisie(self.champ.text())
        if numero is None:
            self.message.setText("Entre un numero de 000001 a 999999, sur six chiffres.")
        else:
            self.message.clear()
            self.numero_saisi.emit(numero)
        self.champ.selectAll()

    def showEvent(self, event):
        super().showEvent(event)
        self.champ.setFocus()
        self.champ.selectAll()
