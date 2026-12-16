"""Classification des fenêtres en 4 classes.

1. Règle experte : kurtosis < seuil -> normal ; sinon, la classe dont la fréquence de défaut
   a la plus forte énergie dans le spectre d'enveloppe.
2. k plus proches voisins sur les INDICATEURS standardisés.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from config.parametres import (CLASSES, INDICATEURS, K_VOISINS, FREQ_ATTENDUE,
                               FENETRE_INDICATEURS, RECOUVREMENT)
from analyse.indicateurs import table_indicateurs
from signaux.chargement import charger_fichier, decouper


def construire_jeu(numeros):
    """Indicateurs de toutes les fenêtres de tous les fichiers (une ligne par fenêtre)."""
    tables = []
    for numero in numeros:
        d = charger_fichier(numero)
        fenetres = decouper(d["signal"], FENETRE_INDICATEURS, RECOUVREMENT)
        meta = {k: d[k] for k in ("numero", "classe", "diametre", "charge")}
        tables.append(table_indicateurs(fenetres, d["rpm"], meta))
    return pd.concat(tables, ignore_index=True)


def regle_experte(table, seuil_kurtosis=1.0):
    """Prédit une classe par ligne avec la règle experte. Renvoie une liste de CLASSES."""
    defauts = [c for c in CLASSES if FREQ_ATTENDUE[c] is not None]
    colonnes = [f"energie_{FREQ_ATTENDUE[c].lower()}" for c in defauts]
    meilleur = np.argmax(table[colonnes].to_numpy(), axis=1)
    return ["normal" if k < seuil_kurtosis else defauts[i]
            for k, i in zip(table["kurtosis"], meilleur)]


def entrainer_knn(table_entrainement, k=K_VOISINS):
    """StandardScaler + k-NN, ajustés sur l'entraînement uniquement."""
    modele = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=k))
    modele.fit(table_entrainement[INDICATEURS], table_entrainement["classe"])
    return modele


def evaluer(y_vrai, y_predit):
    """Renvoie (exactitude, matrice_de_confusion) dans l'ordre de CLASSES."""
    return (float(accuracy_score(y_vrai, y_predit)),
            confusion_matrix(y_vrai, y_predit, labels=CLASSES))



# ---------------------------------------------------------------- utilisé par l'interface
_MODELE = None


def _modele_interface():
    """k-NN entraîné une seule fois sur tous les fichiers (réutilise resultats/indicateurs.csv s'il existe)."""
    global _MODELE
    if _MODELE is None:
        import os
        from signaux.chargement import fichiers_disponibles
        chemin = os.path.join("resultats", "indicateurs.csv")
        table = pd.read_csv(chemin) if os.path.exists(chemin) else construire_jeu(fichiers_disponibles())
        _MODELE = entrainer_knn(table)
    return _MODELE


def diagnostiquer_signal(x, rpm):
    """Diagnostic d'un signal complet : vote majoritaire du k-NN sur ses fenêtres."""
    fenetres = decouper(x, FENETRE_INDICATEURS, RECOUVREMENT)
    table = table_indicateurs(fenetres, rpm, {})
    votes = pd.Series(_modele_interface().predict(table[INDICATEURS]))
    return str(votes.value_counts().idxmax())