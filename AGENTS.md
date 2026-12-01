# Regole per chi lavora su questo repository

Valgono per persone e agenti AI (Claude). Sono riprese da Go-oN Frame, in attesa di conferma dell'utente.

## Regole
- Mai cancellare file o dati dell'utente senza una richiesta esplicita.
- Solo libreria standard di Python, piu' i moduli di Blender (`bpy`, `mathutils`, `gpu`, `blf`, `bpy_extras`, `gpu_extras`). Niente pacchetti esterni.
- `vrmodeler/core/` non importa mai moduli di Blender: deve girare con un Python qualunque. Lo controlla `tools/check.py`.
- Nessun commento nel codice. Il perche' delle scelte sta in `docs/DECISIONI.md`.
- File sotto circa 200 righe (`tools/check.py` blocca sopra 200).
- Nessun nuovo warning: i test girano con `-W error`.
- Test con timeout (`tools/run_tests.py` li mette su ogni gruppo).
- Ogni logica nuova ha i suoi test. La logica va in `core/` quando possibile, cosi' si prova senza Blender e senza visore.
- Ogni modifica che cambia lo stato del progetto aggiorna `docs/STATO.md`.
- Mai dire che qualcosa funziona nel visore se l'utente non l'ha provato. Etichette: [test] test automatici, [headless] Blender in background, [simulatore], [visore] provato dall'utente.

## Come si lavora
- L'utente prova nel visore (Steam Frame) e riferisce; manda le registrazioni `.jsonl.gz` quando qualcosa non va.
- Chi sviluppa riproduce con `tools/replay.py` e scrive un test che fallisce prima di correggere.
- Ogni consegna: ZIP dell'extension + elenco breve di cose da provare (`docs/PROVE.md`).
- Versione in `vrmodeler/core/version.py` e in `vrmodeler/blender_manifest.toml`: devono coincidere. Tag git `vX.Y.Z` a ogni consegna.

## Comandi
- Tutti i test: `python tools/run_tests.py` (serve il modulo `bpy`: `pip install bpy==5.2.5` in un virtualenv con Python 3.13; `VRM_BLENDER_PYTHON` indica quel Python).
- Solo controlli statici: `python tools/check.py`.
- Pacchetto: `python tools/build.py dist` (con il Python che ha `bpy`).
- Riprodurre una registrazione: `python tools/replay.py REGISTRAZIONE.jsonl.gz --blend SCENA.blend`.
