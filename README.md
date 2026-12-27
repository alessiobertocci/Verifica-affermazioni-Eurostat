# Vero, falso o non decidibile?

Un modello linguistico sa capire se un'affermazione è sostenuta dai dati che ha davanti?
E sa fermarsi quando quei dati non bastano?

Questo progetto lo misura su 75 affermazioni sull'economia italiana, costruite a partire
da dati Eurostat. È il project work di Programming for Data Science, LM in Data Science e
Gestione dell'Innovazione, Università degli Studi di Salerno, A.A. 2026/2027.

## Il progetto in breve

**La domanda di ricerca.** In che misura il modello riconosce se un'affermazione è
sostenuta, contraddetta o non decidibile in base alle sole evidenze fornite, e in quale
dei tre casi sbaglia di più?

**I dati.** Sei indicatori Eurostat dal 2018 al 2025: disoccupazione, disoccupazione
giovanile, occupazione, inflazione, debito pubblico e crescita del PIL.

**Le affermazioni.** Hanno quattro forme, e ognuna contiene un equivoco possibile:

| Forma | Esempio | Etichetta |
|---|---|---|
| Andamento | Il tasso di disoccupazione italiano è sceso ogni anno dal 2018 al 2025. | REFUTES |
| Confronto | Nel 2025 l'Italia aveva il tasso di occupazione più basso di tutta l'Unione europea. | NOT ENOUGH INFO |
| Punti e percentuali | Tra il 2021 e il 2025 il tasso di disoccupazione italiano si è ridotto del 35,8%. | SUPPORTS |
| Livello e variazione | Nel 2023 i prezzi in Italia sono diminuiti rispetto al 2022. | REFUTES |

**Le etichette.** Le calcola il programma, non il modello:

- **SUPPORTS**: i dati ci sono e confermano la frase.
- **REFUTES**: i dati ci sono e la smentiscono.
- **NOT ENOUGH INFO**: manca almeno un Paese, un anno o un indicatore necessario.

**La valutazione.** I 15 casi di prova sono serviti a mettere a punto il prompt, modificato
una sola volta. Poi prompt e dataset sono stati bloccati e i 60 casi finali eseguiti una
volta sola con Gemma 4 31B, tramite OpenRouter.

## Risultati

Il modello dà il giudizio corretto in **54 casi su 60 (90%)**.

| Etichetta | Risposte corrette |
|---|---|
| SUPPORTS | 18 su 20 |
| REFUTES | 17 su 20 |
| NOT ENOUGH INFO | 19 su 20 |

![Etichetta corretta e risposta del modello](risultati/confusione_finale.png)

Nessuno dei sei errori nasce da un conto sbagliato. Il più chiaro riguarda la
disoccupazione, che passa dall'8,1% al 6,1%: il modello calcola bene i 2 punti di
differenza, poi conferma la frase "si è ridotto del 2%", mentre il calo è del 24,7%.

## Come replicarlo

Provato con Python 3.15 su Windows.

```
git clone https://github.com/alessiobertocci/verifica-affermazioni-eurostat.git
cd verifica-affermazioni-eurostat
python -m pip install -r requirements.txt
```

### Senza chiave API

Parte dai dati Eurostat e dalle risposte del modello già salvati, e ricalcola dataset,
metriche e grafici.

```
python src/pulisci_dati.py
python src/crea_dataset.py
python src/analizza_risultati.py finale
```

### Interrogando di nuovo il modello

Serve una chiave OpenRouter nella variabile d'ambiente `OPENROUTER_API_KEY`. Il costo è
inferiore a un centesimo di dollaro.

```
python src/interroga_modello.py prova
python src/interroga_modello.py finale
```

Il comando `prova` sostituisce i risultati di prova salvati. Quelli finali non vengono
sovrascritti: per ripetere la valutazione bisogna prima spostarli.

`python src/scarica_dati.py` scarica di nuovo le tabelle. Eurostat può rivedere i valori,
quindi il dataset potrebbe cambiare.

### Controlli

```
python -m pytest
python -m ruff check src tests
python -m mypy src
```

## Struttura

| Percorso | Contenuto |
|---|---|
| `src/scarica_dati.py` | scarica le tabelle Eurostat |
| `src/pulisci_dati.py` | le unisce in una riga per Paese e anno |
| `src/etichette.py` | regole che stabiliscono l'etichetta corretta |
| `src/crea_dataset.py` | unisce affermazioni, evidenze ed etichette |
| `src/interroga_modello.py` | invia i casi al modello e salva le risposte |
| `src/analizza_risultati.py` | calcola metriche, errori e grafici |
| `tests/` | 24 test automatici |
| `dati/grezzi/` | sei tabelle Eurostat, non modificate |
| `dati/dati_puliti.csv` | 27 Paesi UE e media UE, 2018-2025 |
| `dati/affermazioni.csv` | le frasi e i dati di cui hanno bisogno |
| `dati/dataset.jsonl` | dataset finale |
| `dati/controllo_etichette.csv` | gli stessi casi, da aprire in Excel |
| `risultati/configurazione_*.json` | modello, fornitore, parametri e prompt |
| `risultati/risultati_*.jsonl` | risposte del modello, una per riga |
| `risultati/tracing_*.csv` | orario, durata ed eventuale errore di ogni chiamata |
| `risultati/metriche_*`, `confusione_*`, `errori_*` | analisi |
| `risultati/prova_v1/` | prima prova, con l'etichetta scritta prima della spiegazione |

## Limiti

- I risultati valgono per un modello, un prompt e una sola esecuzione.
- Le frasi sono costruite, non pronunciate da persone reali.
- In 9 delle 20 frasi NOT ENOUGH INFO finali manca l'indicatore: questa mancanza è
  dichiarata da chi ha scritto la frase, non rilevata dal programma.
- Tre frasi finali usano quasi gli stessi dati di due frasi di prova. Senza queste tre
  il risultato sarebbe 52 su 57 (91%).
- Il modello potrebbe conoscere già alcuni dati dall'addestramento.
- Eurostat segnala interruzioni di serie (per l'Italia nel 2018), definizioni diverse
  (Francia e Spagna dal 2021) e valori provvisori sul PIL di alcuni Paesi.

Fonte dei dati: [Eurostat](https://ec.europa.eu/eurostat), scaricati il 27 dicembre 2026.
