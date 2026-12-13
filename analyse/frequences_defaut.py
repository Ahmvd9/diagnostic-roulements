"""Fréquences caractéristiques de défaut d'un roulement.

Quand un élément roulant passe sur un défaut, il se produit un petit choc.
Ces chocs se répètent à une fréquence fixée par la géométrie du roulement
et la vitesse de rotation fr (Hz) de l'arbre :

    BPFO = n/2 · fr · (1 − (d/D)·cos φ)                 bague extérieure
    BPFI = n/2 · fr · (1 + (d/D)·cos φ)                 bague intérieure
    FTF  = 1/2 · fr · (1 − (d/D)·cos φ)                 cage
    BSF  = D/(2d) · fr · (1 − ((d/D)·cos φ)²)           rotation propre d'une bille
    BSF2 = 2 · BSF                                       une bille touche les deux bagues par tour

n : nombre de billes, d : diamètre d'une bille, D : diamètre primitif, φ : angle de contact.
"""

import numpy as np

from config.parametres import ROULEMENT, MULTIPLICATEURS_CWRU, REGIMES


def multiplicateurs(roulement=ROULEMENT):
    """Fréquences de défaut exprimées en multiples de fr (calculées depuis la géométrie)."""
    n = roulement["n_billes"]
    r = roulement["d_bille"] / roulement["D_primitif"] * np.cos(np.radians(roulement["angle_contact_deg"]))
    bsf = roulement["D_primitif"] / (2 * roulement["d_bille"]) * (1 - r**2)
    return {
        "BPFI": n / 2 * (1 + r),
        "BPFO": n / 2 * (1 - r),
        "FTF": 0.5 * (1 - r),
        "BSF": bsf,
        "BSF2": 2 * bsf,
    }


def frequences_defaut(rpm, roulement=ROULEMENT):
    """Fréquences de défaut en Hz pour une vitesse donnée en tr/min."""
    fr = rpm / 60.0
    return {"fr": fr, **{k: m * fr for k, m in multiplicateurs(roulement).items()}}


def tableau_regimes():
    """Tableau des fréquences de défaut (Hz) pour les 4 régimes du banc CWRU."""
    import pandas as pd
    lignes = []
    for charge, rpm in REGIMES.items():
        f = frequences_defaut(rpm)
        lignes.append({"charge_HP": charge, "rpm": rpm, **{k: round(v, 2) for k, v in f.items()}})
    return pd.DataFrame(lignes)


if __name__ == "__main__":
    m = multiplicateurs()
    print("Multiplicateurs (× fr) : calcul géométrique vs valeurs publiées par CWRU")
    for k, v in MULTIPLICATEURS_CWRU.items():
        print(f"  {k:5s} calculé = {m[k]:.4f}   CWRU = {v:.4f}   écart = {abs(m[k] - v):.4f}")
    print("\nFréquences de défaut (Hz) selon le régime :")
    print(tableau_regimes().to_string(index=False))
