"""Analyse spectrale : FFT et spectrogramme.   

Objectif : montrer que le spectre « brut » d'un signal défectueux diffère du signal sain
(énergie qui monte dans une zone de haute fréquence = résonance excitée par les chocs),
mais que la fréquence de défaut (≈ 100 à 160 Hz) n'y apparaît PAS clairement.
C'est l'argument qui justifie ensuite l'analyse d'enveloppe.
"""

import numpy as np
from scipy.signal import get_window, spectrogram

from config.parametres import FS, FENETRE_PONDERATION


def spectre(x, fs=FS, fenetre=FENETRE_PONDERATION):
    """Spectre d'amplitude unilatéral d'un signal réel. Renvoie (f, A)."""
    x = np.asarray(x, dtype=float)
    x = x - x.mean()                         # 1. retirer la composante continue
    w = get_window(fenetre, len(x))          # 2. fenêtre de pondération
    A = 2 * np.abs(np.fft.rfft(x * w)) / w.sum()   # 3-4. FFT + normalisation en amplitude
    f = np.fft.rfftfreq(len(x), d=1 / fs)
    return f, A


def spectrogramme(x, fs=FS, nperseg=256, recouvrement=0.75):
    """Spectrogramme (TFCT). Renvoie (f, t, S_dB)."""
    f, t, S = spectrogram(np.asarray(x, dtype=float), fs=fs, window="hann",
                          nperseg=nperseg, noverlap=int(nperseg * recouvrement))
    return f, t, 10 * np.log10(S + 1e-20)


def spectre_moyen(fenetres, fs=FS):
    """Moyenne des spectres de plusieurs fenêtres : spectre plus lisse, plus lisible."""
    spectres = [spectre(w, fs)[1] for w in fenetres]
    f = spectre(fenetres[0], fs)[0]
    return f, np.mean(spectres, axis=0)


if __name__ == "__main__":
    import matplotlib.pyplot as plt
    from config.parametres import CLASSES, SEED, FENETRE_ANALYSE, BANDE_ENVELOPPE
    from analyse.frequences_defaut import frequences_defaut
    from signaux.chargement import charger_fichier, fichiers_disponibles, decouper
    from signaux.simulation import simuler
    from donnees.catalogue import catalogue

    dispo = fichiers_disponibles()
    cat = catalogue()
    rng = np.random.default_rng(SEED)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 9))
    couleurs = dict(zip(CLASSES, ["k", "tab:red", "tab:green", "tab:blue"]))
    for c in CLASSES:
        # Vraies données si disponibles (charge 0, plus petit défaut), sinon simulation
        candidats = [n for n in cat[(cat.classe == c) & (cat.charge == 0)].numero if n in dispo]
        if candidats:
            d = charger_fichier(candidats[0])
            x, rpm, src = d["signal"], d["rpm"], f"fichier {candidats[0]}"
        else:
            rpm = 1797
            _, x = simuler(c, rpm=rpm, rng=rng)
            src = "simulé"
        f, A = spectre_moyen(decouper(x, FENETRE_ANALYSE, 0.5))
        ax1.semilogy(f, A, color=couleurs[c], lw=0.7, label=f"{c} ({src})")

        if c == "bague_exterieure":
            # Zoom basse fréquence : la fréquence de défaut est-elle visible ?
            fd = frequences_defaut(rpm)
            m = f <= 500
            ax2.plot(f[m], A[m], color=couleurs[c], lw=0.8, label=f"bague extérieure ({src})")
            for k in (1, 2, 3):
                ax2.axvline(k * fd["BPFO"], color="r", ls="--", lw=0.8,
                            label="BPFO et harmoniques" if k == 1 else None)

    ax1.axvspan(*BANDE_ENVELOPPE, color="orange", alpha=0.15, label="bande de l'enveloppe")
    ax1.set_xlabel("fréquence (Hz)"); ax1.set_ylabel("amplitude (g)")
    ax1.set_title("Spectre moyen par classe : les défauts ajoutent de l'énergie en haute fréquence")
    ax1.legend(fontsize=8)
    ax2.set_xlabel("fréquence (Hz)"); ax2.set_ylabel("amplitude (g)")
    ax2.set_title("Zoom 0-500 Hz : pas de pic net à BPFO dans le spectre direct")
    ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.show()