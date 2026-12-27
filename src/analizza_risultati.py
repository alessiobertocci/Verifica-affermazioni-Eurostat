"""Fase 5: confronta le risposte salvate con le etichette e calcola le misure.

Uso: python src/analizza_risultati.py prova
     python src/analizza_risultati.py finale
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CARTELLA = Path(__file__).parent.parent
CARTELLA_RISULTATI = CARTELLA / "risultati"
ETICHETTE = ["SUPPORTS", "REFUTES", "NOT ENOUGH INFO"]
SENZA_RISPOSTA = "ERRORE"
ARANCIONE = "#c2570c"
plt.rcParams["font.size"] = 12


def unisci_risposte(dataset: pd.DataFrame, risposte: pd.DataFrame) -> pd.DataFrame:
    """Unisce casi e risposte tramite id. Un errore tecnico conta come sbagliato."""
    uniti = dataset.merge(risposte, on="id", how="inner", validate="one_to_one")
    uniti["answer"] = uniti["answer"].fillna(SENZA_RISPOSTA)
    uniti["corretta"] = uniti["answer"] == uniti["etichetta"]
    return uniti


def intervallo_accuratezza(corrette: int, casi: int) -> tuple[float, float]:
    """Stima l'incertezza al 95% con l'intervallo di Wilson.

    A differenza della formula più comune, funziona anche con pochi casi
    e quando le risposte sono tutte giuste.
    """
    z = 1.96  # valore della normale per il 95%
    quota = corrette / casi
    centro = quota + z**2 / (2 * casi)
    margine = z * np.sqrt(quota * (1 - quota) / casi + z**2 / (4 * casi**2))
    divisore = 1 + z**2 / casi
    return float((centro - margine) / divisore), float((centro + margine) / divisore)


def calcola_metriche(uniti: pd.DataFrame) -> pd.DataFrame:
    """Accuratezza totale, per etichetta e per forma, in un'unica tabella."""
    parti = [uniti.assign(misura="totale", gruppo_misura="tutti i casi")]
    for colonna in ("etichetta", "forma"):
        parti.append(uniti.assign(misura=colonna, gruppo_misura=uniti[colonna]))
    metriche = (
        pd.concat(parti)
        .groupby(["misura", "gruppo_misura"], sort=False)["corretta"]
        .agg(casi="count", corrette="sum", accuratezza="mean")
        .reset_index()
    )
    intervalli = [
        intervallo_accuratezza(corrette, casi)
        for corrette, casi in zip(metriche["corrette"], metriche["casi"], strict=True)
    ]
    metriche["minimo_95"] = [basso for basso, _ in intervalli]
    metriche["massimo_95"] = [alto for _, alto in intervalli]
    return metriche.round(3)


def tabella_confusione(uniti: pd.DataFrame) -> pd.DataFrame:
    """Righe: etichetta corretta. Colonne: risposta del modello."""
    colonne = list(ETICHETTE)
    if (uniti["answer"] == SENZA_RISPOSTA).any():
        colonne.append(SENZA_RISPOSTA)
    tabella = pd.crosstab(uniti["etichetta"], uniti["answer"])
    return tabella.reindex(index=ETICHETTE, columns=colonne, fill_value=0)


def grafico_accuratezza(metriche: pd.DataFrame, percorso: Path) -> None:
    """Barre con la quota di risposte corrette per ogni etichetta."""
    dati = metriche[metriche["misura"] == "etichetta"].set_index("gruppo_misura")
    dati = dati.loc[ETICHETTE]
    nomi = [nome.replace("ENOUGH ", "ENOUGH\n") for nome in ETICHETTE]
    figura, assi = plt.subplots(figsize=(5, 3.5), layout="constrained")
    barre = assi.barh(nomi, dati["accuratezza"], color=ARANCIONE, height=0.5)
    testi = [f"{c} su {n}" for c, n in zip(dati["corrette"], dati["casi"], strict=True)]
    assi.bar_label(barre, labels=testi, padding=5)
    assi.set_xlim(0, 1.25)
    assi.set_xticks([0, 0.5, 1], ["0%", "50%", "100%"])
    assi.tick_params(length=0)
    assi.invert_yaxis()
    assi.spines[["top", "right", "bottom"]].set_visible(False)
    figura.savefig(percorso, dpi=220)
    plt.close(figura)


def grafico_confusione(tabella: pd.DataFrame, percorso: Path) -> None:
    """Mostra quale etichetta viene scambiata con quale."""
    figura, assi = plt.subplots(figsize=(5, 3.5), layout="constrained")
    assi.imshow(tabella, cmap="Oranges", aspect="auto", vmin=0, vmax=tabella.to_numpy().max())
    for riga in range(tabella.shape[0]):
        for colonna in range(tabella.shape[1]):
            numero = tabella.iloc[riga, colonna]
            chiaro = numero > tabella.to_numpy().max() / 2
            assi.text(colonna, riga, str(numero), ha="center", va="center",
                      color="white" if chiaro else "#191919", fontsize=15)
    nomi = [nome.replace("ENOUGH ", "ENOUGH\n") for nome in tabella.columns]
    assi.set_xticks(range(tabella.shape[1]), nomi)
    righe = [nome.replace("ENOUGH ", "ENOUGH\n") for nome in tabella.index]
    assi.set_yticks(range(tabella.shape[0]), righe)
    assi.set_xlabel("Risposta del modello")
    assi.set_ylabel("Etichetta corretta")
    assi.tick_params(length=0)
    assi.spines[:].set_visible(False)
    figura.savefig(percorso, dpi=220)
    plt.close(figura)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ("prova", "finale"):
        sys.exit(__doc__)
    gruppo = sys.argv[1]
    dataset = pd.read_json(CARTELLA / "dati" / "dataset.jsonl", lines=True)
    dataset = dataset[dataset["gruppo"] == gruppo]
    risposte = pd.read_json(CARTELLA_RISULTATI / f"risultati_{gruppo}.jsonl", lines=True)
    uniti = unisci_risposte(dataset, risposte)
    if len(uniti) != len(dataset):
        sys.exit(f"Mancano delle risposte: {len(uniti)} su {len(dataset)}.")

    metriche = calcola_metriche(uniti)
    confusione = tabella_confusione(uniti)
    errori = uniti.loc[
        ~uniti["corretta"],
        ["id", "forma", "affermazione", "etichetta", "answer", "explanation", "errore"],
    ]
    metriche.to_csv(CARTELLA_RISULTATI / f"metriche_{gruppo}.csv", index=False)
    confusione.to_csv(CARTELLA_RISULTATI / f"confusione_{gruppo}.csv")
    errori.to_csv(
        CARTELLA_RISULTATI / f"errori_{gruppo}.csv",
        sep=";", index=False, encoding="utf-8-sig",
    )
    grafico_accuratezza(metriche, CARTELLA_RISULTATI / f"accuratezza_{gruppo}.png")
    grafico_confusione(confusione, CARTELLA_RISULTATI / f"confusione_{gruppo}.png")

    copertura = (uniti["answer"] != SENZA_RISPOSTA).mean()
    print(metriche.to_string(index=False))
    print(f"\nRisposte valide: {copertura:.0%}\n")
    print(confusione)


if __name__ == "__main__":
    main()
