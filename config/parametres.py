"""Paramètres du projet : diagnostic de défauts de roulements par analyse vibratoire.

Règle d'équipe : aucun paramètre n'est écrit en dur ailleurs. Tout le monde lit ici.
Les valeurs marquées « à régler » sont des points de départ raisonnables :
les ajuster fait partie du travail, et chaque changement doit être justifié dans le rapport.
"""

# ---------------------------------------------------------------------------
# 1. Reproductibilité
# ---------------------------------------------------------------------------
SEED = 42  # graine commune pour tout l'aléatoire (simulation, découpage train/test)

# ---------------------------------------------------------------------------
# 2. Acquisition (banc d'essai CWRU)
# ---------------------------------------------------------------------------
FS = 12_000             # Hz : fréquence d'échantillonnage de travail (fichiers défauts « 12k Drive End »)
FS_NORMAL = 48_000      # Hz : les fichiers « Normal Baseline » (97 à 100) sont enregistrés à 48 kHz
FACTEUR_REECH = FS_NORMAL // FS   # = 4 : on ramène les fichiers normaux à 12 kHz (décimation par 4)
CAPTEUR = "DE"          # accéléromètre côté entraînement (Drive End), là où sont les défauts étudiés

URL_BASE = "https://engineering.case.edu/sites/default/files/{numero}.mat"
DOSSIER_DONNEES = "donnees/brut"

# ---------------------------------------------------------------------------
# 3. Géométrie du roulement côté entraînement : SKF 6205-2RS JEM (roulement à billes)
#    Source : CWRU Bearing Data Center, page « Bearing Information » (dimensions en pouces)
# ---------------------------------------------------------------------------
ROULEMENT = {
    "n_billes": 9,               # nombre d'éléments roulants
    "d_bille": 0.3126,           # diamètre d'une bille (pouces)
    "D_primitif": 1.537,         # diamètre primitif = diamètre du cercle passant par le centre des billes (pouces)
    "angle_contact_deg": 0.0,    # angle de contact (0 pour un roulement rigide à billes)
}

# Multiplicateurs officiels publiés par CWRU (fréquence de défaut = multiplicateur × fréquence de rotation)
# Servent à vérifier le calcul fait à partir de la géométrie (voir analyse/frequences_defaut.py).
MULTIPLICATEURS_CWRU = {
    "BPFI": 5.4152,    # bague intérieure (Ball Pass Frequency, Inner race)
    "BPFO": 3.5848,    # bague extérieure (Ball Pass Frequency, Outer race)
    "FTF": 0.39828,    # cage (Fundamental Train Frequency)
    "BSF2": 4.7135,    # élément roulant : 2 × fréquence de rotation propre de la bille
}

# Régimes de fonctionnement : charge moteur (HP) → vitesse approximative (tr/min)
REGIMES = {0: 1797, 1: 1772, 2: 1750, 3: 1730}

# ---------------------------------------------------------------------------
# 4. Classes de diagnostic
# ---------------------------------------------------------------------------
CLASSES = ["normal", "bague_interieure", "bille", "bague_exterieure"]
# Fréquence de défaut attendue pour chaque classe (None = pas de défaut)
FREQ_ATTENDUE = {
    "normal": None,
    "bague_interieure": "BPFI",
    "bille": "BSF2",
    "bague_exterieure": "BPFO",
}

# Diamètres de défaut retenus (pouces). 0.028" existe mais sans bague extérieure : on l'écarte.
DIAMETRES = [0.007, 0.014, 0.021]

# ---------------------------------------------------------------------------
# 5. Découpage en fenêtres
# ---------------------------------------------------------------------------
# Fenêtre longue pour l'analyse spectrale et l'enveloppe :
#   résolution fréquentielle = FS / N = 12000 / 12000 = 1 Hz,
#   assez fine pour séparer BPFO ≈ 107 Hz, BSF2 ≈ 141 Hz et BPFI ≈ 162 Hz.
FENETRE_ANALYSE = 12_000          # échantillons (1 s)

# Fenêtre courte pour les indicateurs statistiques et la classification :
#   ≈ 0,17 s, soit environ 5 tours d'arbre ; donne beaucoup d'exemples par fichier.
FENETRE_INDICATEURS = 2_048       # échantillons
RECOUVREMENT = 0.5                # 50 % de recouvrement entre fenêtres successives

# ---------------------------------------------------------------------------
# 6. Analyse spectrale et d'enveloppe (à régler)
# ---------------------------------------------------------------------------
FENETRE_PONDERATION = "hann"      # fenêtre de pondération avant FFT (limite les fuites spectrales)

# Bande du filtre passe-bande avant l'enveloppe : elle doit encadrer une zone de
# résonance de la structure, excitée par les chocs du défaut. À choisir en regardant
# le spectre des signaux défectueux (là où l'énergie augmente par rapport au signal normal).
BANDE_ENVELOPPE = (2_400, 4_000)  # Hz : zone où les 3 défauts dépassent le sain d'un facteur ~10
                                  # (spectre moyen, fichiers 97, 105, 118, 130) ; au-delà de 4 kHz,
                                  # le signal sain a ses propres pics (4,1-4,4 kHz)
                                  
ORDRE_FILTRE = 4                  # ordre du Butterworth passe-bande

FMAX_ENVELOPPE = 500              # Hz : on n'affiche le spectre d'enveloppe que jusqu'à 500 Hz
TOLERANCE_PIC = 0.03              # ± 3 % autour de la fréquence théorique (glissement des billes)
N_HARMONIQUES = 3                 # on cherche le pic et ses 2 premières harmoniques

# ---------------------------------------------------------------------------
# 7. Indicateurs et classification
# ---------------------------------------------------------------------------
INDICATEURS = ["rms", "crete", "facteur_crete", "kurtosis", "asymetrie",
               "energie_bpfi", "energie_bpfo", "energie_bsf2"]
K_VOISINS = 5                     # k plus proches voisins (à régler)
# Séparation entraînement / test PAR CHARGE (et pas fenêtre par fenêtre), pour éviter
# que deux morceaux du même enregistrement se retrouvent des deux côtés.
CHARGES_ENTRAINEMENT = [0, 1, 2]
CHARGES_TEST = [3]

# ---------------------------------------------------------------------------
# 8. Simulation (pour tester la chaîne sans les vraies données)
# ---------------------------------------------------------------------------
SIMULATION = {
    "duree": 2.0,               # s
    "f_resonance": 3_500,       # Hz : fréquence propre excitée par chaque choc
    "amortissement": 800,       # 1/s : décroissance de chaque réponse impulsionnelle
    "amplitude_choc": 3.0,
    "gigue": 0.01,              # 1 % d'irrégularité sur l'intervalle entre chocs (glissement)
    "amplitude_balourd": 0.3,   # composante à la fréquence de rotation (balourd normal)
    "sigma_bruit": 0.3,         # écart-type du bruit blanc de mesure
}
