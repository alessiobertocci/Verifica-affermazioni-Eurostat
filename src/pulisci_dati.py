"""Fase 2: pulisce ogni tabella Eurostat e le unisce per paese e anno."""

import json
from pathlib import Path

import pandas as pd

CARTELLA_DATI = Path(__file__).parent.parent / "dati"
INDICATORI = [
    "disoccupazione",
    "disoccupazione_giovani",
    "occupazione",
    "inflazione",
    "debito",
    "crescita",
]
# I 27 Paesi dell'Unione europea, con i codici usati da Eurostat, e la media UE.
PAESI_UE = [
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL",
    "ES", "FI", "FR", "HR", "HU", "IE", "IT", "LT", "LU",
    "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
]
MEDIA_UE = "EU27_2020"


def leggi_tabella(nome: str) -> pd.DataFrame:
    """Trasforma un file Eurostat in una tabella con paese, anno e valore.

    Nel file i valori sono numerati di seguito: prima tutti gli anni del
    primo paese, poi tutti gli anni del secondo, e cosi via.
    """
    testo = (CARTELLA_DATI / "grezzi" / f"{nome}.json").read_text(encoding="utf-8")
    dati = json.loads(testo)
    paesi = dati["dimension"]["geo"]["category"]["index"]
    anni = dati["dimension"]["time"]["category"]["index"]

    righe = []
    for paese, posizione_paese in paesi.items():
        for anno, posizione_anno in anni.items():
            numero = str(posizione_paese * len(anni) + posizione_anno)
            righe.append(
                {"paese": paese, "anno": int(anno), nome: dati["value"].get(numero)}
            )
    return pd.DataFrame(righe)


def pulisci_tabella(tabella: pd.DataFrame, nome: str) -> pd.DataFrame:
    """Tiene Paesi UE e media UE; controlla duplicati e valori mancanti."""
    pulita = tabella[tabella["paese"].isin(PAESI_UE + [MEDIA_UE])].copy()
    pulita[nome] = pd.to_numeric(pulita[nome])
    if pulita.duplicated(["paese", "anno"]).any():
        raise ValueError(f"Righe duplicate in {nome}")
    print(f"{nome}: {len(pulita)} righe, {pulita[nome].isna().sum()} valori mancanti")
    return pulita


def unisci_tabelle() -> pd.DataFrame:
    """Unisce i sei indicatori usando paese e anno come chiavi."""
    unita = pulisci_tabella(leggi_tabella(INDICATORI[0]), INDICATORI[0])
    for nome in INDICATORI[1:]:
        nuova = pulisci_tabella(leggi_tabella(nome), nome)
        unita = unita.merge(
            nuova, on=["paese", "anno"], how="outer", validate="one_to_one"
        )
    return unita.sort_values(["paese", "anno"]).reset_index(drop=True)


def main() -> None:
    unita = unisci_tabelle()
    unita.to_csv(CARTELLA_DATI / "dati_puliti.csv", index=False)
    print("Tabella finale:", unita.shape)


if __name__ == "__main__":
    main()
