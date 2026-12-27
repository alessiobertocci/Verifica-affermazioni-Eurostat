"""Test sul dataset finale: numeri, equilibrio, separazione e coerenza."""

import json
import re
from pathlib import Path

import pandas as pd

from etichette import dati_mancanti, paesi_richiesti, seleziona_evidenza, verifica
from pulisci_dati import leggi_tabella

CARTELLA_DATI = Path(__file__).parent.parent / "dati"
DATI = pd.read_csv(CARTELLA_DATI / "dati_puliti.csv")
AFFERMAZIONI = pd.read_csv(CARTELLA_DATI / "affermazioni.csv", sep=";")
DATASET = pd.read_json(CARTELLA_DATI / "dataset.jsonl", lines=True)


def test_lettura_del_file_eurostat() -> None:
    """Un valore preso dal file originale deve finire nella riga giusta."""
    debito = leggi_tabella("debito").set_index(["paese", "anno"])["debito"]
    originale = json.loads((CARTELLA_DATI / "grezzi" / "debito.json").read_text("utf-8"))
    paesi = originale["dimension"]["geo"]["category"]["index"]
    ultimo = paesi["IT"] * 8 + 7
    assert debito["IT", 2025] == originale["value"][str(ultimo)]


def test_numero_ed_equilibrio_dei_casi() -> None:
    finale = DATASET[DATASET["gruppo"] == "finale"]
    prova = DATASET[DATASET["gruppo"] == "prova"]
    assert len(finale) == 60 and len(prova) == 15
    assert (finale.groupby(["forma", "etichetta"]).size() == 5).all()
    assert (prova.groupby("etichetta").size() == 5).all()


def test_nessuna_affermazione_ripetuta() -> None:
    assert DATASET["id"].is_unique
    assert DATASET["affermazione"].is_unique


def test_etichetta_non_compare_nel_testo() -> None:
    testo = DATASET["affermazione"] + DATASET["evidenza"]
    assert not testo.str.contains("SUPPORTS|REFUTES|NOT ENOUGH").any()


def test_anni_e_valori_della_frase_coincidono_con_i_parametri() -> None:
    for _, riga in AFFERMAZIONI.iterrows():
        anni = {int(a) for a in re.findall(r"\b20\d\d\b", riga["affermazione"])}
        assert anni == {riga["anno_inizio"], riga["anno_fine"]}, riga["id"]
        if riga["forma"] == "punti_percentuali":
            valore = f"{riga['valore']:g}".replace(".", ",")
            unita = "punti percentuali" if riga["misura"] == "punti" else "%"
            assert re.search(rf"\D{valore} ?{unita}", riga["affermazione"]), riga["id"]


def test_non_decidibili_non_gia_smentiti_dai_dati_visibili() -> None:
    """Se basta un dato visibile per smentire la frase, non è NOT ENOUGH INFO."""
    controllati = []
    for _, riga in AFFERMAZIONI.iterrows():
        evidenza = seleziona_evidenza(riga, DATI)
        if not dati_mancanti(riga, evidenza) or "IT" not in evidenza.columns:
            continue
        if riga["indicatore"] != riga["indicatore_evidenza"]:
            continue
        if riga["forma"] == "confronto":
            paesi = [p for p in paesi_richiesti(riga["paesi"]) if p in evidenza.columns]
            if len(paesi) < 2:  # nessun altro paese visibile con cui confrontare
                continue
        elif riga["forma"] != "andamento":
            continue
        assert verifica(riga, evidenza), riga["id"]
        controllati.append(riga["id"])
    assert controllati == ["F11", "F12", "F26", "F27", "F28", "F30", "P06"]


def test_frasi_smentite_lontane_dalla_soglia() -> None:
    """Le frasi false su punti e percentuali devono essere false di molto."""
    scelte = AFFERMAZIONI[
        (AFFERMAZIONI["forma"] == "punti_percentuali")
        & (AFFERMAZIONI["etichetta_prevista"] == "REFUTES")
    ]
    for _, riga in scelte.iterrows():
        italia = seleziona_evidenza(riga, DATI)["IT"]
        iniziale, finale = italia[riga["anno_inizio"]], italia[riga["anno_fine"]]
        variazione = abs(finale - iniziale)
        if riga["misura"] == "percento":
            variazione = variazione / iniziale * 100
        assert abs(variazione - riga["valore"]) > 2, riga["id"]
