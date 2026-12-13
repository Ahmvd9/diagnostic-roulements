"""Interface Streamlit : squelette de départ.            ← À COMPLÉTER (rôle A)

Lancer depuis la racine du projet :
    streamlit run app.py

Ce qui marche déjà : choix de la source (simulation ou fichier CWRU), affichage du
signal temporel et des fréquences de défaut attendues. Les onglets d'analyse se
remplissent au fur et à mesure que les modules analyse/ et classification/ sont codés.
"""

import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

from config.parametres import CLASSES, REGIMES, FS, SEED, FENETRE_ANALYSE
from analyse.frequences_defaut import frequences_defaut
from signaux.simulation import simuler
from signaux.chargement import charger_fichier, fichiers_disponibles
from donnees.catalogue import catalogue

st.set_page_config(page_title="Diagnostic de roulements", layout="wide")
st.title("Diagnostic de défauts de roulements par analyse vibratoire")

# ------------------------------------------------------------------ panneau latéral
st.sidebar.header("Source du signal")
source = st.sidebar.radio("Source", ["Simulation", "Fichier CWRU"])

if source == "Simulation":
    classe = st.sidebar.selectbox("Classe simulée", CLASSES)
    charge = st.sidebar.selectbox("Charge moteur (HP)", list(REGIMES))
    rpm = REGIMES[charge]
    t, x = simuler(classe, rpm=rpm, rng=np.random.default_rng(SEED))
    titre = f"Simulation : {classe}, {rpm} tr/min"
else:
    dispo = fichiers_disponibles()
    if not dispo:
        st.warning("Aucune donnée trouvée. Lance d'abord : python -m donnees.telecharger")
        st.stop()
    cat = catalogue().set_index("numero").loc[dispo].reset_index()
    choix = st.sidebar.selectbox(
        "Fichier", cat.itertuples(index=False),
        format_func=lambda r: f"{r.numero} · {r.classe} · {r.diametre}\" · {r.charge} HP")
    d = charger_fichier(choix.numero)
    x, rpm, classe = d["signal"], d["rpm"], d["classe"]
    t = np.arange(len(x)) / FS
    titre = f"Fichier {choix.numero} : {classe}, {choix.diametre}\", {rpm:.0f} tr/min"

# ------------------------------------------------------------------ onglets
onglets = st.tabs(["Signal", "Spectre", "Enveloppe", "Indicateurs", "Classification"])

with onglets[0]:
    st.subheader(titre)
    duree = st.slider("Durée affichée (s)", 0.02, 1.0, 0.1)
    fig, ax = plt.subplots(figsize=(12, 3))
    m = t <= duree
    ax.plot(t[m], x[m], lw=0.6)
    ax.set_xlabel("temps (s)")
    ax.set_ylabel("accélération (g)")
    st.pyplot(fig)

    f = frequences_defaut(rpm)
    st.markdown("**Fréquences de défaut attendues à cette vitesse**")
    st.table({k: [f"{v:.1f} Hz"] for k, v in f.items()})

with onglets[1]:
    st.info("À faire : brancher analyse.spectre.spectre et spectrogramme.")
with onglets[2]:
    st.info("À faire : brancher analyse.enveloppe.spectre_enveloppe et marquer BPFI / BPFO / BSF2 sur le graphe.")
with onglets[3]:
    st.info("À faire : afficher analyse.indicateurs (RMS, kurtosis, facteur de crête…).")
with onglets[4]:
    st.info("À faire : afficher le diagnostic (règle experte et k-NN) et la matrice de confusion.")
