# Regole per chi lavora su questo repository

Valgono per persone e agenti AI (Claude). Riprese da Go-oN Frame; numpy ammesso su richiesta dell'utente (2026-12-01).

## Regole
- Mai cancellare file o dati dell'utente senza una richiesta esplicita.
- Solo libreria standard di Python, numpy (incluso in Blender) e i moduli di Blender (`bpy`, `mathutils`, `gpu`, `blf`, `bpy_extras`, `gpu_extras`, `bmesh`). Niente altri pacchetti esterni.
- Mai chiamare `bpy.ops.ed.undo`/`redo` dal codice: fanno chiudere Blender se eseguiti da un timer (D12).
- Esperimenti in `tools/spikes/`: script da eseguire dentro Blender, che lasciano la scena dell'utente com'era. Prima di eseguirli sul PC dell'utente serve il suo permesso.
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
- Ogni lavoro nuovo va su un ramo e diventa una pull request verso `main`, con: cosa cambia, cosa provare nel visore (`docs/PROVE.md`), test automatici verdi (workflow `tests`, che allega anche lo ZIP). `main` resta sempre funzionante.
- L'utente prova lo ZIP della pull request e la unisce (o chiede di unirla).
- Versione in `vrmodeler/core/version.py` e in `vrmodeler/blender_manifest.toml`: devono coincidere, con una sezione in `docs/CHANGELOG.md`.
- Pubblicare una versione: su GitHub, Actions > release > Run workflow su `main`. Il workflow ripete i test, costruisce lo ZIP, crea il tag `vX.Y.Z` e la release. Le sessioni di Claude non possono creare tag o release: lo fa l'utente con quel pulsante.

## Comandi
- Tutti i test: `python tools/run_tests.py` (serve il modulo `bpy`: `pip install bpy==5.2.5` in un virtualenv con Python 3.13; `VRM_BLENDER_PYTHON` indica quel Python).
- Solo controlli statici: `python tools/check.py`.
- Pacchetto: `python tools/build.py dist` (con il Python che ha `bpy`).
- Riprodurre una registrazione: `python tools/replay.py REGISTRAZIONE.jsonl.gz --blend SCENA.blend`.
