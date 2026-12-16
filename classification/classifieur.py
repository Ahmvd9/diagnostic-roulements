"""Classification des fenêtres en 4 classes et évaluation.            (rôle C)

Deux approches, de la plus simple à la plus « automatique » :

1. Règle experte (aucun apprentissage, très défendable à l'oral) :
     - si kurtosis < seuil  → normal ;
     - sinon, la classe est celle dont la fréquence de défaut a la plus forte
       énergie dans le spectre d'enveloppe (energie_bpfi / energie_bpfo / energie_bsf2).
2. k plus proches voisins (sklearn.neighbors.KNeighborsClassifier) sur les INDICATEURS
   normalisés (sklearn.preprocessing.StandardScaler).

Évaluation honnête :
  - séparer entraînement et test PAR CHARGE (CHARGES_ENTRAINEMENT / CHARGES_TEST),
    jamais fenêtre par fenêtre : deux fenêtres voisines d'un même fichier se ressemblent
    tellement que le score serait artificiellement proche de 100 % (fuite de données) ;
  - rapporter l'exactitude ET la matrice de confusion (sklearn.metrics.confusion_matrix) :
    elle montre QUELLES classes sont confondues (la classe « bille » est réputée la plus difficile).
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
    """Charge chaque fichier, découpe en fenêtres, calcule les indicateurs.

    Sortie : un seul DataFrame (une ligne par fenêtre) pour tous les fichiers.
    """
    tables = []
    for numero in numeros:
        d = charger_fichier(numero)
        fenetres = decouper(d["signal"], FENETRE_INDICATEURS, RECOUVREMENT)
        meta = {k: d[k] for k in ("numero", "classe", "diametre", "charge")}
        tables.append(table_indicateurs(fenetres, d["rpm"], meta))
    return pd.concat(tables, ignore_index=True)


def regle_experte(table, seuil_kurtosis=1.0):
    """Prédit une classe par ligne avec la règle experte. Renvoie une liste de CLASSES."""
    # classes défectueuses et colonne d'énergie associée (BPFI -> energie_bpfi, etc.)
    defauts = [c for c in CLASSES if FREQ_ATTENDUE[c] is not None]
    colonnes = [f"energie_{FREQ_ATTENDUE[c].lower()}" for c in defauts]
    meilleur = np.argmax(table[colonnes].to_numpy(), axis=1)
    return ["normal" if k < seuil_kurtosis else defauts[i]
            for k, i in zip(table["kurtosis"], meilleur)]


def entrainer_knn(table_entrainement, k=K_VOISINS):
    """Entraîne StandardScaler + KNeighborsClassifier. La normalisation n'apprend
    que sur l'entraînement."""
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
    """k-NN entraîné une seule fois sur tous les fichiers disponibles.

    Réutilise resultats/indicateurs.csv (produit par experiences.py) s'il existe,
    sinon calcule les indicateurs de tous les fichiers (plus lent).
    """
    global _MODELE
    if _MODELE is None:
        import os
        from signaux.chargement import fichiers_disponibles
        chemin = os.path.join("resultats", "indicateurs.csv")
        table = pd.read_csv(chemin) if os.path.exists(chemin) else construire_jeu(fichiers_disponibles())
        _MODELE = entrainer_knn(table)
    return _MODELE


def diagnostiquer_signal(x, rpm):
    """Diagnostic d'un signal complet : découpe en fenêtres, calcule les indicateurs,
    puis vote majoritaire des fenêtres (k-NN). Renvoie l'une des CLASSES."""
    fenetres = decouper(x, FENETRE_INDICATEURS, RECOUVREMENT)
    table = table_indicateurs(fenetres, rpm, {})
    votes = pd.Series(_modele_interface().predict(table[INDICATEURS]))
    return str(votes.value_counts().idxmax())