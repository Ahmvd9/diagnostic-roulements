"""Tests du socle. Lancer depuis la racine :  python -m pytest -q

Ajoutez vos propres tests ici au fur et à mesure (spectre, enveloppe, indicateurs…).
"""

import numpy as np
import pytest
from scipy.io import savemat

from config.parametres import MULTIPLICATEURS_CWRU, FS, FS_NORMAL, SIMULATION
from analyse.frequences_defaut import multiplicateurs, frequences_defaut
from signaux.chargement import charger_fichier, decouper
from signaux.simulation import simuler
from donnees.catalogue import catalogue


def test_multiplicateurs_conformes_cwru():
    m = multiplicateurs()
    for k, v in MULTIPLICATEURS_CWRU.items():
        assert m[k] == pytest.approx(v, abs=1e-3)


def test_frequences_1797_rpm():
    f = frequences_defaut(1797)
    assert f["BPFO"] == pytest.approx(107.4, abs=0.1)
    assert f["BPFI"] == pytest.approx(162.2, abs=0.1)


def test_catalogue_complet():
    cat = catalogue()
    assert len(cat) == 40
    assert set(cat.classe.value_counts()) == {4, 12}


def test_decouper_formes():
    x = np.arange(10_000)
    w = decouper(x, 2048, 0.5)
    assert w.shape[1] == 2048
    assert w.shape[0] == (10_000 - 2048) // 1024 + 1
    assert np.array_equal(w[1, :5], x[1024:1029])


def test_simulation_longueur():
    t, x = simuler("bague_exterieure", rng=np.random.default_rng(0))
    assert len(x) == int(SIMULATION["duree"] * FS)


def test_chargement_fichier_factice(tmp_path):
    """Imite le format CWRU : un fichier défaut à 12 kHz et un fichier normal à 48 kHz."""
    rng = np.random.default_rng(0)
    savemat(tmp_path / "130.mat", {"X130_DE_time": rng.standard_normal((12_000, 1)),
                                   "X130_FE_time": rng.standard_normal((12_000, 1)),
                                   "X130RPM": np.array([[1796.0]])})
    savemat(tmp_path / "97.mat", {"X097_DE_time": rng.standard_normal((48_000, 1)),
                                  "X097_FE_time": rng.standard_normal((48_000, 1))})
    d = charger_fichier(130, dossier=str(tmp_path))
    assert d["classe"] == "bague_exterieure" and len(d["signal"]) == 12_000 and d["rpm"] == 1796.0
    n = charger_fichier(97, dossier=str(tmp_path))
    assert n["classe"] == "normal"
    assert len(n["signal"]) == 48_000 // (FS_NORMAL // FS)   # ramené à 12 kHz
    assert n["rpm"] == 1797                                    # RPM absent → valeur du catalogue
