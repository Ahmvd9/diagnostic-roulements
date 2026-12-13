"""Indicateurs statistiques par fenêtre.            ← À FAIRE (rôle C)

Un roulement sain vibre de façon « régulière » (proche d'un bruit gaussien) ;
un défaut ajoute des chocs : quelques pics forts, rares → la distribution
s'étale vers les grandes valeurs. Les indicateurs ci-dessous mesurent ça.

    rms            = sqrt(moyenne(x²))                 énergie du signal
    crete          = max(|x|)                          plus grand pic
    facteur_crete  = crete / rms                       ≈ 3 pour un bruit gaussien, plus si chocs
    kurtosis       = E[(x−μ)⁴] / σ⁴ − 3                ≈ 0 gaussien, > 0 si chocs (impulsivité)
    asymetrie      = E[(x−μ)³] / σ³                    symétrie de la distribution
    energie_bpfi   = amplitude_autour(spectre d'enveloppe, BPFI)   (voir analyse/enveloppe.py)
    energie_bpfo   = idem à BPFO
    energie_bsf2   = idem à BSF2

Les trois derniers dépendent de la vitesse (rpm) : il faut la passer en argument.
"""

import numpy as np

from config.parametres import FS, INDICATEURS


def indicateurs_temporels(x):
    """Renvoie un dict {rms, crete, facteur_crete, kurtosis, asymetrie} pour une fenêtre.

    Indice : scipy.stats.kurtosis(x) (renvoie déjà la version « − 3 ») et scipy.stats.skew(x).
    Vérification : sur rng.standard_normal(100_000), kurtosis ≈ 0 et facteur de crête ≈ 4 à 5.
    """
    raise NotImplementedError("À FAIRE : indicateurs temporels")


def indicateurs_frequentiels(x, rpm, fs=FS):
    """Renvoie un dict {energie_bpfi, energie_bpfo, energie_bsf2} pour une fenêtre."""
    raise NotImplementedError("À FAIRE : énergies aux fréquences de défaut")


def table_indicateurs(fenetres, rpm, meta):
    """Calcule tous les INDICATEURS pour chaque fenêtre (une ligne par fenêtre).

    fenetres : tableau 2D (n_fenetres, longueur) issu de signaux.chargement.decouper
    meta     : dict avec au moins numero, classe, diametre, charge (copiés dans chaque ligne)
    Sortie   : pandas.DataFrame avec les colonnes de meta + INDICATEURS.
    """
    raise NotImplementedError("À FAIRE : table des indicateurs")
