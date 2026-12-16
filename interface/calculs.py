"""Calculs de l'interface.

Ici on ne réécrit AUCUN traitement : on appelle seulement les modules du projet
(signaux, analyse, classification) et on garde les résultats en cache
(st.cache_data) pour que l'interface reste fluide.
"""

import inspect
import os

import numpy as np
import pandas as pd
import streamlit as st
from scipy.signal import butter, sosfreqz

from config.parametres import (FS, FENETRE_ANALYSE, FENETRE_INDICATEURS, RECOUVREMENT,
                               BANDE_ENVELOPPE, ORDRE_FILTRE, TOLERANCE_PIC, INDICATEURS,
                               CHARGES_ENTRAINEMENT, CHARGES_TEST)
from signaux.chargement import charger_fichier, decouper
from signaux.simulation import simuler
from donnees.catalogue import catalogue
from analyse.spectre import spectre_moyen
from analyse.enveloppe import spectre_enveloppe, filtre_passe_bande
from analyse.indicateurs import table_indicateurs
from classification.classifieur import (diagnostiquer_signal, regle_experte, entrainer_knn,
                                        evaluer, _modele_interface)

DOSSIER_RESULTATS = "resultats"

# Seuil de kurtosis de la règle experte : lu directement dans la fonction (valeur par défaut
# de son paramètre), pour ne pas le recopier en dur dans l'interface.
SEUIL_KURTOSIS = inspect.signature(regle_experte).parameters["seuil_kurtosis"].default


# ------------------------------------------------------------------ signaux
@st.cache_data
def charger(numero):
    """Fichier CWRU : dict {signal, rpm, classe, diametre, charge, ...}."""
    return charger_fichier(numero)


@st.cache_data
def signal_simule(classe, rpm, graine):
    """Signal simulé (on garde seulement x, pas le vecteur temps)."""
    return simuler(classe, rpm=rpm, rng=np.random.default_rng(graine))[1]


def numero_sain(charge, disponibles):
    """Numéro du fichier sain enregistré à la même charge (ou None)."""
    cat = catalogue()
    numeros = cat[(cat["classe"] == "normal") & (cat["charge"] == charge)]["numero"]
    numeros = [n for n in numeros if n in disponibles]
    return numeros[0] if numeros else None


# ------------------------------------------------------------------ spectres
@st.cache_data
def spectre_fft(x):
    """Spectre moyen sur des fenêtres de FENETRE_ANALYSE points (résolution FS / N)."""
    return spectre_moyen(decouper(x, FENETRE_ANALYSE, RECOUVREMENT))


@st.cache_data
def spectre_enveloppe_moyen(x):
    """Spectre d'enveloppe calculé sur chaque fenêtre de FENETRE_ANALYSE points, puis moyenné."""
    resultats = [spectre_enveloppe(w) for w in decouper(x, FENETRE_ANALYSE, RECOUVREMENT)]
    f = resultats[0][0]
    A = np.mean([A for _, A in resultats], axis=0)
    return f, A


@st.cache_data
def signal_filtre(x):
    """Signal complet après le passe-bande (analyse/enveloppe.py)."""
    return filtre_passe_bande(x)


def pic_autour(f, A, f_cible):
    """Plus grand pic de A à ± TOLERANCE_PIC autour de f_cible. Renvoie (fréquence, amplitude)."""
    zone = np.abs(f - f_cible) <= TOLERANCE_PIC * f_cible
    i = np.argmax(np.where(zone, A, -np.inf))
    return float(f[i]), float(A[i])


# ------------------------------------------------------------------ indicateurs et diagnostic
@st.cache_data
def indicateurs_fenetres(x, rpm):
    """Tous les INDICATEURS, une ligne par fenêtre de FENETRE_INDICATEURS points
    (les mêmes fenêtres que pour la classification)."""
    return table_indicateurs(decouper(x, FENETRE_INDICATEURS, RECOUVREMENT), rpm, {})


@st.cache_data
def diagnostic(x, rpm):
    """Verdict final du projet : vote majoritaire du k-NN (diagnostiquer_signal)."""
    return diagnostiquer_signal(x, rpm)


@st.cache_data
def votes(x, rpm):
    """Nombre de fenêtres qui votent pour chaque classe, pour la règle et pour le k-NN.
    Renvoie (votes_regle, votes_knn, nombre_de_fenetres)."""
    table = indicateurs_fenetres(x, rpm)
    votes_regle = pd.Series(regle_experte(table)).value_counts().to_dict()
    votes_knn = pd.Series(_modele_interface().predict(table[INDICATEURS])).value_counts().to_dict()
    return votes_regle, votes_knn, len(table)


# ------------------------------------------------------------------ filtre
@st.cache_data
def caracteristiques_filtre():
    """Le même Butterworth que analyse/enveloppe.py (mêmes constantes de config),
    pour tracer sa réponse en fréquence et ses pôles / zéros.
    Renvoie (f, H, zeros, poles)."""
    sos = butter(ORDRE_FILTRE, BANDE_ENVELOPPE, btype="band", fs=FS, output="sos")
    zeros, poles, _ = butter(ORDRE_FILTRE, BANDE_ENVELOPPE, btype="band", fs=FS, output="zpk")
    f, H = sosfreqz(sos, worN=8192, fs=FS)
    return f, H, zeros, poles


# ------------------------------------------------------------------ résultats
@st.cache_data
def resultats_experiences():
    """Lit resultats/scores.csv et resultats/indicateurs.csv (produits par
    classification.experiences) et recalcule les matrices de confusion du protocole
    « test sur la charge 3 » avec les fonctions du classifieur.
    Renvoie None si les fichiers n'existent pas encore."""
    chemin_scores = os.path.join(DOSSIER_RESULTATS, "scores.csv")
    chemin_table = os.path.join(DOSSIER_RESULTATS, "indicateurs.csv")
    if not (os.path.exists(chemin_scores) and os.path.exists(chemin_table)):
        return None
    scores = pd.read_csv(chemin_scores)
    table = pd.read_csv(chemin_table)
    entrainement = table[table["charge"].isin(CHARGES_ENTRAINEMENT)]
    test = table[table["charge"].isin(CHARGES_TEST)]
    predictions = {"regle": regle_experte(test),
                   "knn": entrainer_knn(entrainement).predict(test[INDICATEURS])}
    matrices = {methode: evaluer(test["classe"], y) for methode, y in predictions.items()}
    return scores, table, matrices
