"""Chargement des fichiers CWRU et découpage en fenêtres.

Chaque fichier .mat contient des variables nommées par exemple :
    X105_DE_time  (accéléromètre côté entraînement)
    X105_FE_time  (accéléromètre côté ventilateur)
    X105RPM       (vitesse mesurée)
Attention : quelques fichiers contiennent des noms de variables qui ne correspondent
pas à leur numéro (par exemple un fichier normal qui contient deux séries « DE »).
On cherche donc la variable de façon tolérante.
"""

import os

import numpy as np
from scipy.io import loadmat
from scipy.signal import resample_poly

from config.parametres import FS, FS_NORMAL, FACTEUR_REECH, CAPTEUR, DOSSIER_DONNEES
from donnees.catalogue import infos


def _trouver_variable(contenu, numero, suffixe):
    """Cherche la variable se terminant par `suffixe`, de préférence celle du bon numéro."""
    candidates = [k for k in contenu if k.endswith(suffixe)]
    if not candidates:
        return None
    for k in candidates:
        if k.startswith(f"X{numero:03d}") or k.startswith(f"X{numero}"):
            return k
    return sorted(candidates)[0]


def charger_fichier(numero, dossier=DOSSIER_DONNEES, capteur=CAPTEUR):
    """Charge un fichier CWRU et le ramène à FS = 12 kHz.

    Renvoie un dictionnaire :
        signal  : np.ndarray 1D (accélération en g), échantillonné à FS
        fs      : fréquence d'échantillonnage (Hz)
        rpm     : vitesse de rotation (mesurée si disponible, sinon celle du catalogue)
        fr      : fréquence de rotation de l'arbre (Hz) = rpm / 60
        + classe, diametre, charge, numero (depuis le catalogue)
    """
    chemin = os.path.join(dossier, f"{numero}.mat")
    if not os.path.exists(chemin):
        raise FileNotFoundError(
            f"{chemin} introuvable. Lance d'abord : python -m donnees.telecharger")

    contenu = loadmat(chemin)
    cle = _trouver_variable(contenu, numero, f"_{capteur}_time")
    if cle is None:
        raise KeyError(f"Pas de série {capteur} dans {chemin} (variables : {list(contenu)})")
    x = np.asarray(contenu[cle], dtype=float).ravel()

    meta = infos(numero)
    fs_origine = FS_NORMAL if meta["classe"] == "normal" else FS
    if fs_origine != FS:
        # Décimation 48 kHz → 12 kHz avec filtre anti-repliement intégré
        x = resample_poly(x, up=1, down=FACTEUR_REECH)

    cle_rpm = _trouver_variable(contenu, numero, "RPM")
    rpm = float(np.ravel(contenu[cle_rpm])[0]) if cle_rpm else float(meta["rpm"])

    return {**meta, "signal": x, "fs": FS, "rpm": rpm, "fr": rpm / 60.0, "variable": cle}


def decouper(x, longueur, recouvrement=0.5):
    """Découpe un signal 1D en fenêtres de `longueur` échantillons.

    recouvrement = 0.5 → chaque fenêtre commence au milieu de la précédente.
    Renvoie un tableau 2D de forme (nombre_de_fenetres, longueur).
    La fin du signal qui ne remplit pas une fenêtre complète est ignorée.
    """
    if not 0 <= recouvrement < 1:
        raise ValueError("recouvrement doit être dans [0, 1[")
    pas = max(1, int(round(longueur * (1 - recouvrement))))
    if len(x) < longueur:
        return np.empty((0, longueur))
    debuts = np.arange(0, len(x) - longueur + 1, pas)
    return np.stack([x[d:d + longueur] for d in debuts])


def fichiers_disponibles(dossier=DOSSIER_DONNEES):
    """Liste des numéros de fichiers .mat présents dans le dossier de données."""
    if not os.path.isdir(dossier):
        return []
    return sorted(int(f[:-4]) for f in os.listdir(dossier) if f.endswith(".mat") and f[:-4].isdigit())
