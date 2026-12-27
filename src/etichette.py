"""Fase 3a: calcola l'etichetta corretta di ogni affermazione.

Ogni forma di affermazione ha la sua funzione, che risponde True o False.
"""

import numpy as np
import pandas as pd

from pulisci_dati import PAESI_UE

# Scarto massimo accettato tra il valore scritto nella frase e quello calcolato.
TOLLERANZA_PERCENTO = 1.0
TOLLERANZA_PUNTI = 0.1


def andamento(valori: pd.Series, direzione: str) -> bool:
    """Il valore cambia nella stessa direzione ogni anno?"""
    differenze = valori.diff().dropna()
    if direzione == "aumento":
        return bool((differenze > 0).all())
    return bool((differenze < 0).all())


def confronto(valori: pd.Series, direzione: str) -> bool:
    """L'Italia ha il valore più alto (o più basso) tra i paesi indicati?"""
    italia = valori["IT"]
    altri = valori.drop("IT")
    if direzione == "massimo":
        return bool(italia > altri.max())
    return bool(italia < altri.min())


def punti_percentuali(
    iniziale: float, finale: float, direzione: str, misura: str, valore: float
) -> bool:
    """La variazione, in punti o in percento, è quella scritta nella frase?"""
    variazione = finale - iniziale
    tolleranza = TOLLERANZA_PUNTI
    if misura == "percento":
        variazione = variazione / iniziale * 100
        tolleranza = TOLLERANZA_PERCENTO
    if direzione == "calo":
        variazione = -variazione
    return bool(abs(variazione - valore) <= tolleranza)


def livello_variazione(tassi: pd.Series, direzione: str, misura: str) -> bool:
    """Distingue il livello (prezzi, PIL) dal ritmo con cui cambia.

    tassi contiene le variazioni percentuali annue. Il primo anno è quello
    di partenza: per il livello contano solo gli anni successivi.
    """
    if misura == "livello":
        cambiamento = np.prod(1 + tassi.iloc[1:] / 100) - 1
    else:
        cambiamento = tassi.iloc[-1] - tassi.iloc[0]
    if direzione == "aumento":
        return bool(cambiamento > 0)
    return bool(cambiamento < 0)


def paesi_richiesti(testo: str) -> list[str]:
    """Trasforma 'IT FR' in una lista; 'UE' indica tutti i 27 paesi."""
    return PAESI_UE if testo == "UE" else testo.split()


def seleziona_evidenza(riga: pd.Series, dati: pd.DataFrame) -> pd.DataFrame:
    """Prende dalla tabella solo i dati che il modello potrà leggere."""
    paesi = riga["paesi_evidenza"].split()
    anni = dati["anno"].between(riga["inizio_evidenza"], riga["fine_evidenza"])
    scelti = dati[dati["paese"].isin(paesi) & anni]
    tabella = scelti.pivot(
        index="anno", columns="paese", values=riga["indicatore_evidenza"]
    )
    return tabella[paesi]


def dati_mancanti(riga: pd.Series, evidenza: pd.DataFrame) -> list[str]:
    """Elenca ciò che serve alla frase ma non si trova nelle evidenze."""
    if riga["indicatore"] != riga["indicatore_evidenza"]:
        return [riga["indicatore"]]
    paesi = [p for p in paesi_richiesti(riga["paesi"]) if p not in evidenza.columns]
    anni = range(riga["anno_inizio"], riga["anno_fine"] + 1)
    return paesi + [str(anno) for anno in anni if anno not in evidenza.index]


def verifica(riga: pd.Series, evidenza: pd.DataFrame) -> bool:
    """Sceglie la funzione adatta alla forma dell'affermazione."""
    inizio, fine = riga["anno_inizio"], riga["anno_fine"]
    direzione, misura = riga["direzione"], riga["misura"]

    if riga["forma"] == "confronto":
        paesi = [p for p in paesi_richiesti(riga["paesi"]) if p in evidenza.columns]
        return confronto(evidenza.loc[fine, paesi], direzione)

    italia = evidenza.loc[inizio:fine, "IT"]
    if riga["forma"] == "andamento":
        return andamento(italia, direzione)
    if riga["forma"] == "punti_percentuali":
        return punti_percentuali(
            italia.iloc[0], italia.iloc[-1], direzione, misura, riga["valore"]
        )
    if riga["forma"] == "livello_variazione":
        return livello_variazione(italia, direzione, misura)
    raise ValueError(f"Forma sconosciuta: {riga['forma']}")


def calcola_etichetta(riga: pd.Series, evidenza: pd.DataFrame) -> str:
    """Restituisce SUPPORTS, REFUTES oppure NOT ENOUGH INFO."""
    if dati_mancanti(riga, evidenza):
        return "NOT ENOUGH INFO"
    return "SUPPORTS" if verifica(riga, evidenza) else "REFUTES"
