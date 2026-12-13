# Diagnostic de défauts de roulements par analyse vibratoire

Projet de matière — Traitement du signal, EPT DIC1 (2026-2027).

**Problématique.** Peut-on détecter un défaut de roulement et identifier où il se trouve
(bague intérieure, bague extérieure, bille) à partir du seul signal de vibration,
avec les outils du cours (FFT, filtrage, transformée de Hilbert, indicateurs statistiques) ?

**Données.** Banc d'essai de la Case Western Reserve University (CWRU Bearing Data Center) :
vibrations d'un roulement SKF 6205 sain ou avec un défaut artificiel, à 4 charges moteur.

---

## Installation (une seule fois)

Depuis la racine du projet, dans un terminal (invite de commandes Windows) :

```bat
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

Vérifier que le bon Python est utilisé : `where python` doit afficher en premier `...\.venv\Scripts\python.exe`.

## Télécharger les données (une seule fois, ~90 Mo)

```bat
python -m donnees.telecharger
```

Les fichiers `.mat` arrivent dans `donnees/brut/`. Ils ne sont pas envoyés sur GitHub (trop lourds) :
chaque membre lance cette commande sur sa machine. `--tout` télécharge les 40 fichiers du catalogue.

## Vérifier que tout marche

```bat
python demarrage.py        :: bibliothèques, fréquences de défaut, un signal par classe
python -m pytest -q        :: tests du socle (6 tests doivent passer)
streamlit run app.py       :: interface (squelette)
```

---

## Structure et état d'avancement

| Fichier | Contenu | État |
|---|---|---|
| `config/parametres.py` | Tous les paramètres (acquisition, géométrie, fenêtres, filtre, classification) | ✅ fait |
| `donnees/catalogue.py` | Les 40 fichiers CWRU retenus : classe, diamètre du défaut, charge, vitesse | ✅ fait |
| `donnees/telecharger.py` | Téléchargement des fichiers depuis le site CWRU | ✅ fait |
| `signaux/chargement.py` | Lecture des `.mat`, ramène les fichiers normaux de 48 à 12 kHz, découpage en fenêtres | ✅ fait |
| `signaux/simulation.py` | Signal de roulement simulé (sain / défectueux) pour tester sans données | ✅ fait |
| `analyse/frequences_defaut.py` | Fréquences de défaut BPFI, BPFO, BSF, FTF depuis la géométrie | ✅ fait |
| `analyse/spectre.py` | FFT, spectrogramme | ⏳ à faire (A) |
| `analyse/enveloppe.py` | Passe-bande, Hilbert, spectre d'enveloppe | ⏳ à faire (B) |
| `analyse/indicateurs.py` | RMS, kurtosis, facteur de crête, énergies aux fréquences de défaut | ⏳ à faire (C) |
| `classification/classifieur.py` | Règle experte, k plus proches voisins, matrice de confusion | ⏳ à faire (C) |
| `app.py` | Interface Streamlit : signal et fréquences de défaut OK, onglets d'analyse à brancher | 🟡 squelette (A) |
| `tests/test_socle.py` | Tests du socle | ✅ fait |

Chaque fichier « à faire » contient déjà les fonctions à écrire, leur entrée/sortie
attendue, les formules et des indices.

## Règles d'équipe

- Tous les paramètres sont dans `config/parametres.py`, jamais en dur ailleurs.
- Tout l'aléatoire passe par `np.random.default_rng(SEED)`.
- Lancer les scripts **depuis la racine** avec `python -m dossier.fichier` (sinon `No module named 'config'`).
- Jamais de travail direct sur `main` : une branche par tâche (`a-spectre`, `b-enveloppe`, `c-indicateurs`…), fusion par pull request.
- Avant chaque pull request : `python -m pytest -q` doit passer.
