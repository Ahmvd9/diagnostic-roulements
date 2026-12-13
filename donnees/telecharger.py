"""Télécharge les fichiers CWRU du catalogue dans donnees/brut/.

À lancer UNE fois sur ta machine, depuis la racine du projet :
    python -m donnees.telecharger            # sélection minimale (28 fichiers, ~90 Mo)
    python -m donnees.telecharger --tout     # tout le catalogue (40 fichiers, ~120 Mo)

Les fichiers déjà présents ne sont pas retéléchargés.
Les données ne sont PAS mises sur GitHub (voir .gitignore) : chacun les télécharge.
"""

import argparse
import os
import sys
import urllib.request

from config.parametres import URL_BASE, DOSSIER_DONNEES
from donnees.catalogue import catalogue, SELECTION_MINIMALE


def telecharger(numeros, dossier=DOSSIER_DONNEES):
    os.makedirs(dossier, exist_ok=True)
    ok, echecs = 0, []
    for i, n in enumerate(numeros, start=1):
        chemin = os.path.join(dossier, f"{n}.mat")
        if os.path.exists(chemin) and os.path.getsize(chemin) > 0:
            print(f"[{i}/{len(numeros)}] {n}.mat déjà présent")
            ok += 1
            continue
        url = URL_BASE.format(numero=n)
        try:
            print(f"[{i}/{len(numeros)}] téléchargement de {url} ...", end=" ", flush=True)
            urllib.request.urlretrieve(url, chemin)
            print(f"{os.path.getsize(chemin) / 1e6:.1f} Mo")
            ok += 1
        except Exception as e:  # réseau coupé, fichier absent, etc.
            print(f"ÉCHEC ({e})")
            if os.path.exists(chemin):
                os.remove(chemin)
            echecs.append(n)
    print(f"\n{ok}/{len(numeros)} fichiers disponibles dans {dossier}/")
    if echecs:
        print("Échecs :", echecs, "→ relance la commande, ou télécharge-les à la main depuis",
              "https://engineering.case.edu/bearingdatacenter")
    return echecs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tout", action="store_true", help="télécharger tout le catalogue")
    args = parser.parse_args()
    numeros = list(catalogue()["numero"]) if args.tout else SELECTION_MINIMALE
    sys.exit(1 if telecharger(numeros) else 0)
