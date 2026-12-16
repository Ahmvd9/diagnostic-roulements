"""Produit les résultats du rapport (rôle C).

Lancer depuis la racine :   python -m classification.experiences
Sorties dans resultats/ : indicateurs.csv, scores.csv, *.png
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay

from config.parametres import CLASSES, INDICATEURS, CHARGES_ENTRAINEMENT, CHARGES_TEST, DIAMETRES
from signaux.chargement import fichiers_disponibles
from classification.classifieur import construire_jeu, regle_experte, entrainer_knn, evaluer

SORTIE = "resultats"


def figure_confusion(matrice, titre, nom):
    fig, ax = plt.subplots(figsize=(6, 5))
    ConfusionMatrixDisplay(matrice, display_labels=CLASSES).plot(
        ax=ax, cmap="Blues", colorbar=False, xticks_rotation=30)
    ax.set_title(titre)
    ax.set_xlabel("classe prédite")
    ax.set_ylabel("classe réelle")
    fig.tight_layout()
    fig.savefig(f"{SORTIE}/{nom}.png", dpi=200)
    plt.close(fig)


def figure_boites(table, colonne, etiquette):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.boxplot([table.loc[table["classe"] == c, colonne] for c in CLASSES], tick_labels=CLASSES)
    ax.set_ylabel(etiquette)
    fig.tight_layout()
    fig.savefig(f"{SORTIE}/boites_{colonne}.png", dpi=200)
    plt.close(fig)


def main():
    os.makedirs(SORTIE, exist_ok=True)
    numeros = fichiers_disponibles()
    if not numeros:
        raise SystemExit("Aucune donnée : lance d'abord python -m donnees.telecharger")

    table = construire_jeu(numeros)
    table.to_csv(f"{SORTIE}/indicateurs.csv", index=False)
    print(f"{len(numeros)} fichiers, {len(table)} fenêtres")
    print("\nMédiane des indicateurs par classe :")
    print(table.groupby("classe")[["rms", "kurtosis", "facteur_crete"]].median().round(3))

    scores = []

    # --- Protocole 1 : séparation par charge
    train = table[table["charge"].isin(CHARGES_ENTRAINEMENT)]
    test = table[table["charge"].isin(CHARGES_TEST)]
    predictions = {"regle": regle_experte(test), "knn": entrainer_knn(train).predict(test[INDICATEURS])}
    for methode, y in predictions.items():
        exactitude, matrice = evaluer(test["classe"], y)
        scores.append({"protocole": "charge 3", "methode": methode, "exactitude": exactitude})
        figure_confusion(matrice, f"{methode}, test charge 3 : {exactitude:.1%}", f"confusion_{methode}")
        print(f"\nConfusion {methode} (charge 3), ordre {CLASSES} :\n{matrice}")

    # --- Protocole 2 : taille de défaut jamais vue (plus sévère).
    # Les fichiers sains n'ont pas de diamètre : ils restent séparés par charge.
    sain = table["classe"] == "normal"
    for diametre in DIAMETRES:
        if not (table["diametre"] == diametre).any():
            continue
        test_d = table[(table["diametre"] == diametre) | (sain & table["charge"].isin(CHARGES_TEST))]
        train_d = table[((~sain) & (table["diametre"] != diametre)) | (sain & ~table["charge"].isin(CHARGES_TEST))]
        for methode, y in (("regle", regle_experte(test_d)),
                           ("knn", entrainer_knn(train_d).predict(test_d[INDICATEURS]))):
            scores.append({"protocole": f'diametre {diametre}" exclu', "methode": methode,
                           "exactitude": evaluer(test_d["classe"], y)[0]})

    scores = pd.DataFrame(scores)
    scores.to_csv(f"{SORTIE}/scores.csv", index=False)
    print("\n", scores.to_string(index=False))

    figure_boites(table, "kurtosis", "kurtosis (excès)")
    figure_boites(table, "rms", "RMS (g)")


if __name__ == "__main__":
    main()
