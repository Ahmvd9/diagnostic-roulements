"""VIBRA·DIAG : interface Streamlit du diagnostic de roulements par analyse vibratoire.

Lancer depuis la racine du projet :
    streamlit run app.py

Organisation :
    app.py                 barre latérale + onglets (chaîne de traitement numérotée)
    interface/theme.py     couleurs, CSS, logo et blocs HTML (bandeau, cartes)
    interface/calculs.py   appels aux modules du projet, mis en cache
    interface/graphes.py   graphiques Plotly
"""

import numpy as np
import pandas as pd
import streamlit as st

from config.parametres import (CLASSES, REGIMES, FS, SEED, FENETRE_ANALYSE, FENETRE_INDICATEURS,
                               BANDE_ENVELOPPE, ORDRE_FILTRE, FMAX_ENVELOPPE, FREQ_ATTENDUE,
                               TOLERANCE_PIC, K_VOISINS, INDICATEURS, RECOUVREMENT, N_HARMONIQUES,
                               CHARGES_TEST)
from analyse.frequences_defaut import frequences_defaut
from analyse.spectre import spectrogramme
from analyse.enveloppe import filtre_passe_bande, enveloppe
from signaux.chargement import fichiers_disponibles
from donnees.catalogue import catalogue
from interface import calculs, graphes
from interface.theme import (COULEURS, NOMS_FREQ, DETAIL_FREQ, fr, entier, html, injecter_css, logo_svg,
                             carte_indicateur, bloc_avis, titre_onglet)

st.set_page_config(page_title="VIBRA·DIAG", page_icon="⚙️", layout="wide")
injecter_css()

LIBELLES = {
    "normal": "✅ Roulement sain",
    "bague_exterieure": "⚠️ Défaut sur la bague extérieure",
    "bague_interieure": "⚠️ Défaut sur la bague intérieure",
    "bille": "⚠️ Défaut sur une bille",
}
# Même texte sans l'icône (pour les graphiques et les petites étiquettes)
NOMS = {c: LIBELLES[c].split(" ", 1)[1] for c in CLASSES}
FICHIER_PAR_DEFAUT = 130

# Noms affichés des indicateurs (colonnes de analyse/indicateurs.py)
NOMS_INDICATEURS = {
    "rms": "RMS (g)",
    "crete": "Crête (g)",
    "facteur_crete": "Facteur de crête",
    "kurtosis": "Kurtosis",
    "asymetrie": "Asymétrie",
    "energie_bpfi": "Énergie BPFI (g)",
    "energie_bpfo": "Énergie BPFO (g)",
    "energie_bsf2": "Énergie 2×BSF (g)",
}
DEFINITIONS_INDICATEURS = """
| Indicateur | Définition | Ce qu'il mesure |
|---|---|---|
| RMS | √(moyenne(x²)) | énergie du signal |
| Crête | max\\|x\\| | plus grand pic |
| Facteur de crête | crête / RMS | ≈ 3 pour un bruit gaussien, plus s'il y a des chocs |
| Kurtosis | E[(x−μ)⁴] / σ⁴ − 3 | ≈ 0 si gaussien, > 0 si chocs (impulsivité) |
| Asymétrie | E[(x−μ)³] / σ³ | symétrie de la distribution |
| Énergies | maxima du spectre d'enveloppe autour de BPFO, 2×BSF, BPFI | localisation du défaut |
"""


def couleur_classe(classe):
    """Vert pour un roulement sain, orange pour un défaut."""
    return COULEURS["sain"] if classe == "normal" else COULEURS["alerte"]


def protocole_en_clair(protocole):
    """Nom du protocole écrit par classification/experiences.py -> texte clair.
    'charge 3' -> 'Charge 3 ch non vue' ; 'diametre 0.007" exclu' -> 'Diamètre 0,007" non vu'."""
    mots = protocole.split()
    if mots[0] == "charge":
        return f"Charge {mots[1]} ch non vue"
    if mots[0] == "diametre":
        return f"Diamètre {mots[1].replace('.', ',')} non vu"
    return protocole


# ================================================================== barre latérale
with st.sidebar:
    html(f"""<div class="vd-logo">{logo_svg(58)}
             <div><div class="vd-logo-nom">VIBRA·DIAG</div>
             <div class="vd-logo-sous">Diagnostic vibratoire de roulement</div></div></div>""")

    html('<div class="vd-section">Source du signal</div>')
    source = st.segmented_control("Source du signal", ["Fichier CWRU", "Simulation"],
                                  default="Fichier CWRU", label_visibility="collapsed") or "Fichier CWRU"

    if source == "Simulation":
        html('<div class="vd-section">Simulation</div>')
        classe = st.selectbox("Classe simulée", CLASSES, format_func=lambda c: LIBELLES[c])
        charge = st.selectbox("Charge moteur (ch)", list(REGIMES), format_func=lambda h: f"{h} ch")
        rpm = REGIMES[charge]
        x = calculs.signal_simule(classe, rpm, SEED)
        nom_signal = f"Simulation · {NOMS[classe]}"
        diametre = None
        x_sain = None if classe == "normal" else calculs.signal_simule("normal", rpm, SEED + 1)
    else:
        disponibles = fichiers_disponibles()
        if not disponibles:
            st.warning("Aucune donnée trouvée. Lancer d'abord : python -m donnees.telecharger")
            st.stop()
        cat = catalogue().set_index("numero")

        def nom_fichier(n):
            c = cat.loc[n]
            # numéro, taille du défaut et charge d'abord : ce qui distingue les fichiers
            taille = f"{fr(c.diametre, 3)}\" · " if c.classe != "normal" else ""
            return f"{n}.mat · {taille}{c.charge} ch · {NOMS[c.classe]}"

        html('<div class="vd-section">Fichier CWRU</div>')
        defaut = disponibles.index(FICHIER_PAR_DEFAUT) if FICHIER_PAR_DEFAUT in disponibles else 0
        numero = st.selectbox("Fichier CWRU", disponibles, index=defaut, format_func=nom_fichier,
                              label_visibility="collapsed")
        d = calculs.charger(numero)
        x, rpm, classe, diametre, charge = d["signal"], d["rpm"], d["classe"], d["diametre"], d["charge"]
        nom_signal = f"{numero}.mat"
        n_sain = calculs.numero_sain(charge, disponibles)
        x_sain = calculs.charger(n_sain)["signal"] if (classe != "normal" and n_sain is not None) else None

    f_def = frequences_defaut(rpm)
    taille = f" · défaut {fr(diametre, 3)}\"" if diametre else ""
    html(f"""<div class="vd-infos">
             Charge : <b>{charge} ch</b><br>
             Vitesse : <b>{rpm:.0f} tr/min ({fr(f_def['fr'], 2)} Hz)</b><br>
             Classe : <b>{NOMS[classe]}</b>{taille}</div>""")

    superposer = st.checkbox("Superposer le roulement sain", value=True)
    x_sain_affiche = x_sain if superposer else None

    lignes = "".join(
        f"""<tr><td>{NOMS_FREQ[k]} <small>({DETAIL_FREQ[k]})</small></td><td class="num">{fr(f_def[k])}</td>
            <td><span class="vd-pastille" style="background:{COULEURS[k]}"></span></td></tr>"""
        for k in ("BPFO", "BSF2", "BPFI", "FTF"))
    html(f"""<div class="vd-section">Fréquences attendues <small>({rpm:.0f} tr/min)</small></div>
             <table class="vd-table"><tr><th>Fréquence</th><th style="text-align:right">Hz</th><th></th></tr>
             {lignes}</table>
             <div class="vd-note">Calculées à partir de la géométrie du roulement et de la vitesse mesurée :
             elles changent légèrement d'un fichier à l'autre.</div>""")


# ================================================================== en-tête
html(f"""<div class="vd-entete">
         <span class="vd-nom">VIBRA·DIAG</span>
         <span class="vd-sous-titre">Diagnostic vibratoire intelligent</span>
         <span class="vd-puces">
           <span class="vd-puce">Fs : <b>{entier(FS)} Hz</b></span>
           <span class="vd-puce">Ordre filtre : <b>{ORDRE_FILTRE}</b></span>
           <span class="vd-puce">Bande de démodulation : <b>{BANDE_ENVELOPPE[0]} – {BANDE_ENVELOPPE[1]} Hz</b></span>
         </span></div>""")

onglets = st.tabs(["00 · Vue d'ensemble", "01 · Signal", "02 · Spectre", "03 · Enveloppe", "04 · Filtre",
                   "05 · Indicateurs", "06 · Classification", "07 · Résultats"])

# Calculs communs à plusieurs onglets (en cache)
t = np.arange(len(x)) / FS
f_fft, A_fft = calculs.spectre_fft(x)
f_env, A_env = calculs.spectre_enveloppe_moyen(x)
table = calculs.indicateurs_fenetres(x, rpm)
table_sain = calculs.indicateurs_fenetres(x_sain, rpm) if x_sain is not None else None
verdict = calculs.diagnostic(x, rpm)
votes_regle, votes_knn, n_fenetres = calculs.votes(x, rpm)
# Courbes du roulement sain, seulement si la case « Superposer » est cochée
A_fft_sain = calculs.spectre_fft(x_sain_affiche)[1] if x_sain_affiche is not None else None
A_env_sain = calculs.spectre_enveloppe_moyen(x_sain_affiche)[1] if x_sain_affiche is not None else None
table_sain_affiche = table_sain if superposer else None

# ================================================================== 00 Vue d'ensemble
with onglets[0]:
    # ---- 1. Bandeau verdict
    est_defaut = verdict != "normal"
    couleur = couleur_classe(verdict)
    if est_defaut:
        cle = FREQ_ATTENDUE[verdict]                       # BPFO, BPFI ou BSF2
        f_pic, a_pic = calculs.pic_autour(f_env, A_env, f_def[cle])
        ecart = f_pic - f_def[cle]
        ecart_pct = 100 * ecart / f_def[cle]
        couleur_ecart = COULEURS["sain"] if abs(ecart_pct) <= 100 * TOLERANCE_PIC else COULEURS["alerte"]
        mesures = f"""
          <div class="vd-bloc"><span class="vd-etiquette">Pic mesuré (spectre d'enveloppe)</span>
            <span class="vd-mesure" style="color:{COULEURS[cle]}">{fr(f_pic)} Hz · {fr(a_pic, 3)} g</span></div>
          <div class="vd-sep"></div>
          <div class="vd-bloc"><span class="vd-etiquette">Fréquence attendue ({NOMS_FREQ[cle]})</span>
            <span class="vd-mesure" style="color:{COULEURS[cle]}">{fr(f_def[cle])} Hz</span></div>
          <div class="vd-sep"></div>
          <div class="vd-bloc"><span class="vd-etiquette">Écart</span>
            <span class="vd-mesure" style="color:{couleur_ecart}">{fr(ecart, 1, signe=True)} Hz
            <small>({fr(ecart_pct, 2, signe=True)} %)</small></span></div>"""
        pic = (f_pic, a_pic)
    else:
        energies = " · ".join(
            f'<span style="color:{COULEURS[k]}">{NOMS_FREQ[k]} {fr(table[f"energie_{k.lower()}"].median(), 3)} g</span>'
            for k in ("BPFO", "BSF2", "BPFI"))
        mesures = f"""
          <div class="vd-bloc"><span class="vd-etiquette">Spectre d'enveloppe</span>
            <span class="vd-mesure" style="color:{COULEURS['sain']}">Aucune raie de défaut dominante</span>
            <span class="vd-etiquette">Énergies médianes : {energies}</span></div>"""
        pic = None

    # Avis de chaque méthode : la classe qui a le plus de fenêtres, et combien
    avis = ""
    for nom, votes in (("Règle experte", votes_regle), (f"k-NN (k = {K_VOISINS})", votes_knn)):
        gagnant = max(votes, key=votes.get)
        avis += bloc_avis(nom, NOMS[gagnant], couleur_classe(gagnant), votes[gagnant], n_fenetres)

    accord = "" if verdict == classe else f' <b style="color:{COULEURS["alerte"]}">≠ verdict</b>'
    html(f"""<div class="vd-bandeau {'sain' if not est_defaut else ''}" style="border:1px solid {couleur}">
           <div class="vd-bandeau-gauche">
             <div class="vd-ligne">
               <div class="vd-bloc" style="margin-right:auto">
                 <span class="vd-etiquette">VERDICT</span>
                 <span class="vd-verdict-titre" style="color:{couleur}">{LIBELLES[verdict]}</span>
                 <span class="vd-etiquette">Étiquette réelle ({nom_signal}) : {LIBELLES[classe]}{accord}</span>
               </div>
               {logo_svg(95, defaut=est_defaut)}
             </div>
             <div class="vd-ligne">{mesures}<div class="vd-sep"></div><div class="vd-avis-pile">{avis}</div></div>
           </div>
         </div>""")

    # ---- 2. Cartes d'indicateurs (médiane des fenêtres, comparée au sain de même charge)
    if est_defaut:
        col_energie, nom_energie = f"energie_{FREQ_ATTENDUE[verdict].lower()}", NOMS_FREQ[FREQ_ATTENDUE[verdict]]
    else:   # sain : on montre la plus forte des trois énergies
        col_energie = max(("energie_bpfo", "energie_bsf2", "energie_bpfi"), key=lambda c: table[c].median())
        nom_energie = NOMS_FREQ[col_energie.split("_")[1].upper()]
    # (titre, unité, colonne, décimales, comparaison en rapport ×)
    cartes = [("RMS", "g", "rms", 3, True), ("Kurtosis", "", "kurtosis", 2, False),
              ("Facteur de crête", "", "facteur_crete", 2, True),
              (f"Énergie {nom_energie}", "g", col_energie, 3, True)]
    blocs = ""
    for titre, unite, col, dec, rapport in cartes:
        sain = table_sain[col].median() if table_sain is not None else None
        blocs += carte_indicateur(titre, unite, table[col].median(), dec, table[col], sain, rapport)
    html(f'<div class="vd-cartes">{blocs}</div>')

    # ---- 3, 4, 5. Signal, FFT, spectre d'enveloppe
    c1, c2, c3 = st.columns(3)
    with c1:
        m = t <= 0.1
        graphes.afficher(graphes.fig_temporel(t[m], x, x_sain_affiche, "Signal temporel (100 ms)"))
    with c2:
        graphes.afficher(graphes.fig_fft(f_fft, A_fft, A_fft_sain, f"Spectre FFT (0 – {FS // 2} Hz, log)"))
    with c3:
        graphes.afficher(graphes.fig_enveloppe(f_env, A_env, f_def, FMAX_ENVELOPPE, pic, A_env_sain,
                                              f"Spectre d'enveloppe (0 – {FMAX_ENVELOPPE} Hz)"))

    # ---- Pied de page
    html(f"""<div class="vd-pied">
           <span>Signal : <b>{nom_signal}</b></span>
           <span>Durée : <b>{fr(len(x) / FS)} s</b></span>
           <span>Vitesse réelle : <b>{rpm:.0f} tr/min ({fr(f_def['fr'], 2)} Hz)</b></span>
           <span>Fenêtres : <b>{entier(FENETRE_INDICATEURS)} pts</b> (indicateurs) · <b>{entier(FENETRE_ANALYSE)} pts</b>
             (spectres, résolution {fr(FS / FENETRE_ANALYSE, 1)} Hz)</span>
         </div>""")

# ================================================================== 01 Signal
with onglets[1]:
    titre_onglet("01", "Signal temporel",
                 "Accélération mesurée par le capteur (en g). Un défaut produit un choc à chaque passage "
                 "d'une bille : des pics qui se répètent à intervalle régulier.")
    duree = st.slider("Durée affichée (s)", 0.02, 1.0, 0.1, 0.01)
    m = t <= duree
    graphes.afficher(graphes.fig_temporel(t[m], x, x_sain_affiche, f"Signal temporel ({fr(duree, 2)} s)",
                                          hauteur=460))
    periodes = "".join(
        f'<span class="vd-puce" style="color:{COULEURS[k]}">{NOMS_FREQ[k]} ({DETAIL_FREQ[k]}) : '
        f'<b>{fr(1000 / f_def[k], 2)} ms</b></span>' for k in ("BPFO", "BSF2", "BPFI"))
    html(f"""<div class="vd-ligne" style="gap:.6rem;margin-top:.6rem">
             <span class="vd-etiquette">Période attendue entre deux chocs (T = 1 / f) :</span>{periodes}</div>""")

# ================================================================== 02 Spectre
with onglets[2]:
    titre_onglet("02", "Spectre FFT",
                 f"Fenêtre de Hann, spectre moyen sur des fenêtres de {entier(FENETRE_ANALYSE)} points. "
                 "Les chocs excitent une résonance de la structure : l'énergie monte dans la bande encadrée. "
                 "Mais les fréquences de défaut, elles, restent noyées dans le spectre direct.")
    graphes.afficher(graphes.fig_fft(f_fft, A_fft, A_fft_sain, f"Spectre moyen (0 – {FS // 2} Hz, échelle log)",
                                     hauteur=420))
    graphes.afficher(graphes.fig_zoom_basses(f_fft, A_fft, f_def, FMAX_ENVELOPPE,
                                             f"Zoom 0 – {FMAX_ENVELOPPE} Hz du spectre direct : pas de raie nette "
                                             "aux fréquences de défaut"))
    with st.expander("Spectrogramme (0,2 s)"):
        f_s, t_s, S = spectrogramme(x[: int(0.2 * FS)])
        graphes.afficher(graphes.fig_spectrogramme(t_s, f_s, S, "Chaque choc = un trait vertical dans la "
                                                                 "zone de résonance", hauteur=420))

# ================================================================== 03 Enveloppe
with onglets[3]:
    titre_onglet("03", "Analyse d'enveloppe",
                 f"Passe-bande {BANDE_ENVELOPPE[0]} – {BANDE_ENVELOPPE[1]} Hz → module du signal analytique "
                 "|Hilbert| → spectre de l'enveloppe. Le rythme des chocs devient une raie nette à la fréquence "
                 "du défaut.")
    segment = x[:FENETRE_ANALYSE]
    n = int(0.05 * FS)   # on montre 50 ms
    graphes.afficher(graphes.fig_filtre_et_enveloppe(t[:n], filtre_passe_bande(segment)[:n],
                                                     enveloppe(segment)[:n], "Signal filtré et son enveloppe (50 ms)"))
    graphes.afficher(graphes.fig_enveloppe(f_env, A_env, f_def, FMAX_ENVELOPPE, pic, A_env_sain,
                                           f"Spectre d'enveloppe moyen (0 – {FMAX_ENVELOPPE} Hz, échelle linéaire)",
                                           hauteur=420))
    blocs = ""
    for k in ("BPFO", "BSF2", "BPFI"):
        col = f"energie_{k.lower()}"
        sain = table_sain[col].median() if table_sain is not None else None
        blocs += carte_indicateur(f"Énergie {NOMS_FREQ[k]} <small>({DETAIL_FREQ[k]})</small>", "g",
                                  table[col].median(), 3, table[col], sain, couleur=COULEURS[k])
    html(f'<div class="vd-cartes" style="grid-template-columns:repeat(3,1fr)">{blocs}</div>')
    st.caption(f"Énergie = somme des maxima du spectre d'enveloppe à ± {fr(100 * TOLERANCE_PIC, 0)} % autour "
               f"de la fréquence et de ses harmoniques ({N_HARMONIQUES} au total), médiane sur les fenêtres de "
               f"{entier(FENETRE_INDICATEURS)} points.")

# ================================================================== 04 Filtre
with onglets[4]:
    f_h, H, zeros, poles = calculs.caracteristiques_filtre()
    max_p = np.abs(poles).max()
    couleur_stab = COULEURS["sain"] if max_p < 1 else COULEURS["alerte"]
    titre_onglet("04", "Validation du filtre passe-bande",
                 f"Butterworth d'ordre {ORDRE_FILTRE}, bande {BANDE_ENVELOPPE[0]} – {BANDE_ENVELOPPE[1]} Hz, "
                 "appliqué avec sosfiltfilt : un passage aller puis un passage retour, donc module au carré "
                 "et phase nulle (pas de décalage des chocs).")
    html(f"""<div class="vd-ligne" style="gap:.6rem;margin-bottom:.8rem">
             <span class="vd-puce">Ordre : <b>{ORDRE_FILTRE}</b> (passe-bande → {len(poles)} pôles)</span>
             <span class="vd-puce">Pôles : <b>{len(poles)}</b> · Zéros : <b>{len(zeros)}</b></span>
             <span class="vd-puce" style="color:{couleur_stab};border-color:{couleur_stab}">
               {'stable' if max_p < 1 else 'INSTABLE'} · max |p| = <b>{fr(max_p, 4)}</b></span></div>""")
    c1, c2 = st.columns(2)
    with c1:
        graphes.afficher(graphes.fig_module(f_h, H, "Module de la réponse en fréquence"))
    with c2:
        graphes.afficher(graphes.fig_phase(f_h, H, "Phase de la réponse en fréquence"))
    c3, c4 = st.columns([1, 1.45])
    with c3:
        graphes.afficher(graphes.fig_poles_zeros(zeros, poles, "Pôles et zéros (plan z)", hauteur=560))
    with c4:
        x_filtre = calculs.signal_filtre(x)
        n = int(0.05 * FS)
        graphes.afficher(graphes.fig_avant_apres(t[:n], x[:n], x_filtre[:n], "Signal avant / après filtrage (50 ms)",
                                                 hauteur=270))
        graphes.afficher(graphes.fig_spectres_avant_apres(f_fft, A_fft, calculs.spectre_fft(x_filtre)[1],
                                                          "Spectre avant / après filtrage", hauteur=275))

# ================================================================== 05 Indicateurs
with onglets[5]:
    titre_onglet("05", "Indicateurs",
                 f"Calculés sur chacune des {len(table)} fenêtres de {entier(FENETRE_INDICATEURS)} points "
                 f"(recouvrement {fr(100 * RECOUVREMENT, 0)} %). Le tableau donne la médiane des fenêtres.")
    c1, c2 = st.columns([1, 1.6])
    with c1:
        medianes = {"Indicateur": [NOMS_INDICATEURS[i] for i in INDICATEURS],
                    "Signal analysé": [table[i].median() for i in INDICATEURS]}
        if table_sain is not None:
            medianes["Roulement sain"] = [table_sain[i].median() for i in INDICATEURS]
        st.dataframe(pd.DataFrame(medianes), hide_index=True, width="stretch", height=350,
                     column_config={"Signal analysé": st.column_config.NumberColumn(format="%.3f"),
                                    "Roulement sain": st.column_config.NumberColumn(format="%.3f")})
        with st.expander("Définitions"):
            st.markdown(DEFINITIONS_INDICATEURS)
    with c2:
        choix = st.selectbox("Indicateur tracé", INDICATEURS, index=INDICATEURS.index("kurtosis"),
                             format_func=NOMS_INDICATEURS.get)
        valeurs_sain = table_sain_affiche[choix] if table_sain_affiche is not None else None
        graphes.afficher(graphes.fig_indicateur(table[choix], valeurs_sain, NOMS_INDICATEURS[choix], hauteur=420))

# ================================================================== 06 Classification
with onglets[6]:
    titre_onglet("06", "Classification",
                 f"Chaque fenêtre de {entier(FENETRE_INDICATEURS)} points est classée par deux méthodes. "
                 "Le verdict est le vote majoritaire du k-NN (diagnostiquer_signal).")
    html(f"""<div class="vd-ligne" style="margin-bottom:.8rem">
             <span class="vd-verdict-titre" style="color:{couleur_classe(verdict)}">{LIBELLES[verdict]}</span>
             <span class="vd-etiquette">Étiquette réelle ({nom_signal}) : {LIBELLES[classe]}</span></div>""")
    graphes.afficher(graphes.fig_votes(votes_regle, votes_knn, n_fenetres, NOMS, hauteur=400))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""**Règle experte** (sans apprentissage)
- si kurtosis < {fr(calculs.SEUIL_KURTOSIS, 1)} → roulement sain ;
- sinon, la classe est celle dont la fréquence (BPFO, 2×BSF ou BPFI) a la plus forte énergie
  dans le spectre d'enveloppe.""")
    with c2:
        st.markdown(f"""**k plus proches voisins** (k = {K_VOISINS})
- indicateurs normalisés (StandardScaler), puis vote des {K_VOISINS} fenêtres d'entraînement les plus proches ;
- le modèle de l'interface est entraîné sur tous les fichiers : les scores honnêtes
  (fichiers de test jamais vus) sont dans l'onglet **07 · Résultats**.""")

# ================================================================== 07 Résultats
with onglets[7]:
    titre_onglet("07", "Résultats",
                 "Évaluation honnête : entraînement et test séparés par charge (ou par taille de défaut), "
                 "jamais fenêtre par fenêtre.")
    resultats = calculs.resultats_experiences()
    if resultats is None:
        st.info("Lancer d'abord python -m classification.experiences")
    else:
        scores, table_tout, matrices = resultats
        methodes = {"regle": "Règle experte", "knn": f"k-NN (k = {K_VOISINS})"}
        tableau = scores.pivot(index="protocole", columns="methode", values="exactitude")
        # Tableau en HTML : une barre par exactitude, valeur écrite avec une virgule décimale
        def cellule(exactitude):
            pourcent = 100 * exactitude
            return (f'<td><div style="display:flex;align-items:center;gap:.8rem">'
                    f'<div style="flex:1;height:.55rem;background:{COULEURS["grille"]};border-radius:4px">'
                    f'<div style="width:{pourcent:.1f}%;height:100%;background:{COULEURS["BPFO"]};border-radius:4px">'
                    f'</div></div><span class="num" style="font-family:\'JetBrains Mono\';min-width:5.5rem;'
                    f'text-align:right;color:{COULEURS["texte"]}">{fr(pourcent, 1)} %</span></div></td>')
        lignes = "".join(f'<tr><td style="color:{COULEURS["texte"]}">{protocole_en_clair(p)}</td>'
                         + "".join(cellule(tableau.loc[p, m]) for m in methodes) + "</tr>"
                         for p in scores["protocole"].unique())
        entetes = "".join(f"<th>{nom}</th>" for nom in methodes.values())
        html(f"""<table class="vd-table" style="font-size:1.05rem;margin-bottom:1rem">
                 <tr><th style="width:30%">Protocole de test (exactitude)</th>{entetes}</tr>{lignes}</table>""")
        charges_test = ", ".join(str(c) for c in CHARGES_TEST)
        c1, c2 = st.columns(2)
        for colonne, (methode, (exactitude, matrice)) in zip((c1, c2), matrices.items()):
            with colonne:
                graphes.afficher(graphes.fig_confusion(
                    matrice, NOMS, f"{methodes[methode]} · test charge {charges_test} : {fr(100 * exactitude, 1)} %"))
        choix = st.selectbox("Indicateur des boîtes à moustaches", INDICATEURS, index=INDICATEURS.index("kurtosis"),
                             format_func=NOMS_INDICATEURS.get, key="boites")
        graphes.afficher(graphes.fig_boites(table_tout, choix, NOMS_INDICATEURS[choix], NOMS))
