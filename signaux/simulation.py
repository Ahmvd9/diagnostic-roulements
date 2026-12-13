"""Simulation d'un signal vibratoire de roulement, sain ou défectueux.

Sert à tester toute la chaîne de traitement AVANT d'avoir les vraies données,
et à vérifier qu'une méthode retrouve bien la fréquence de défaut connue.

Modèle (classique en diagnostic vibratoire) :
    x(t) = balourd + Σ_k  A_k · h(t − t_k) + bruit
    - balourd : sinusoïde à la fréquence de rotation fr (toujours présente, même sain) ;
    - chocs : à chaque passage d'une bille sur le défaut, à des instants t_k espacés
      de 1 / f_défaut (avec une petite gigue, car les billes glissent un peu) ;
    - h(t) : réponse de la structure à un choc = sinusoïde amortie à la fréquence
      de résonance f_res : h(t) = exp(−a·t) · sin(2π f_res t), t ≥ 0 ;
    - A_k : amplitude des chocs. Pour la bague intérieure et la bille, le défaut tourne
      et entre/sort de la zone de charge : l'amplitude est modulée (à fr pour la bague
      intérieure, à la fréquence de cage FTF pour la bille).
Point clé : l'information utile (le rythme des chocs, ≈ 100 Hz) est portée par une
« porteuse » haute fréquence (la résonance, ≈ 3,5 kHz). C'est ce qui justifie l'analyse
d'enveloppe : démoduler pour retrouver le rythme.
"""

import numpy as np

from config.parametres import FS, SIMULATION, CLASSES, FREQ_ATTENDUE
from analyse.frequences_defaut import frequences_defaut


def simuler(classe, rpm=1797, fs=FS, params=SIMULATION, rng=None):
    """Renvoie (t, x) : temps (s) et signal simulé pour une classe de CLASSES."""
    if classe not in CLASSES:
        raise ValueError(f"Classe inconnue : {classe}. Choix : {CLASSES}")
    rng = np.random.default_rng() if rng is None else rng

    N = int(params["duree"] * fs)
    t = np.arange(N) / fs
    f = frequences_defaut(rpm)
    fr = f["fr"]

    # 1. Balourd + bruit : présents dans tous les cas
    x = params["amplitude_balourd"] * np.sin(2 * np.pi * fr * t)
    x += params["sigma_bruit"] * rng.standard_normal(N)

    if FREQ_ATTENDUE[classe] is None:
        return t, x

    # 2. Instants des chocs : période 1/f_défaut, avec une gigue aléatoire
    f_def = f[FREQ_ATTENDUE[classe]]
    periode = 1.0 / f_def
    n_chocs = int(params["duree"] * f_def) + 1
    intervalles = periode * (1 + params["gigue"] * rng.standard_normal(n_chocs))
    instants = np.cumsum(intervalles) - intervalles[0]
    instants = instants[instants < params["duree"]]

    # 3. Modulation d'amplitude selon le type de défaut
    if classe == "bague_interieure":
        amplitudes = 0.6 + 0.4 * np.cos(2 * np.pi * fr * instants)
    elif classe == "bille":
        amplitudes = 0.6 + 0.4 * np.cos(2 * np.pi * f["FTF"] * instants)
    else:  # bague extérieure : défaut fixe, amplitude constante
        amplitudes = np.ones_like(instants)
    amplitudes *= params["amplitude_choc"]

    # 4. Réponse impulsionnelle de la structure (sinusoïde amortie, ~10 ms)
    duree_h = 5.0 / params["amortissement"]
    th = np.arange(int(duree_h * fs)) / fs
    h = np.exp(-params["amortissement"] * th) * np.sin(2 * np.pi * params["f_resonance"] * th)

    # 5. Train d'impulsions convolué avec h : chaque choc déclenche une réponse
    impulsions = np.zeros(N)
    indices = np.round(instants * fs).astype(int)
    np.add.at(impulsions, indices[indices < N], amplitudes[indices < N])
    x += np.convolve(impulsions, h)[:N]

    return t, x


if __name__ == "__main__":
    import matplotlib.pyplot as plt
    from config.parametres import SEED

    rng = np.random.default_rng(SEED)
    fig, axes = plt.subplots(len(CLASSES), 1, figsize=(12, 8), sharex=True)
    for ax, c in zip(axes, CLASSES):
        t, x = simuler(c, rng=rng)
        ax.plot(t, x, lw=0.6)
        ax.set_title(f"Signal simulé : {c}")
        ax.set_xlim(0, 0.1)
        ax.set_ylabel("accélération (g)")
    axes[-1].set_xlabel("temps (s)")
    plt.tight_layout()
    plt.show()
