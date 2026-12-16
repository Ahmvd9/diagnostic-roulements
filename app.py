"""Interface Streamlit du projet : diagnostic de roulements par analyse vibratoire.

Lancer depuis la racine du projet :
    streamlit run app.py

"""

import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

from config.parametres import (CLASSES, REGIMES, FS, SEED, FENETRE_ANALYSE,
                               RECOUVREMENT, BANDE_ENVELOPPE, FMAX_ENVELOPPE)
from analyse.frequences_defaut import frequences_defaut
from analyse.spectre import spectre_moyen, spectrogramme
from signaux.simulation import simuler
from signaux.chargement import charger_fichier, fichiers_disponibles, decouper
from donnees.catalogue import catalogue

st.set_page_config(page_title="Diagnostic de roulements", layout="wide")
st.title("Diagnostic de défauts de roulements par analyse vibratoire")

COULEURS_DEFAUT = {"BPFO": "tab:blue", "BSF2": "tab:green", "BPFI": "tab:red"}
NOMS_DEFAUT = {"BPFO": "BPFO (bague ext.)", "BSF2": "2×BSF (bille)", "BPFI": "BPFI (bague int.)"}
LIBELLES = {
    "normal": "✅ Roulement sain",
    "bague_exterieure": "⚠️ Défaut sur la bague extérieure",
    "bague_interieure": "⚠️ Défaut sur la bague intérieure",
    "bille": "⚠️ Défaut sur une bille",
}

# ------------------------------------------------------------------ fonctions mises en cache
@st.cache_data
def charger(numero):
    d = charger_fichier(numero)
    return d["signal"], d["rpm"], d["classe"], d["diametre"], d["charge"]


@st.cache_data
def spectre_du_signal(x):
    return spectre_moyen(decouper(x, FENETRE_ANALYSE, RECOUVREMENT))


def marquer_frequences(ax, f_def, fmax, harmoniques=3):
    """Traits verticaux aux fréquences de défaut et à leurs harmoniques."""
    for cle, couleur in COULEURS_DEFAUT.items():
        for k in range(1, harmoniques + 1):
            if k * f_def[cle] <= fmax:
                ax.axvline(k * f_def[cle], color=couleur, ls="--", lw=0.9, alpha=0.8,
                           label=NOMS_DEFAUT[cle] if k == 1 else None)


# ------------------------------------------------------------------ panneau latéral
st.sidebar.header("Signal analysé")
source = st.sidebar.radio("Source", ["Fichier CWRU", "Simulation"])

if source == "Simulation":
    classe = st.sidebar.selectbox("Classe simulée", CLASSES)
    charge = st.sidebar.selectbox("Charge moteur (HP)", list(REGIMES))
    rpm = REGIMES[charge]
    _, x = simuler(classe, rpm=rpm, rng=np.random.default_rng(SEED))
    titre = f"Simulation : {LIBELLES[classe]}, {rpm} tr/min"
else:
    dispo = fichiers_disponibles()
    if not dispo:
        st.warning("Aucune donnée trouvée. Lance d'abord : python -m donnees.telecharger")
        st.stop()
    cat = catalogue().set_index("numero").loc[dispo].reset_index()
    choix = st.sidebar.selectbox(
        "Fichier", cat.itertuples(index=False),
        format_func=lambda r: f"{r.numero} · {r.classe} · {r.diametre}\" · {r.charge} HP")
    x, rpm, classe, diametre, charge = charger(choix.numero)
    titre = f"Fichier {choix.numero} : {LIBELLES[classe]}, défaut {diametre}\", {charge} HP, {rpm:.0f} tr/min"

comparer = st.sidebar.checkbox("Comparer au roulement sain (même charge)", value=True)
x_sain = None
if comparer and classe != "normal":
    if source == "Simulation":
        _, x_sain = simuler("normal", rpm=rpm, rng=np.random.default_rng(SEED + 1))
    else:
        n_sain = catalogue().query("classe == 'normal' and charge == @charge").numero
        n_sain = [n for n in n_sain if n in dispo]
        if n_sain:
            x_sain = charger(n_sain[0])[0]

f_def = frequences_defaut(rpm)
t = np.arange(len(x)) / FS
st.sidebar.markdown("**Fréquences de défaut attendues**")
st.sidebar.table({NOMS_DEFAUT[k]: [f"{f_def[k]:.1f} Hz"] for k in COULEURS_DEFAUT})

st.subheader(titre)
onglets = st.tabs(["Signal", "Spectre", "Enveloppe", "Indicateurs", "Classification"])

# ------------------------------------------------------------------ 1. Signal
with onglets[0]:
    duree = st.slider("Durée affichée (s)", 0.02, 1.0, 0.1)
    fig, ax = plt.subplots(figsize=(12, 3.2))
    m = t <= duree
    if x_sain is not None:
        ax.plot(t[m], x_sain[:m.sum()], lw=0.6, color="0.6", label="sain")
    ax.plot(t[m], x[m], lw=0.6, label=classe)
    ax.set_xlabel("temps (s)"); ax.set_ylabel("accélération (g)"); ax.legend(loc="upper right")
    st.pyplot(fig)
    st.caption(f"Période attendue des chocs : {1000 / f_def['BPFO']:.1f} ms (bague ext.), "
               f"{1000 / f_def['BPFI']:.1f} ms (bague int.), {1000 / f_def['BSF2']:.1f} ms (bille).")

# ------------------------------------------------------------------ 2. Spectre
with onglets[1]:
    f, A = spectre_du_signal(x)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7.5))
    if x_sain is not None:
        _, A_sain = spectre_du_signal(x_sain)
        ax1.semilogy(f, A_sain, color="0.6", lw=0.6, label="sain")
    ax1.semilogy(f, A, lw=0.6, label=classe)
    ax1.axvspan(*BANDE_ENVELOPPE, color="orange", alpha=0.15, label="bande de l'enveloppe")
    ax1.set_xlabel("fréquence (Hz)"); ax1.set_ylabel("amplitude (g)")
    ax1.set_title("Spectre moyen : la zone de résonance (orange) s'élève quand il y a un défaut")
    ax1.legend(loc="lower left", fontsize=8)

    m = f <= FMAX_ENVELOPPE
    ax2.plot(f[m], A[m], lw=0.8, color="0.2")
    marquer_frequences(ax2, f_def, FMAX_ENVELOPPE)
    ax2.set_xlabel("fréquence (Hz)"); ax2.set_ylabel("amplitude (g)")
    ax2.set_title("Zoom 0-500 Hz : les fréquences de défaut sont noyées dans le spectre direct")
    ax2.legend(fontsize=8, loc="upper right")
    plt.tight_layout()
    st.pyplot(fig)

    with st.expander("Spectrogramme (0,2 s)"):
        fs_, ts_, S = spectrogramme(x[: int(0.2 * FS)])
        fig, ax = plt.subplots(figsize=(12, 3.5))
        ax.pcolormesh(ts_, fs_, S, shading="auto", cmap="magma")
        ax.axhspan(*BANDE_ENVELOPPE, color="cyan", alpha=0.08)
        ax.set_xlabel("temps (s)"); ax.set_ylabel("fréquence (Hz)")
        ax.set_title("Chaque choc apparaît comme un trait vertical dans la zone de résonance")
        st.pyplot(fig)

# ------------------------------------------------------------------ 3. Enveloppe (B)
with onglets[2]:
    try:
        from analyse.enveloppe import spectre_enveloppe
        fe, Ae = spectre_enveloppe(x[:FENETRE_ANALYSE])
        fig, ax = plt.subplots(figsize=(12, 4))
        ax.plot(fe, Ae, lw=0.8, color="0.2")
        marquer_frequences(ax, f_def, FMAX_ENVELOPPE)
        ax.set_xlabel("fréquence (Hz)"); ax.set_ylabel("amplitude")
        ax.set_title(f"Spectre d'enveloppe (bande {BANDE_ENVELOPPE[0]}-{BANDE_ENVELOPPE[1]} Hz)")
        ax.legend(fontsize=8, loc="upper right")
        st.pyplot(fig)
    except NotImplementedError:
        st.info("En attente de B : analyse/enveloppe.py (spectre_enveloppe).")

# ------------------------------------------------------------------ 4. Indicateurs (C)
with onglets[3]:
    try:
        from analyse.indicateurs import indicateurs_temporels
        ind = indicateurs_temporels(x[:FENETRE_ANALYSE])
        lignes = {classe: ind}
        if x_sain is not None:
            lignes["sain"] = indicateurs_temporels(x_sain[:FENETRE_ANALYSE])
        st.table({k: {n: round(v, 3) for n, v in d.items()} for k, d in lignes.items()})
    except NotImplementedError:
        st.info("En attente de C : analyse/indicateurs.py (indicateurs_temporels).")

# ------------------------------------------------------------------ 5. Classification (C)
with onglets[4]:
    try:
        from classification.classifieur import diagnostiquer_signal
        verdict = diagnostiquer_signal(x, rpm)
        if verdict == "normal":
            st.success(LIBELLES[verdict])
        else:
            st.error(LIBELLES[verdict])
        st.caption(f"Vraie classe du fichier : {LIBELLES.get(classe, classe)}")
    except (NotImplementedError, ImportError):
        st.info("En attente de C : classification/classifieur.py. L'interface attend une fonction "
                "diagnostiquer_signal(x, rpm) qui renvoie l'une des classes.")