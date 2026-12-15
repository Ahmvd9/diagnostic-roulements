"""Analyse d'enveloppe : le cœur du diagnostic (rôle B).

Filtre passe-bande -> enveloppe (Hilbert) -> spectre de l'enveloppe.
"""

import numpy as np
from scipy.signal import butter, hilbert, sosfiltfilt

from analyse.spectre import spectre
from config.parametres import FS, BANDE_ENVELOPPE, ORDRE_FILTRE, FMAX_ENVELOPPE, TOLERANCE_PIC, N_HARMONIQUES


def filtre_passe_bande(x, fs=FS, bande=BANDE_ENVELOPPE, ordre=ORDRE_FILTRE):
    """Butterworth passe-bande, appliqué sans déphasage."""
    sos = butter(ordre, bande, btype="band", fs=fs, output="sos")
    return sosfiltfilt(sos, x)


def enveloppe(x, fs=FS, bande=BANDE_ENVELOPPE):
    """Enveloppe du signal filtré (moyenne retirée)."""
    x_filtre = filtre_passe_bande(x, fs=fs, bande=bande)
    e = np.abs(hilbert(x_filtre))   # module du signal analytique
    return e - e.mean()             # évite le gros pic à 0 Hz


def spectre_enveloppe(x, fs=FS, bande=BANDE_ENVELOPPE, fmax=FMAX_ENVELOPPE):
    """Spectre d'amplitude de l'enveloppe, limité à [0, fmax]."""
    f, A = spectre(enveloppe(x, fs=fs, bande=bande), fs=fs)
    garde = f <= fmax
    return f[garde], A[garde]


def amplitude_autour(f, A, f_cible, tolerance=TOLERANCE_PIC, n_harmoniques=N_HARMONIQUES):
    """Somme des maxima de A autour de f_cible et de ses harmoniques."""
    total = 0.0
    for k in range(1, n_harmoniques + 1):
        zone = np.abs(f - k * f_cible) <= tolerance * k * f_cible
        if zone.any():              # harmonique hors spectre : ignorée
            total += A[zone].max()
    return float(total)
