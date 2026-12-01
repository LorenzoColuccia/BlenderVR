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

## Provato dall'utente (2026-12-01, Steam Frame via chiavetta, Windows, Blender 5.2.0)
- [visore] Tutte le 10 prove di `docs/PROVE.md` riuscite: pannello, simulatore, annulla, replay, sessione VR, raggio in avanti dalla punta dei controller, presa a distanza e da vicino, vibrazione, annulla dopo la sessione.
- [visore] Dalle registrazioni (3 sessioni VR, 87-159 s): circa 71,5 fps costanti, intervallo mediano 13,9 ms, p95 15,3-15,8 ms. Il lavoro dell'add-on costa 0,11 ms per frame in media (massimo 1-3 ms). Zero errori.
- Il ritmo di 13,9 ms corrisponde a 72 Hz: quasi certamente la frequenza impostata in SteamVR per il Frame. Conferma l'ipotesi D3 (il ciclo e' scandito dai frame del visore). Da verificare con SteamVR a 90 Hz.
- Il testo con fps e tempi compare solo sul monitor, non nel visore (previsto: il testo in VR arriva con la fase 3).

## Non ancora provato
- Frequenze del visore diverse da 72 Hz; scene pesanti.

## Prossimi passi
1. Codice su GitHub (https://github.com/LorenzoColuccia/BlenderVR) con test automatici verdi. Release 0.1.0: la crea l'utente con il workflow `release`.
2. Fase 2: navigazione (muovere, ruotare e scalare il mondo con due mani), selezione migliore, menu sul polso.

## Decisioni aperte (chiedere all'utente)
- Uso principale e tre differenze da Freebird.
- Nome definitivo.
- Conferma delle regole in `AGENTS.md`.
