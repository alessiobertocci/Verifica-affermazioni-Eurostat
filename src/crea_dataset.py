"""Fase 3b: unisce affermazioni, evidenze ed etichette nel dataset finale."""

import json
from pathlib import Path

import pandas as pd

from etichette import calcola_etichetta, dati_mancanti, seleziona_evidenza

CARTELLA_DATI = Path(__file__).parent.parent / "dati"

NOMI_PAESI = {
    "IT": "Italia",
    "DE": "Germania",
    "FR": "Francia",
    "ES": "Spagna",
    "EL": "Grecia",
    "PT": "Portogallo",
    "SE": "Svezia",
    "EU27_2020": "Media UE",
}
DESCRIZIONI = {
    "disoccupazione": "Tasso di disoccupazione, 15-74 anni (% della forza lavoro)",
    "disoccupazione_giovani": "Tasso di disoccupazione giovanile, 15-24 anni (% della forza lavoro)",
    "occupazione": "Tasso di occupazione, 20-64 anni (% della popolazione)",
    "inflazione": "Inflazione media annua (variazione % dei prezzi rispetto all'anno precedente)",
    "debito": "Debito pubblico (% del PIL)",
    "crescita": "Crescita del PIL reale (variazione % rispetto all'anno precedente)",
}


def scrivi_evidenza(indicatore: str, evidenza: pd.DataFrame) -> str:
    """Trasforma i dati nel testo che leggerà il modello."""
    righe = [f"Fonte: Eurostat. {DESCRIZIONI[indicatore]}."]
    for paese in evidenza.columns:
        valori = [f"{anno}: {valore}" for anno, valore in evidenza[paese].items()]
        righe.append(f"{NOMI_PAESI[paese]}: " + "; ".join(valori))
    return "\n".join(righe)


def crea_record(riga: pd.Series, dati: pd.DataFrame) -> dict[str, str]:
    """Crea un caso del dataset e controlla che l'etichetta sia quella prevista."""
    evidenza = seleziona_evidenza(riga, dati)
    etichetta = calcola_etichetta(riga, evidenza)
    if etichetta != riga["etichetta_prevista"]:
        raise ValueError(
            f"{riga['id']}: calcolata {etichetta}, prevista {riga['etichetta_prevista']}"
        )
    return {
        "id": riga["id"],
        "gruppo": riga["gruppo"],
        "forma": riga["forma"],
        "affermazione": riga["affermazione"],
        "evidenza": scrivi_evidenza(riga["indicatore_evidenza"], evidenza),
        "etichetta": etichetta,
        "dati_mancanti": " ".join(dati_mancanti(riga, evidenza)),
    }


def main() -> None:
    dati = pd.read_csv(CARTELLA_DATI / "dati_puliti.csv")
    affermazioni = pd.read_csv(CARTELLA_DATI / "affermazioni.csv", sep=";")
    record = [crea_record(riga, dati) for _, riga in affermazioni.iterrows()]

    with (CARTELLA_DATI / "dataset.jsonl").open("w", encoding="utf-8") as file:
        for caso in record:
            file.write(json.dumps(caso, ensure_ascii=False) + "\n")

    # Tabella da aprire in Excel per ricontrollare le etichette a mano.
    controllo = pd.DataFrame(record)
    controllo.to_csv(
        CARTELLA_DATI / "controllo_etichette.csv",
        sep=";", index=False, encoding="utf-8-sig",
    )
    print(pd.crosstab([controllo["gruppo"], controllo["forma"]], controllo["etichetta"]))


if __name__ == "__main__":
    main()
