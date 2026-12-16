"""Graphiques Plotly de l'interface (fond sombre, code couleur fixe)."""

import textwrap

import numpy as np
import plotly.graph_objects as go

from config.parametres import N_HARMONIQUES, BANDE_ENVELOPPE, CLASSES, FREQ_ATTENDUE
from interface.theme import COULEURS as C, NOMS_FREQ, fr

# Une couleur par classe, reprise du code couleur des fréquences (sain = vert)
COULEUR_CLASSE = {c: C[FREQ_ATTENDUE[c]] if FREQ_ATTENDUE[c] else C["sain"] for c in CLASSES}
CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


TITRE = "Space Grotesk, Segoe UI, sans-serif"
TEXTE = "Inter, Segoe UI, sans-serif"
MONO = "JetBrains Mono, Consolas, monospace"


def afficher(fig):
    """Affiche une figure sur toute la largeur, sans le thème Streamlit (on garde le nôtre)."""
    import streamlit as st
    st.plotly_chart(fig, width="stretch", theme=None, config=CONFIG)


def mise_en_page(fig, titre, hauteur=320, titre_x="", titre_y=""):
    """Style commun à tous les graphiques. La légende est dans le coin haut droit du graphe."""
    fig.update_layout(
        title=dict(text=titre, x=0.01, y=0.97, font=dict(family=TITRE, size=19, color=C["texte"])),
        height=hauteur, margin=dict(l=70, r=20, t=50, b=55),
        paper_bgcolor=C["panneau"], plot_bgcolor=C["panneau"],
        font=dict(family=TEXTE, size=15, color=C["texte2"]),
        separators=", ",   # virgule décimale, espace pour les milliers
        legend=dict(x=1, xanchor="right", y=1, yanchor="top", bgcolor="rgba(11,14,19,0.75)",
                    bordercolor=C["bordure"], borderwidth=1, font=dict(size=13, color=C["texte"])),
        hoverlabel=dict(font=dict(family=MONO, size=14)),
    )
    axes = dict(gridcolor=C["grille"], zerolinecolor=C["grille"], linecolor=C["bordure"],
                tickfont=dict(family=MONO, size=13))
    fig.update_xaxes(title=titre_x, **axes)
    fig.update_yaxes(title=titre_y, **axes)
    return fig


def marquer_frequences(fig, f_def, fmax):
    """Lignes pointillées aux fréquences de défaut (BPFO, 2×BSF, BPFI) et à leurs harmoniques."""
    for cle in ("BPFO", "BSF2", "BPFI"):
        for k in range(1, N_HARMONIQUES + 1):
            if k * f_def[cle] <= fmax:
                fig.add_vline(x=k * f_def[cle], line=dict(color=C[cle], width=1.4, dash="dash" if k == 1 else "dot"))
        # trace vide, seulement pour la légende
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=NOMS_FREQ[cle],
                                 line=dict(color=C[cle], dash="dash")))


# ------------------------------------------------------------------ signal et spectres
def fig_temporel(t, x, x_sain=None, titre="Signal temporel (accélération)", hauteur=320):
    fig = go.Figure()
    if x_sain is not None:
        fig.add_trace(go.Scatter(x=t, y=x_sain[:len(t)], name="Roulement sain", line=dict(color=C["sain"], width=1), opacity=0.7))
    fig.add_trace(go.Scatter(x=t, y=x[:len(t)], name="Signal analysé", line=dict(color=C["BPFO"], width=1)))
    return mise_en_page(fig, titre, hauteur, "Temps (s)", "Amplitude (g)")


def fig_fft(f, A, A_sain=None, titre="Spectre FFT", hauteur=320, bande=True):
    """Spectre en échelle LOG, avec la bande du filtre passe-bande encadrée."""
    fig = go.Figure()
    if A_sain is not None:
        fig.add_trace(go.Scatter(x=f, y=A_sain, name="Roulement sain", line=dict(color=C["sain"], width=1), opacity=0.7))
    fig.add_trace(go.Scatter(x=f, y=A, name="Signal analysé", line=dict(color=C["BPFO"], width=1)))
    if bande:
        fig.add_vrect(x0=BANDE_ENVELOPPE[0], x1=BANDE_ENVELOPPE[1], fillcolor=C["BPFO"], opacity=0.10,
                      line=dict(color=C["BPFO"], width=1.5))
        # étiquette posée au-dessus du cadre (dans la marge haute) : elle ne cache aucune courbe
        fig.add_annotation(x=sum(BANDE_ENVELOPPE) / 2, xref="x", y=1, yref="paper", yanchor="bottom",
                           text=f"Bande de filtrage {BANDE_ENVELOPPE[0]}–{BANDE_ENVELOPPE[1]} Hz",
                           showarrow=False, font=dict(color=C["BPFO"], size=14))
    fig.update_yaxes(type="log", exponentformat="power", dtick=1)   # une graduation par décade
    return mise_en_page(fig, titre, hauteur, "Fréquence (Hz)", "Amplitude (g)")


def fig_zoom_basses(f, A, f_def, fmax, titre, hauteur=320):
    """Spectre direct 0-fmax (linéaire) : les fréquences de défaut y sont noyées."""
    m = f <= fmax
    fig = go.Figure(go.Scatter(x=f[m], y=A[m], name="Signal analysé", line=dict(color=C["signal"], width=1)))
    marquer_frequences(fig, f_def, fmax)
    return mise_en_page(fig, titre, hauteur, "Fréquence (Hz)", "Amplitude (g)")


def fig_enveloppe(f, A, f_def, fmax, pic=None, A_sain=None, titre="Spectre d'enveloppe", hauteur=320):
    """Spectre d'enveloppe en échelle LINÉAIRE, fréquences de défaut marquées, pic annoté."""
    fig = go.Figure()
    if A_sain is not None:
        fig.add_trace(go.Scatter(x=f, y=A_sain, name="Roulement sain", line=dict(color=C["sain"], width=1), opacity=0.7))
    fig.add_trace(go.Scatter(x=f, y=A, name="Signal analysé", line=dict(color=C["signal"], width=1.2)))
    marquer_frequences(fig, f_def, fmax)
    if pic is not None:
        f_pic, a_pic = pic
        fig.add_annotation(x=f_pic, y=a_pic, text=f"{fr(f_pic)} Hz · {fr(a_pic, 3)} g", showarrow=True,
                           arrowcolor=C["texte"], ax=55, ay=-25, bgcolor=C["fond"], bordercolor=C["bordure"],
                           font=dict(family=MONO, size=14, color=C["texte"]))
    fig.update_xaxes(range=[0, fmax])
    return mise_en_page(fig, titre, hauteur, "Fréquence (Hz)", "Amplitude (g)")


def fig_spectrogramme(t, f, S_dB, titre, hauteur=320):
    fig = go.Figure(go.Heatmap(x=t, y=f, z=S_dB, colorscale="Inferno", colorbar=dict(title="dB")))
    fig.add_hrect(y0=BANDE_ENVELOPPE[0], y1=BANDE_ENVELOPPE[1], line=dict(color=C["BPFO"], width=1.5))
    return mise_en_page(fig, titre, hauteur, "Temps (s)", "Fréquence (Hz)")


def fig_filtrage(t, x_filtre, env, titre, hauteur=320):
    """Signal filtré dans la bande et son enveloppe |Hilbert|."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t, y=x_filtre, name="Signal filtré (bande)", line=dict(color=C["texte2"], width=1)))
    fig.add_trace(go.Scatter(x=t, y=env, name="Enveloppe |Hilbert|", line=dict(color=C["alerte"], width=2)))
    return mise_en_page(fig, titre, hauteur, "Temps (s)", "Amplitude (g)")


# ------------------------------------------------------------------ filtre
def fig_module(f, H, titre, hauteur=320):
    """Module en dB : |H| (un passage) et |H|² (sosfiltfilt applique le filtre deux fois)."""
    module = 20 * np.log10(np.maximum(np.abs(H), 1e-12))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=f, y=module, name="|H| (1 passage)", line=dict(color=C["BPFO"], width=2)))
    fig.add_trace(go.Scatter(x=f, y=2 * module, name="|H|² (sosfiltfilt)",
                             line=dict(color=C["alerte"], width=2, dash="dash")))
    fig.add_hline(y=-3, line=dict(color=C["texte2"], dash="dot"), annotation_text="−3 dB",
                  annotation_font=dict(color=C["texte2"]))
    fig.add_vrect(x0=BANDE_ENVELOPPE[0], x1=BANDE_ENVELOPPE[1], fillcolor=C["BPFO"], opacity=0.08, line_width=0)
    fig.update_yaxes(range=[-80, 5])
    mise_en_page(fig, titre, hauteur, "Fréquence (Hz)", "Module (dB)")
    # légende en bas, au centre de la bande : sous la bande passante, entre les deux flancs, il n'y a aucune courbe
    centre = (sum(BANDE_ENVELOPPE) / 2) / (f[-1] - f[0])     # position du centre de la bande (0 à 1)
    fig.update_layout(legend=dict(x=centre, xanchor="center", y=0.02, yanchor="bottom"))
    return fig


def fig_phase(f, H, titre, hauteur=320):
    """Phase d'un passage (déroulée). Avec l'aller-retour, la phase totale est nulle."""
    phase = np.degrees(np.unwrap(np.angle(H)))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=f, y=phase, name="Phase d'un passage", line=dict(color=C["BPFO"], width=2)))
    fig.add_trace(go.Scatter(x=f, y=np.zeros_like(f), name="Phase aller-retour (sosfiltfilt) = 0",
                             line=dict(color=C["alerte"], width=2, dash="dash")))
    fig.add_vrect(x0=BANDE_ENVELOPPE[0], x1=BANDE_ENVELOPPE[1], fillcolor=C["BPFO"], opacity=0.08, line_width=0)
    return mise_en_page(fig, titre, hauteur, "Fréquence (Hz)", "Phase (°)")


def fig_poles_zeros(zeros, poles, titre, hauteur=520):
    """Plan complexe : cercle unité, zéros (o) et pôles (x). Stable si tous les |p| < 1."""
    theta = np.linspace(0, 2 * np.pi, 400)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.cos(theta), y=np.sin(theta), name="Cercle unité",
                             line=dict(color=C["texte2"], width=1.2, dash="dot")))
    fig.add_trace(go.Scatter(x=zeros.real, y=zeros.imag, mode="markers", name=f"Zéros ({len(zeros)})",
                             marker=dict(symbol="circle-open", size=14, color=C["sain"], line=dict(width=2.5))))
    fig.add_trace(go.Scatter(x=poles.real, y=poles.imag, mode="markers", name=f"Pôles ({len(poles)})",
                             marker=dict(symbol="x-thin", size=14, color=C["alerte"], line=dict(width=3, color=C["alerte"]))))
    fig.update_xaxes(range=[-1.3, 1.3], scaleanchor="y", scaleratio=1)
    fig.update_yaxes(range=[-1.3, 1.3])
    return mise_en_page(fig, titre, hauteur, "Partie réelle", "Partie imaginaire")


def fig_avant_apres(t, x, x_filtre, titre, hauteur=320):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t, y=x, name="Avant filtrage", line=dict(color=C["texte2"], width=1)))
    fig.add_trace(go.Scatter(x=t, y=x_filtre, name="Après filtrage (bande)", line=dict(color=C["BPFO"], width=1.4)))
    return mise_en_page(fig, titre, hauteur, "Temps (s)", "Amplitude (g)")


# ------------------------------------------------------------------ indicateurs et classification
def fig_indicateur(valeurs, valeurs_sain, nom, hauteur=320):
    """Un indicateur fenêtre par fenêtre, pour le signal et pour le sain."""
    fig = go.Figure()
    if valeurs_sain is not None:
        fig.add_trace(go.Scatter(y=valeurs_sain, name="Roulement sain", mode="lines+markers",
                                 line=dict(color=C["sain"], width=1.2), marker=dict(size=4)))
    fig.add_trace(go.Scatter(y=valeurs, name="Signal analysé", mode="lines+markers",
                             line=dict(color=C["BPFO"], width=1.4), marker=dict(size=4)))
    return mise_en_page(fig, f"{nom} fenêtre par fenêtre", hauteur, "Numéro de fenêtre", nom)


def sur_deux_lignes(nom, largeur=18):
    """Coupe un nom de classe trop long en plusieurs lignes (balise <br> de Plotly)."""
    return "<br>".join(textwrap.wrap(nom, largeur))


def axe_classes(fig):
    """Axe des classes : police normale (plus étroite que la police mono), pas d'inclinaison."""
    fig.update_xaxes(tickangle=0, tickfont=dict(family=TEXTE, size=14), automargin=True)


def fig_votes(votes_regle, votes_knn, total, noms, hauteur=320):
    """Nombre de fenêtres qui votent pour chaque classe, pour les deux méthodes."""
    fig = go.Figure()
    for methode, votes, motif in (("Règle experte", votes_regle, ""), ("k-NN", votes_knn, "/")):
        fig.add_trace(go.Bar(x=[sur_deux_lignes(noms[c], 30) for c in CLASSES], y=[votes.get(c, 0) for c in CLASSES], name=methode,
                             marker=dict(color=[COULEUR_CLASSE[c] for c in CLASSES], pattern_shape=motif,
                                         line=dict(color=C["texte"], width=1)),
                             text=[votes.get(c, 0) for c in CLASSES], textposition="outside"))
    mise_en_page(fig, "", hauteur)
    fig.update_layout(barmode="group", showlegend=False)   # le titre explique pleines / hachurées
    fig.update_yaxes(range=[0, total * 1.15])
    axe_classes(fig)
    return mise_en_page(fig, f"Votes des {total} fenêtres (barres pleines : règle, hachurées : k-NN)",
                        hauteur, "", "Nombre de fenêtres")


def fig_confusion(matrice, noms, titre, hauteur=460):
    """Diagonale (bonnes réponses) en bleu, erreurs non nulles en orange, zéros en fond neutre."""
    etiquettes = [sur_deux_lignes(noms[c]) for c in CLASSES]
    matrice = np.asarray(matrice)
    # code couleur de chaque case : 0 = zéro, 1 = bonne réponse, 2 = erreur
    diagonale = np.eye(len(matrice), dtype=bool)
    code = np.where(matrice == 0, 0, np.where(diagonale, 1, 2))
    couleurs = [[0, C["panneau"]], [1 / 3, C["panneau"]], [1 / 3, C["BPFO"]], [2 / 3, C["BPFO"]],
                [2 / 3, C["BPFI"]], [1, C["BPFI"]]]
    fig = go.Figure(go.Heatmap(z=code, x=etiquettes, y=etiquettes, colorscale=couleurs, zmin=-0.5, zmax=2.5,
                               xgap=2, ygap=2, customdata=matrice, hovertemplate="%{customdata}<extra></extra>",
                               showscale=False, text=matrice, texttemplate="%{text}",
                               textfont=dict(family=MONO, size=18)))   # couleur du texte auto (contraste)
    mise_en_page(fig, titre, hauteur, "Classe prédite", "Classe réelle")
    fig.update_yaxes(autorange="reversed", tickfont=dict(family=TEXTE, size=14), automargin=True)
    axe_classes(fig)
    return fig


def fig_boites(table, colonne, nom, noms, hauteur=420):
    fig = go.Figure()
    for c in CLASSES:
        fig.add_trace(go.Box(y=table.loc[table["classe"] == c, colonne], name=sur_deux_lignes(noms[c], 30),
                             marker_color=COULEUR_CLASSE[c], boxpoints=False))
    mise_en_page(fig, f"{nom} par classe (toutes les fenêtres)", hauteur, "", nom)
    fig.update_layout(showlegend=False)
    axe_classes(fig)
    return fig


# ------------------------------------------------------------------ ajouts pour les onglets détaillés
def fig_filtre_et_enveloppe(t, x_filtre, env, titre, hauteur=460):
    """En haut : signal filtré dans la bande. En bas : son enveloppe (moyenne retirée,
    comme dans analyse/enveloppe.py). Les deux partagent l'axe du temps."""
    from plotly.subplots import make_subplots
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08)
    fig.add_trace(go.Scatter(x=t, y=x_filtre, name="Signal filtré (bande)",
                             line=dict(color=C["BPFO"], width=1)), row=1, col=1)
    fig.add_trace(go.Scatter(x=t, y=env, name="Enveloppe |Hilbert| − moyenne",
                             line=dict(color=C["alerte"], width=2)), row=2, col=1)
    mise_en_page(fig, titre, hauteur)
    fig.update_xaxes(title="Temps (s)", row=2, col=1)
    fig.update_yaxes(title="Filtré (g)", row=1, col=1)
    fig.update_yaxes(title="Enveloppe (g)", row=2, col=1)
    return fig


def fig_spectres_avant_apres(f, A_avant, A_apres, titre, hauteur=320):
    """Spectre (log) avant et après le passe-bande : seule la bande est conservée."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=f, y=A_avant, name="Avant filtrage", line=dict(color=C["texte2"], width=1)))
    fig.add_trace(go.Scatter(x=f, y=A_apres, name="Après filtrage", line=dict(color=C["BPFO"], width=1)))
    fig.add_vrect(x0=BANDE_ENVELOPPE[0], x1=BANDE_ENVELOPPE[1], fillcolor=C["BPFO"], opacity=0.08, line_width=0)
    fig.update_yaxes(type="log", exponentformat="power", dtick=1)   # une graduation par décade
    return mise_en_page(fig, titre, hauteur, "Fréquence (Hz)", "Amplitude (g)")
