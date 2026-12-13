"""Analyse spectrale : FFT et spectrogramme.            ← À FAIRE (rôle A)

Objectif : montrer que le spectre « brut » d'un signal défectueux diffère du signal sain
(énergie qui monte dans une zone de haute fréquence = résonance excitée par les chocs),
mais que la fréquence de défaut (≈ 100 à 160 Hz) n'y apparaît PAS clairement.
C'est l'argument qui justifie ensuite l'analyse d'enveloppe.

Notions du cours utilisées : TFD / FFT, fenêtrage (Hann), résolution fréquentielle Δf = fs / N,
spectre d'amplitude unilatéral, spectrogramme (TFCT).
"""

import numpy as np

from config.parametres import FS, FENETRE_PONDERATION


def spectre(x, fs=FS, fenetre=FENETRE_PONDERATION):
    """Spectre d'amplitude unilatéral d'un signal réel.

    Entrée  : x (1D), fs (Hz), fenetre (nom scipy, ex. "hann")
    Sortie  : (f, A) avec f en Hz (de 0 à fs/2) et A l'amplitude, même longueur.

    Étapes conseillées :
      1. retirer la moyenne de x ;
      2. multiplier par la fenêtre (scipy.signal.get_window(fenetre, len(x))) ;
      3. A = |rfft(x)| · 2 / somme(fenêtre)   (normalisation pour lire une amplitude) ;
      4. f = rfftfreq(len(x), 1/fs).
    Vérification : sur un sinus pur d'amplitude 1 à 100 Hz, le pic doit valoir ≈ 1 à 100 Hz.
    """
    raise NotImplementedError("À FAIRE : spectre d'amplitude (voir la docstring)")


def spectrogramme(x, fs=FS, nperseg=1024, recouvrement=0.75):
    """Spectrogramme (TFCT) pour visualiser l'énergie en fonction du temps et de la fréquence.

    Sortie : (f, t, S) avec S en dB.
    Indice : scipy.signal.spectrogram(x, fs, nperseg=..., noverlap=int(nperseg*recouvrement)).
    Ce qu'on doit voir sur un défaut : des « traits verticaux » réguliers (un par choc)
    dans la zone de résonance.
    """
    raise NotImplementedError("À FAIRE : spectrogramme (voir la docstring)")
