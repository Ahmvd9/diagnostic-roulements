"""Indicateurs statistiques par fenêtre.     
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
import pandas as pd
from scipy.stats import kurtosis, skew

from config.parametres import FS, INDICATEURS
from analyse.enveloppe import spectre_enveloppe, amplitude_autour
from analyse.frequences_defaut import frequences_defaut


def indicateurs_temporels(x):
    """Renvoie un dict {rms, crete, facteur_crete, kurtosis, asymetrie} pour une fenêtre.

    La moyenne (décalage du capteur) est retirée avant le calcul.
    """
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    rms = float(np.sqrt(np.mean(x**2)))
    crete = float(np.max(np.abs(x)))
    return {
        "rms": rms,
        "crete": crete,
        "facteur_crete": crete / rms if rms > 0 else 0.0,
        "kurtosis": float(kurtosis(x)),   # définition de Fisher : 0 pour un gaussien
        "asymetrie": float(skew(x)),
    }


def indicateurs_frequentiels(x, rpm, fs=FS):
    """Renvoie un dict {energie_bpfi, energie_bpfo, energie_bsf2} pour une fenêtre."""
    f, A = spectre_enveloppe(x, fs=fs)
    defauts = frequences_defaut(rpm)
    return {
        "energie_bpfi": float(amplitude_autour(f, A, defauts["BPFI"])),
        "energie_bpfo": float(amplitude_autour(f, A, defauts["BPFO"])),
        "energie_bsf2": float(amplitude_autour(f, A, defauts["BSF2"])),
    }


def table_indicateurs(fenetres, rpm, meta):
    """Calcule tous les INDICATEURS pour chaque fenêtre (une ligne par fenêtre).

    fenetres : tableau 2D (n_fenetres, longueur) issu de signaux.chargement.decouper
    meta     : dict avec au moins numero, classe, diametre, charge (copiés dans chaque ligne)
    Sortie   : pandas.DataFrame avec les colonnes de meta + INDICATEURS.
    """
    lignes = [{**meta, **indicateurs_temporels(x), **indicateurs_frequentiels(x, rpm)}
              for x in fenetres]
    return pd.DataFrame(lignes, columns=list(meta) + INDICATEURS)
