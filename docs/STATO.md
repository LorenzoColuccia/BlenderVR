# Stato del progetto

Aggiornato: 2026-12-01, versione 0.1.0 (fase 1, fondamenta).

## Cosa c'e'
- Nucleo senza Blender: matematica di pose e quaternioni, input dei controller con soglie a isteresi, strato di comandi con annulla, strumento "afferra e sposta", statistiche dei frame, registrazione `.jsonl.gz`, riproduzione, specifica delle azioni OpenXR, geometria dei raggi e testo del riquadro.
- Collegamento con Blender: set di azioni OpenXR proprio, lettura di visore e controller, ciclo per frame con `bpy.app.timers`, scena (oggetto piu' vicino, raggio, pose, selezione, annulla), disegno nella vista 3D e nel visore, simulatore con mouse e tastiera, riproduzione, pannello, preferenze.
- Strumenti di sviluppo: `tools/run_tests.py`, `tools/check.py`, `tools/build.py`, `tools/replay.py`.

## Provato
- [test] 39 test del nucleo con Python 3.11 e 3.13.
- [headless] 15 test con Blender 5.2.5 LTS e 5.3.0 come modulo Python: scena, simulatore pilotato da codice, registrazione e riproduzione che riporta l'oggetto nella stessa posizione, errori contati, installazione dello ZIP come extension.
- [headless] L'API XR di Python e' identica in 5.2.5 e 5.3.0 (stesse firme).

## Non ancora provato
- Sessione VR vera, controller del Frame, vibrazione.
- Disegno dei raggi e del riquadro (serve una GPU: in background non si disegna).
- Simulatore con mouse e tastiera veri, pannello disegnato.
- Se il ciclo per frame va davvero a 90 Hz in VR: lo diranno gli fps nelle registrazioni.

## Prossimi passi
1. Prove dell'utente con `docs/PROVE.md`.
2. Correzioni dalle registrazioni.
3. Fase 2: navigazione (muovere, ruotare e scalare il mondo con due mani), selezione migliore, menu sul polso.

## Decisioni aperte (chiedere all'utente)
- Uso principale e tre differenze da Freebird.
- Nome definitivo.
- Repository su GitHub: lo crea l'utente o lo preparo io.
- Conferma delle regole in `AGENTS.md`.
