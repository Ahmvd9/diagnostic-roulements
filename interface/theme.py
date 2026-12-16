"""Style de l'interface VIBRA·DIAG : couleurs, polices, CSS et petits blocs HTML.

Style « instrument de mesure / oscilloscope » : fond sombre, chiffres en police mono.
Le code couleur est FIXE dans toute l'interface :
    BPFO (bague ext.) = bleu, 2×BSF (bille) = violet, BPFI (bague int.) = orange,
    orange vif = alerte / défaut, vert = sain / validé.
"""

import numpy as np
import streamlit as st

COULEURS = {
    "fond": "#0B0E13",
    "panneau": "#11161D",
    "bordure": "#1F2732",
    "grille": "#222A35",
    "texte": "#E6EDF3",
    "texte2": "#9AA7B5",
    "BPFO": "#38BDF8",     # bague extérieure
    "BSF2": "#A78BFA",     # bille
    "BPFI": "#F59E0B",     # bague intérieure
    "FTF": "#2DD4BF",      # cage
    "alerte": "#F97316",   # défaut
    "sain": "#34D399",     # sain / validé
    "signal": "#E6EDF3",   # signal analysé
}

# Nom affiché de chaque fréquence caractéristique
NOMS_FREQ = {"BPFO": "BPFO", "BSF2": "2×BSF", "BPFI": "BPFI", "FTF": "FTF"}
DETAIL_FREQ = {"BPFO": "bague ext.", "BSF2": "bille", "BPFI": "bague int.", "FTF": "cage"}


def fr(valeur, decimales=1, signe=False):
    """Nombre écrit à la française : virgule décimale (0.842 -> « 0,842 »).
    signe=True force le signe (+0,2 / −0,2)."""
    format_ = f"{{:{'+' if signe else ''}.{decimales}f}}"
    return format_.format(valeur).replace(".", ",").replace("-", "−")


def html(code):
    """Affiche un bloc HTML. Les lignes sont recollées sans indentation,
    sinon le Markdown de Streamlit les prendrait pour du code."""
    st.markdown(" ".join(ligne.strip() for ligne in code.splitlines()), unsafe_allow_html=True)


def entier(n):
    """Entier avec espace pour les milliers (12000 -> « 12 000 »)."""
    return f"{n:,}".replace(",", " ")


# ------------------------------------------------------------------ CSS global
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap');

html { font-size: 17px; }
.stApp { background: #0B0E13; color: #E6EDF3; font-family: 'Inter', 'Segoe UI', sans-serif; }
.block-container { padding-top: 1.4rem; padding-bottom: 1rem; max-width: 100%; }
header[data-testid="stHeader"] { background: transparent; }
h1, h2, h3, h4 { font-family: 'Space Grotesk', 'Segoe UI', sans-serif !important; letter-spacing: .02em; }
section[data-testid="stSidebar"] { background: #11161D; border-right: 1px solid #1F2732;
    min-width: 400px !important; }
section[data-testid="stSidebar"] label p { font-size: 1rem; }
section[data-testid="stSidebar"] [data-baseweb="select"] div { font-size: .92rem; }
/* Polices de secours si Google Fonts n'est pas joignable */
.vd-nom, .vd-logo-nom, .vd-verdict-titre { font-family: 'Space Grotesk', 'Segoe UI', sans-serif !important; }
.vd-puce, .vd-section, .vd-table td.num, .vd-mesure, .vd-avis-nom, .vd-badge,
.vd-carte-valeur, .vd-carte-bas, .vd-pied b { font-family: 'JetBrains Mono', Consolas, monospace !important; }

/* Navigation = chaîne de traitement numérotée */
.stTabs [role="tablist"] { gap: .3rem; background: #11161D; border: 1px solid #1F2732;
    border-radius: 10px; padding: .35rem .5rem; flex-wrap: wrap; }
.stTabs [data-testid="stTab"] { height: auto; padding: .45rem .85rem; border-radius: 7px; color: #9AA7B5; }
.stTabs [data-testid="stTab"] p { font-family: 'Inter', 'Segoe UI', sans-serif; font-size: 1rem; font-weight: 600;
    letter-spacing: .02em; }
.stTabs [data-testid="stTab"][aria-selected="true"] { background: #1A2533; color: #E6EDF3;
    box-shadow: inset 0 -2px 0 #38BDF8; }

/* Graphiques et tableaux dans des panneaux */
div[data-testid="stPlotlyChart"] { border: 1px solid #1F2732; border-radius: 10px; overflow: hidden; }
.stCaption, [data-testid="stCaptionContainer"] { color: #9AA7B5 !important; font-size: .95rem !important; }

/* En-tête */
.vd-entete { display: flex; align-items: center; gap: 1.2rem; flex-wrap: wrap; margin-bottom: .8rem; }
.vd-nom { font-family: 'Space Grotesk'; font-weight: 700; font-size: 2.5rem; letter-spacing: .14em; line-height: 1; }
.vd-sous-titre { color: #9AA7B5; font-size: 1.05rem; }
.vd-puces { margin-left: auto; display: flex; gap: .5rem; flex-wrap: wrap; }
.vd-puce { font-family: 'JetBrains Mono'; font-size: .9rem; border: 1px solid #1F2732; background: #11161D;
    border-radius: 7px; padding: .35rem .7rem; color: #9AA7B5; }
.vd-puce b { color: #E6EDF3; font-weight: 500; }

/* Barre latérale */
.vd-logo { display: flex; align-items: center; gap: .8rem; margin: .2rem 0 1rem 0; }
.vd-logo-nom { font-family: 'Space Grotesk'; font-weight: 700; font-size: 1.5rem; letter-spacing: .1em; }
.vd-logo-sous { color: #9AA7B5; font-size: .85rem; }
.vd-section { font-family: 'JetBrains Mono'; color: #9AA7B5; font-size: .85rem; letter-spacing: .08em;
    text-transform: uppercase; margin: 1rem 0 .4rem 0; }
.vd-infos { font-size: .95rem; color: #9AA7B5; line-height: 1.7; }
.vd-infos b { color: #E6EDF3; font-weight: 500; }
.vd-table { width: 100%; border-collapse: collapse; font-size: .95rem; }
.vd-table td, .vd-table th { padding: .4rem .3rem; border-bottom: 1px solid #1F2732; text-align: left; }
.vd-table th { color: #9AA7B5; font-weight: 500; font-size: .8rem; }
.vd-table td.num { font-family: 'JetBrains Mono'; text-align: right; }
.vd-table small { color: #9AA7B5; }
.vd-pastille { display: inline-block; width: .8rem; height: .8rem; border-radius: 50%; vertical-align: middle; }
.vd-note { border: 1px solid #1F2732; border-radius: 8px; padding: .6rem .8rem; color: #9AA7B5;
    font-size: .85rem; margin-top: .8rem; }

/* Bandeau verdict : à gauche le verdict puis une ligne de mesures et d'avis, à droite le logo */
.vd-bandeau { display: flex; align-items: center; gap: 1.4rem; border-radius: 12px;
    padding: .9rem 1.5rem; background: linear-gradient(90deg, rgba(249,115,22,.10), #11161D 45%); }
.vd-bandeau-gauche { flex: 1; display: flex; flex-direction: column; gap: .8rem; }
.vd-ligne { display: flex; align-items: center; gap: 1.4rem; flex-wrap: wrap; }
.vd-bandeau.sain { background: linear-gradient(90deg, rgba(52,211,153,.10), #11161D 45%); }
.vd-bloc { display: flex; flex-direction: column; gap: .25rem; }
.vd-sep { width: 1px; align-self: stretch; background: #1F2732; }
.vd-etiquette { font-size: .85rem; color: #9AA7B5; }
.vd-verdict-titre { font-family: 'Space Grotesk'; font-weight: 700; font-size: 1.85rem; text-transform: uppercase; letter-spacing: .03em; }
.vd-mesure { font-family: 'JetBrains Mono'; font-size: 1.4rem; font-weight: 500; }
.vd-mesure small { font-size: .85rem; }
.vd-avis-nom { font-family: 'JetBrains Mono'; font-size: .85rem; letter-spacing: .06em; text-transform: uppercase; }
.vd-pilule { font-family: 'Inter', 'Segoe UI', sans-serif !important; font-weight: 700; font-size: .9rem; border-radius: 6px;
    padding: .3rem .65rem; border: 1px solid; display: inline-block; }
.vd-jauge { height: 6px; border-radius: 3px; background: #1F2732; width: 100%; overflow: hidden; }
.vd-jauge div { height: 100%; }
.vd-avis { display: flex; align-items: center; gap: 1rem; }
.vd-avis-pile { display: flex; flex-direction: column; gap: .6rem; }

/* Cartes d'indicateurs */
.vd-cartes { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: .8rem 0 .3rem 0; }
.vd-carte { background: #11161D; border: 1px solid #1F2732; border-radius: 12px; padding: .7rem 1.1rem; }
.vd-carte-haut { display: flex; justify-content: space-between; align-items: center; gap: .5rem; }
.vd-carte-titre { font-size: 1.05rem; }
.vd-carte-titre small { color: #9AA7B5; }
.vd-badge { font-family: 'JetBrains Mono'; font-size: .85rem; border-radius: 6px; padding: .15rem .5rem; border: 1px solid; }
.vd-carte-valeur { font-family: 'JetBrains Mono'; font-size: 1.9rem; font-weight: 500; margin: .15rem 0; }
.vd-carte-bas { display: flex; justify-content: space-between; align-items: flex-end; gap: .5rem;
    color: #9AA7B5; font-size: .95rem; font-family: 'JetBrains Mono'; }

/* Titres des onglets détaillés */
.vd-titre-onglet { display: flex; align-items: center; gap: .7rem; margin: .9rem 0 .25rem 0;
    font-family: 'Space Grotesk', 'Segoe UI', sans-serif; font-size: 1.6rem; font-weight: 600; }
.vd-num { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 1rem; color: #38BDF8;
    border: 1px solid #38BDF8; border-radius: 6px; padding: .05rem .45rem; }
.vd-explication { color: #9AA7B5; font-size: 1.05rem; margin-bottom: .9rem; max-width: 85rem; }

/* Pied de page */
.vd-pied { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 1rem; margin-top: .8rem;
    border: 1px solid #1F2732; background: #11161D; border-radius: 10px; padding: .6rem 1.2rem;
    font-size: .95rem; color: #9AA7B5; }
.vd-pied b { color: #E6EDF3; font-weight: 500; font-family: 'JetBrains Mono'; }
"""


def injecter_css():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ------------------------------------------------------------------ logo
def logo_svg(taille=64, defaut=True):
    """Roulement stylisé : bague extérieure, bague intérieure et 8 billes.
    Si defaut=True, une bille est orange : c'est le défaut."""
    billes = ""
    for i in range(8):
        angle = 2 * np.pi * i / 8
        cx, cy = 50 + 33 * np.cos(angle), 50 + 33 * np.sin(angle)
        couleur = COULEURS["alerte"] if (defaut and i == 0) else COULEURS["texte"]
        billes += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7.5" fill="{couleur}"/>'
    return (f'<svg width="{taille}" height="{taille}" viewBox="0 0 100 100">'
            f'<circle cx="50" cy="50" r="46" fill="none" stroke="{COULEURS["texte"]}" stroke-width="5"/>'
            f'<circle cx="50" cy="50" r="20" fill="none" stroke="{COULEURS["texte"]}" stroke-width="5"/>'
            f'{billes}</svg>')


# ------------------------------------------------------------------ petits blocs HTML
def mini_courbe(valeurs, reference=None, couleur=COULEURS["BPFO"], largeur=150, hauteur=40):
    """Petite courbe SVG : l'indicateur fenêtre par fenêtre.
    `reference` (médiane du roulement sain) est tracée en pointillés verts."""
    v = np.asarray(valeurs, dtype=float)
    bornes = list(v) + ([reference] if reference is not None else [])
    bas, haut = min(bornes), max(bornes)
    etendue = (haut - bas) or 1.0

    def y(val):
        return hauteur - 3 - (val - bas) / etendue * (hauteur - 6)

    x = np.linspace(0, largeur, len(v))
    points = " ".join(f"{a:.1f},{y(b):.1f}" for a, b in zip(x, v))
    trait_sain = ""
    if reference is not None:
        trait_sain = (f'<line x1="0" x2="{largeur}" y1="{y(reference):.1f}" y2="{y(reference):.1f}" '
                      f'stroke="{COULEURS["sain"]}" stroke-dasharray="4 3" stroke-width="1.2"/>')
    return (f'<svg width="{largeur}" height="{hauteur}">{trait_sain}'
            f'<polyline points="{points}" fill="none" stroke="{couleur}" stroke-width="1.4"/></svg>')


def titre_onglet(numero, titre, explication):
    """Titre numéroté d'un onglet + une phrase d'explication."""
    html(f"""<div class="vd-titre-onglet"><span class="vd-num">{numero}</span>{titre}</div>
             <div class="vd-explication">{explication}</div>""")


def carte_indicateur(titre, unite, valeur, decimales, valeurs_fenetres, valeur_sain=None, rapport=True,
                     couleur=COULEURS["BPFO"]):
    """Carte d'un indicateur : médiane sur les fenêtres, comparaison au sain, mini-courbe.

    rapport=True  : on affiche « × 9,4 » (valeur / sain), pour les grandeurs positives ;
    rapport=False : on affiche la différence « +4,87 » (pour le kurtosis, proche de 0 quand sain,
                    un pourcentage n'aurait pas de sens)."""
    if valeur_sain is not None:
        if rapport:
            texte = f"× {fr(valeur / valeur_sain, 1)}"
        else:
            texte = fr(valeur - valeur_sain, decimales, signe=True)
        couleur = COULEURS["alerte"] if valeur > valeur_sain else COULEURS["sain"]
        badge = f'<span class="vd-badge" style="color:{couleur};border-color:{couleur}">{texte}</span>'
        bas = f"Sain : {fr(valeur_sain, decimales)}"
    else:
        badge = f'<span class="vd-badge" style="color:{COULEURS["sain"]};border-color:{COULEURS["sain"]}">sain</span>'
        bas = "Référence"
    unite = f" <small>({unite})</small>" if unite else ""
    return f"""
    <div class="vd-carte">
      <div class="vd-carte-haut"><span class="vd-carte-titre">{titre}{unite}</span>{badge}</div>
      <div class="vd-carte-valeur">{fr(valeur, decimales)}</div>
      <div class="vd-carte-bas"><span>{bas}</span>{mini_courbe(valeurs_fenetres, valeur_sain, couleur)}</div>
    </div>"""


def bloc_avis(nom, libelle_court, couleur, n_votes, n_total):
    """Avis d'une méthode (règle experte ou k-NN) : classe choisie et nombre de fenêtres."""
    part = 100 * n_votes / n_total
    return f"""
    <div class="vd-avis">
      <div class="vd-bloc" style="width:19rem">
        <span class="vd-avis-nom">{nom} · <b style="color:#E6EDF3">{n_votes}/{n_total}</b>
          <span style="text-transform:none">fenêtres</span></span>
        <div class="vd-jauge"><div style="width:{part:.0f}%;background:{couleur}"></div></div>
      </div>
      <span class="vd-pilule" style="color:{couleur};border-color:{couleur}">{libelle_court}</span>
    </div>"""
