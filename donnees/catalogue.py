"""Catalogue des fichiers CWRU utilisés par le projet.

Source : CWRU Bearing Data Center (Case Western Reserve University),
pages « Normal Baseline Data » et « 12k Drive End Bearing Fault Data ».
Défauts côté entraînement (Drive End), échantillonnés à 12 kHz ;
bague extérieure : défaut centré à 6 h (zone de charge).
"""

import pandas as pd

from config.parametres import REGIMES

# numéro de fichier : (classe, diamètre du défaut en pouces, charge en HP)
_FICHIERS = {
    # Normal (enregistrés à 48 kHz, voir FS_NORMAL)
    97: ("normal", 0.0, 0), 98: ("normal", 0.0, 1), 99: ("normal", 0.0, 2), 100: ("normal", 0.0, 3),
    # Défaut 0.007"
    105: ("bague_interieure", 0.007, 0), 106: ("bague_interieure", 0.007, 1),
    107: ("bague_interieure", 0.007, 2), 108: ("bague_interieure", 0.007, 3),
    118: ("bille", 0.007, 0), 119: ("bille", 0.007, 1), 120: ("bille", 0.007, 2), 121: ("bille", 0.007, 3),
    130: ("bague_exterieure", 0.007, 0), 131: ("bague_exterieure", 0.007, 1),
    132: ("bague_exterieure", 0.007, 2), 133: ("bague_exterieure", 0.007, 3),
    # Défaut 0.014"
    169: ("bague_interieure", 0.014, 0), 170: ("bague_interieure", 0.014, 1),
    171: ("bague_interieure", 0.014, 2), 172: ("bague_interieure", 0.014, 3),
    185: ("bille", 0.014, 0), 186: ("bille", 0.014, 1), 187: ("bille", 0.014, 2), 188: ("bille", 0.014, 3),
    197: ("bague_exterieure", 0.014, 0), 198: ("bague_exterieure", 0.014, 1),
    199: ("bague_exterieure", 0.014, 2), 200: ("bague_exterieure", 0.014, 3),
    # Défaut 0.021"
    209: ("bague_interieure", 0.021, 0), 210: ("bague_interieure", 0.021, 1),
    211: ("bague_interieure", 0.021, 2), 212: ("bague_interieure", 0.021, 3),
    222: ("bille", 0.021, 0), 223: ("bille", 0.021, 1), 224: ("bille", 0.021, 2), 225: ("bille", 0.021, 3),
    234: ("bague_exterieure", 0.021, 0), 235: ("bague_exterieure", 0.021, 1),
    236: ("bague_exterieure", 0.021, 2), 237: ("bague_exterieure", 0.021, 3),
}

# Sélection minimale pour démarrer vite : 0.007" et 0.021", les 4 charges (28 fichiers)
SELECTION_MINIMALE = [n for n, (c, d, _) in _FICHIERS.items() if d in (0.0, 0.007, 0.021)]


def catalogue():
    """Renvoie un tableau pandas : numero, classe, diametre, charge, rpm."""
    lignes = [
        {"numero": n, "classe": c, "diametre": d, "charge": h, "rpm": REGIMES[h]}
        for n, (c, d, h) in _FICHIERS.items()
    ]
    return pd.DataFrame(lignes).sort_values("numero").reset_index(drop=True)


def infos(numero):
    """Renvoie un dictionnaire (classe, diametre, charge, rpm) pour un numéro de fichier."""
    if numero not in _FICHIERS:
        raise KeyError(f"Fichier {numero} absent du catalogue du projet")
    c, d, h = _FICHIERS[numero]
    return {"numero": numero, "classe": c, "diametre": d, "charge": h, "rpm": REGIMES[h]}


if __name__ == "__main__":
    cat = catalogue()
    print(cat.to_string(index=False))
    print("\nNombre de fichiers par classe :")
    print(cat["classe"].value_counts().to_string())
