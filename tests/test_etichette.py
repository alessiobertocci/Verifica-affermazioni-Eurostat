"""Test delle quattro funzioni che calcolano le etichette."""

import pandas as pd
import pytest

from etichette import andamento, confronto, livello_variazione, punti_percentuali


def test_andamento_calo_continuo() -> None:
    assert andamento(pd.Series([9.0, 8.0, 7.0]), "calo")


def test_andamento_si_interrompe() -> None:
    assert not andamento(pd.Series([9.0, 8.0, 8.5]), "calo")


def test_andamento_anno_stabile_non_e_un_calo() -> None:
    assert not andamento(pd.Series([9.0, 9.0, 8.0]), "calo")


def test_confronto_massimo_e_minimo() -> None:
    valori = pd.Series({"IT": 5.0, "FR": 7.0, "ES": 6.0})
    assert confronto(valori, "minimo")
    assert not confronto(valori, "massimo")


def test_confronto_a_pari_merito_non_e_un_primato() -> None:
    assert not confronto(pd.Series({"IT": 5.0, "FR": 5.0}), "massimo")


def test_punti_e_percento_sono_diversi() -> None:
    # Da 10 a 8: due punti percentuali in meno, ma il 20% in meno.
    assert punti_percentuali(10, 8, "calo", "punti", 2)
    assert punti_percentuali(10, 8, "calo", "percento", 20)
    assert not punti_percentuali(10, 8, "calo", "percento", 2)


@pytest.mark.parametrize(
    ("direzione", "misura", "atteso"),
    [("aumento", "livello", True), ("calo", "livello", False), ("calo", "ritmo", True)],
)
def test_inflazione_in_calo_con_prezzi_in_aumento(
    direzione: str, misura: str, atteso: bool
) -> None:
    assert livello_variazione(pd.Series([6.0, 1.0]), direzione, misura) == atteso


def test_livello_dopo_un_crollo_e_una_ripresa() -> None:
    # -10% e poi +10% non riportano al livello di partenza.
    assert livello_variazione(pd.Series([0.0, -10.0, 10.0]), "calo", "livello")
