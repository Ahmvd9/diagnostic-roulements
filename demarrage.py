"""Vérification de l'installation : à lancer en premier, depuis la racine du projet.

    python demarrage.py

Vérifie que les bibliothèques sont là, affiche les fréquences de défaut,
trace un signal simulé par classe, puis (si les données sont téléchargées)
un vrai signal par classe. Aucune analyse ici : c'est juste un contrôle.
"""

import sys


def main():
    print("1. Bibliothèques ...", end=" ")
    try:
        import numpy as np
        import scipy  # noqa: F401
        import pandas  # noqa: F401
        import matplotlib.pyplot as plt
        import sklearn  # noqa: F401
    except ImportError as e:
        print(f"MANQUANTE : {e}\n   → pip install -r requirements.txt")
        sys.exit(1)
    print("OK")

    from config.parametres import CLASSES, SEED, FS
    from analyse.frequences_defaut import tableau_regimes
    from signaux.simulation import simuler
    from signaux.chargement import charger_fichier, fichiers_disponibles
    from donnees.catalogue import catalogue

    print("\n2. Fréquences de défaut (Hz) :")
    print(tableau_regimes().to_string(index=False))

    dispo = fichiers_disponibles()
    print(f"\n3. Données CWRU : {len(dispo)} fichier(s) dans donnees/brut/")
    if not dispo:
        print("   → pour les télécharger : python -m donnees.telecharger")

    rng = np.random.default_rng(SEED)
    cat = catalogue()
    n_col = 2 if dispo else 1
    fig, axes = plt.subplots(len(CLASSES), n_col, figsize=(7 * n_col, 8), squeeze=False)
    for i, c in enumerate(CLASSES):
        t, x = simuler(c, rng=rng)
        axes[i, 0].plot(t, x, lw=0.6)
        axes[i, 0].set_xlim(0, 0.1)
        axes[i, 0].set_title(f"simulé : {c}")
        if dispo:
            candidats = [n for n in cat[cat.classe == c].numero if n in dispo]
            if candidats:
                d = charger_fichier(candidats[0])
                tt = np.arange(len(d["signal"])) / FS
                axes[i, 1].plot(tt, d["signal"], lw=0.6, color="tab:orange")
                axes[i, 1].set_xlim(0, 0.1)
                axes[i, 1].set_title(f"CWRU {candidats[0]} : {c} ({d['rpm']:.0f} tr/min)")
    for ax in axes[-1]:
        ax.set_xlabel("temps (s)")
    plt.tight_layout()
    print("\n4. Figure affichée : un signal par classe (100 premières ms).")
    plt.show()


if __name__ == "__main__":
    main()
