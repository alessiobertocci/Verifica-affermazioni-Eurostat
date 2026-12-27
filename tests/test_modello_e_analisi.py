"""Test su prompt, formato della risposta e calcolo delle misure."""

import json
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from analizza_risultati import (
    calcola_metriche,
    intervallo_accuratezza,
    tabella_confusione,
    unisci_risposte,
)
from interroga_modello import Risposta, crea_messaggi

FILE_DATASET = Path(__file__).parent.parent / "dati" / "dataset.jsonl"


def test_etichetta_corretta_mai_nel_prompt() -> None:
    """Il prompt non deve cambiare se cambia l'etichetta corretta."""
    for riga in FILE_DATASET.read_text(encoding="utf-8").splitlines():
        caso = json.loads(riga)
        modificato = caso | {"etichetta": "ALTRO", "dati_mancanti": "ALTRO", "forma": "ALTRO"}
        assert crea_messaggi(caso) == crea_messaggi(modificato)


def test_risposta_con_etichetta_inventata_rifiutata() -> None:
    with pytest.raises(ValidationError):
        Risposta.model_validate_json('{"explanation": "x", "answer": "FORSE"}')


@pytest.fixture
def uniti() -> pd.DataFrame:
    """Quattro casi: due corretti, uno sbagliato, un errore tecnico."""
    dataset = pd.DataFrame({
        "id": ["a", "b", "c", "d"],
        "forma": ["andamento", "andamento", "confronto", "confronto"],
        "etichetta": ["SUPPORTS", "REFUTES", "NOT ENOUGH INFO", "SUPPORTS"],
    })
    risposte = pd.DataFrame({
        "id": ["d", "c", "b", "a"],
        "answer": [None, "SUPPORTS", "REFUTES", "SUPPORTS"],
    })
    return unisci_risposte(dataset, risposte)


def test_errore_tecnico_conta_come_sbagliato(uniti: pd.DataFrame) -> None:
    totale = calcola_metriche(uniti).iloc[0]
    assert totale["casi"] == 4
    assert totale["accuratezza"] == 0.5


def test_metriche_per_etichetta(uniti: pd.DataFrame) -> None:
    metriche = calcola_metriche(uniti).set_index("gruppo_misura")["accuratezza"]
    assert metriche["SUPPORTS"] == 0.5
    assert metriche["REFUTES"] == 1.0
    assert metriche["NOT ENOUGH INFO"] == 0.0


def test_confusione_contiene_tutti_i_casi(uniti: pd.DataFrame) -> None:
    tabella = tabella_confusione(uniti)
    assert tabella.to_numpy().sum() == 4
    assert tabella.loc["NOT ENOUGH INFO", "SUPPORTS"] == 1


def test_intervallo_di_wilson() -> None:
    # Valori noti per 8 risposte corrette su 10: da 49,0% a 94,3%.
    basso, alto = intervallo_accuratezza(8, 10)
    assert basso == pytest.approx(0.490, abs=0.001)
    assert alto == pytest.approx(0.943, abs=0.001)


def test_intervallo_non_nullo_se_tutto_corretto() -> None:
    basso, alto = intervallo_accuratezza(20, 20)
    assert basso < 0.9
    assert alto == pytest.approx(1.0)
