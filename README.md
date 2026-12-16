# VIBRA·DIAG — Diagnostic de défauts de roulements par analyse vibratoire

Projet de matière — **Traitement du signal**, École Polytechnique de Thiès, DIC1, 2026-2027.
Encadrement : Mme Ndèye Fatou Ngom Diop.

| Membre | Contribution |
|---|---|
| Cheikhna Ahmad Tidiane Diallo | Socle du projet, analyse spectrale et choix de la bande, interface graphique |
| Ndeye Yarame Diop | Filtrage passe-bande et analyse d'enveloppe (Hilbert) |
| Aminata Ndack Fall | Indicateurs statistiques, classification et évaluation |

## Problématique

À partir d'un simple signal d'accélération 1D mesuré sur un moteur, peut-on dire automatiquement
si le roulement est sain, et sinon où se trouve le défaut : bague extérieure, bague intérieure
ou bille ?

Un défaut produit un choc à chaque passage de bille. Ces chocs se répètent à une fréquence fixée
par la géométrie du roulement et la vitesse de l'arbre (à 1797 tr/min : BPFO = 107,4 Hz,
BPFI = 162,2 Hz, 2×BSF = 141,2 Hz). Le projet retrouve ce rythme dans le signal pour localiser
le défaut.

## Données

Banc d'essai de la Case Western Reserve University (CWRU Bearing Data Center) : roulement
SKF 6205, accéléromètre côté entraînement, défauts artificiels de 0,007" et 0,021",
4 charges moteur (0 à 3 ch, 1797 à 1730 tr/min). 28 fichiers sont utilisés : 4 sains et
24 avec défaut, échantillonnés à 12 kHz (les fichiers sains, à 48 kHz, sont ramenés à 12 kHz).

Les fichiers `.mat` ne sont pas versionnés : ils se téléchargent avec la commande ci-dessous.

## Chaîne de traitement

1. **Chargement** : lecture du fichier, rééchantillonnage, découpage en fenêtres.
2. **Spectre FFT** (fenêtre de Hann) : met en évidence la résonance excitée par les chocs.
3. **Filtre passe-bande** Butterworth d'ordre 4, 2400–4000 Hz, appliqué en aller-retour (phase nulle).
4. **Enveloppe** : module du signal analytique (transformée de Hilbert).
5. **Spectre d'enveloppe** (0–500 Hz) : pic à la fréquence de défaut et à ses harmoniques.
6. **Indicateurs** par fenêtre de 2048 points : RMS, crête, facteur de crête, kurtosis,
   asymétrie, énergies de l'enveloppe autour de BPFO, BPFI et 2×BSF.
7. **Classification** : règle experte (seuil de kurtosis puis fréquence dominante) et
   k plus proches voisins (k = 5).

## Installation

Python 3.11 ou plus récent. Depuis la racine du projet (invite de commandes Windows) :

```bat
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
python -m donnees.telecharger
```

Sous Linux ou macOS, activer l'environnement avec `source .venv/bin/activate`.
`python -m donnees.telecharger --tout` télécharge les 40 fichiers du catalogue au lieu des 28.

## Utilisation

```bat
python demarrage.py                    :: contrôle de l'installation, un signal par classe
python -m pytest -q                    :: tests (6 tests)
python -m classification.experiences   :: évaluation : scores, matrices de confusion (dossier resultats/)
streamlit run app.py                   :: interface graphique
```

Lancer `python -m classification.experiences` avant l'interface : l'onglet Résultats en a besoin,
et le diagnostic s'affiche plus vite.

## Interface

L'interface suit la chaîne de traitement, en 8 onglets :

| Onglet | Contenu |
|---|---|
| 00 · Vue d'ensemble | Verdict, pic mesuré contre fréquence attendue, indicateurs comparés au sain, signal, FFT et spectre d'enveloppe |
| 01 · Signal | Signal temporel, roulement sain superposé, période attendue des chocs |
| 02 · Spectre | Spectre FFT avec la bande de démodulation, zoom 0–500 Hz, spectrogramme |
| 03 · Enveloppe | Signal filtré, enveloppe, spectre d'enveloppe avec fréquences de défaut |
| 04 · Filtre | Validation du filtre : module, phase, pôles et zéros, avant / après |
| 05 · Indicateurs | Indicateurs fenêtre par fenêtre, comparés au roulement sain |
| 06 · Classification | Votes de la règle experte et du k-NN |
| 07 · Résultats | Scores des protocoles d'évaluation, matrices de confusion, distributions |

La source peut être un fichier CWRU ou un signal simulé dont on connaît la réponse.

## Résultats

Entraînement et test sont séparés par condition de fonctionnement, jamais fenêtre par fenêtre,
pour éviter la fuite de données.

| Protocole de test | Règle experte | k-NN (k = 5) |
|---|---|---|
| Charge 3 ch non vue | 71,5 % | 100 % |
| Diamètre 0,007" non vu | 69,3 % | 81,7 % |
| Diamètre 0,021" non vu | 71,0 % | 96,7 % |

- Les défauts de bague sont identifiés par leur fréquence : pic d'enveloppe à 107,6 Hz pour
  107,3 Hz attendus sur le fichier 130 (bague extérieure).
- La règle experte classe tous les défauts de bille comme sains : leur kurtosis est proche de 0
  (pas de chocs nets). Le k-NN les reconnaît grâce au RMS.
- Dans l'interface, le k-NN est entraîné sur tous les fichiers : le diagnostic affiché sert à la
  démonstration, les performances sont celles du tableau ci-dessus.

## Organisation du code

```
config/parametres.py          toutes les constantes du projet
donnees/                      catalogue des fichiers CWRU, téléchargement
signaux/                      chargement et découpage, simulation
analyse/frequences_defaut.py  BPFO, BPFI, BSF, FTF selon la vitesse
analyse/spectre.py            spectre FFT, spectrogramme
analyse/enveloppe.py          passe-bande, enveloppe de Hilbert, spectre d'enveloppe
analyse/indicateurs.py        indicateurs temporels et fréquentiels
classification/               règle experte, k-NN, protocoles d'évaluation
interface/                    thème, calculs mis en cache, graphiques de l'interface
app.py                        interface Streamlit
tests/                        tests automatiques
```

## Limites et perspectives

- Bande de démodulation choisie à la main : le kurtogramme permettrait de l'automatiser.
- Défauts artificiels (électroérosion) : à valider sur des défauts d'usure naturelle.
- Défauts de bille peu impulsifs sur ces données, difficiles à détecter par l'enveloppe.
- Suivi des indicateurs dans le temps pour estimer la durée de vie restante.

## Références

- Case Western Reserve University, Bearing Data Center.
- R. B. Randall, J. Antoni, « Rolling element bearing diagnostics – A tutorial »,
  Mechanical Systems and Signal Processing, 25(2), 2011.
- W. A. Smith, R. B. Randall, « Rolling element bearing diagnostics using the Case Western
  Reserve University data: A benchmark study », Mechanical Systems and Signal Processing, 64-65, 2015.
