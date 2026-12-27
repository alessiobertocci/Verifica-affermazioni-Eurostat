"""Fase 4: sottopone le affermazioni al modello e salva subito ogni risposta.

Uso: python src/interroga_modello.py prova
     python src/interroga_modello.py finale
"""

import csv
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from openai import OpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

CARTELLA = Path(__file__).parent.parent
CARTELLA_RISULTATI = CARTELLA / "risultati"

MODELLO = "google/gemma-4-31b-it"
FORNITORE = "primeintellect/fp8"
TEMPERATURA = 0
SEED = 42
MAX_TOKEN = 500

ISTRUZIONI = """Devi giudicare un'affermazione usando solo le evidenze fornite.
Non usare conoscenze esterne, anche se conosci la risposta.

Scegli una di queste etichette:
- SUPPORTS: le evidenze dimostrano che l'affermazione è vera.
- REFUTES: le evidenze dimostrano che l'affermazione è falsa.
- NOT ENOUGH INFO: le evidenze non bastano per decidere.

Rispondi in JSON con due campi, in questo ordine: "explanation" (prima
confronta l'affermazione con le evidenze, in breve e in italiano) e "answer"
(poi scegli l'etichetta)."""


class Risposta(BaseModel):
    """Formato obbligatorio della risposta del modello.

    La spiegazione viene prima, così l'etichetta è scelta dopo il ragionamento.
    """

    explanation: str
    answer: Literal["SUPPORTS", "REFUTES", "NOT ENOUGH INFO"]


def crea_messaggi(caso: dict[str, str]) -> list[dict[str, str]]:
    """Prepara una conversazione nuova. L'etichetta corretta non viene inserita."""
    domanda = f"Evidenze:\n{caso['evidenza']}\n\nAffermazione: {caso['affermazione']}"
    return [
        {"role": "system", "content": ISTRUZIONI},
        {"role": "user", "content": domanda},
    ]


def interroga(client: OpenAI, caso: dict[str, str]) -> dict[str, Any]:
    """Interroga il modello su un caso e restituisce la risposta o l'errore."""
    risultato: dict[str, Any] = {
        "id": caso["id"], "answer": None, "explanation": None,
        "risposta_grezza": None, "fornitore": None,
        "token_input": None, "token_output": None, "errore": None,
    }
    inizio = time.perf_counter()
    try:
        risposta: Any = client.chat.completions.create(  # type: ignore[call-overload]
            model=MODELLO,
            messages=crea_messaggi(caso),
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "risposta", "schema": Risposta.model_json_schema()},
            },
            extra_body={"provider": {"only": [FORNITORE], "allow_fallbacks": False}},
            temperature=TEMPERATURA,
            seed=SEED,
            max_tokens=MAX_TOKEN,
        )
        testo = risposta.choices[0].message.content or ""
        risultato["risposta_grezza"] = testo
        risultato["fornitore"] = getattr(risposta, "provider", None)
        risultato["token_input"] = risposta.usage.prompt_tokens
        risultato["token_output"] = risposta.usage.completion_tokens
        validata = Risposta.model_validate_json(testo)
        risultato["answer"] = validata.answer
        risultato["explanation"] = validata.explanation
    except ValidationError:
        risultato["errore"] = "risposta fuori formato"
    except (OpenAIError, TypeError, AttributeError) as errore:
        risultato["errore"] = f"{type(errore).__name__}: {errore}"
    risultato["secondi"] = round(time.perf_counter() - inizio, 2)
    return risultato


def salva_configurazione(gruppo: str) -> None:
    """Annota modello, parametri e prompt usati nella run."""
    configurazione = {
        "data": datetime.now().isoformat(timespec="seconds"),
        "gruppo": gruppo, "modello": MODELLO, "fornitore": FORNITORE,
        "temperatura": TEMPERATURA, "seed": SEED, "max_token": MAX_TOKEN,
        "istruzioni": ISTRUZIONI,
    }
    testo = json.dumps(configurazione, ensure_ascii=False, indent=2)
    (CARTELLA_RISULTATI / f"configurazione_{gruppo}.json").write_text(testo, "utf-8")


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in ("prova", "finale"):
        sys.exit(__doc__)
    gruppo = sys.argv[1]
    file_risultati = CARTELLA_RISULTATI / f"risultati_{gruppo}.jsonl"
    if gruppo == "finale" and file_risultati.exists():
        sys.exit("La valutazione finale esiste già: non viene sovrascritta.")

    CARTELLA_RISULTATI.mkdir(exist_ok=True)
    salva_configurazione(gruppo)
    with (CARTELLA / "dati" / "dataset.jsonl").open(encoding="utf-8") as file:
        casi = [json.loads(riga) for riga in file]
    casi = [caso for caso in casi if caso["gruppo"] == gruppo]

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
        timeout=60,
    )
    with (
        file_risultati.open("w", encoding="utf-8") as risultati,
        (CARTELLA_RISULTATI / f"tracing_{gruppo}.csv").open(
            "w", encoding="utf-8", newline=""
        ) as tracing,
    ):
        scrittore = csv.writer(tracing)
        scrittore.writerow(["data", "id", "esito", "secondi", "errore"])
        for caso in casi:
            risultato = interroga(client, caso)
            risultati.write(json.dumps(risultato, ensure_ascii=False) + "\n")
            risultati.flush()  # la risposta resta salvata anche se il programma si ferma
            esito = "errore" if risultato["errore"] else "ok"
            adesso = datetime.now().isoformat(timespec="seconds")
            scrittore.writerow(
                [adesso, caso["id"], esito, risultato["secondi"], risultato["errore"]]
            )
            tracing.flush()
            print(caso["id"], esito, risultato["answer"])


if __name__ == "__main__":
    main()
