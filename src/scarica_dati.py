"""Fase 1: scarica le sei tabelle Eurostat e le conserva senza modifiche."""

import json
from pathlib import Path
from urllib.request import urlopen

CARTELLA_GREZZI = Path(__file__).parent.parent / "dati" / "grezzi"
INDIRIZZO = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
PERIODO = "&format=JSON&lang=EN&sinceTimePeriod=2018&untilTimePeriod=2025"

TABELLE = {
    "disoccupazione": "une_rt_a?unit=PC_ACT&age=Y15-74&sex=T",
    "disoccupazione_giovani": "une_rt_a?unit=PC_ACT&age=Y15-24&sex=T",
    "occupazione": "lfsi_emp_a?unit=PC_POP&age=Y20-64&sex=T&indic_em=EMP_LFS",
    "inflazione": "prc_hicp_aind?unit=RCH_A_AVG&coicop=CP00",
    "debito": "gov_10dd_edpt1?unit=PC_GDP&sector=S13&na_item=GD",
    "crescita": "nama_10_gdp?unit=CLV_PCH_PRE&na_item=B1GQ",
}


def scarica_tabella(nome: str, richiesta: str) -> None:
    """Scarica una tabella e la salva come file JSON."""
    with urlopen(INDIRIZZO + richiesta + PERIODO, timeout=60) as risposta:
        contenuto = risposta.read()
    if "value" not in json.loads(contenuto):
        raise ValueError(f"Risposta Eurostat senza dati per {nome}")
    (CARTELLA_GREZZI / f"{nome}.json").write_bytes(contenuto)
    print("Scaricata:", nome)


def main() -> None:
    CARTELLA_GREZZI.mkdir(parents=True, exist_ok=True)
    for nome, richiesta in TABELLE.items():
        scarica_tabella(nome, richiesta)


if __name__ == "__main__":
    main()
