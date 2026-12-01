# Stato del progetto

Aggiornato: 2026-12-01. Versione stabile: 0.2.3 (pull request #1 unita in `main`). Esperimento di scultura fatto (E1, `docs/ESPERIMENTI.md`): pennelli di Blender pilotati con punti 3D, circa 0,3 ms per frame anche su 160.000 vertici. Prossimo: 0.3.0, scultura in VR.

## Cosa c'e'
- 0.2.0: navigazione (presa del mondo a una e due mani, rotazione a scatti, ritorno), selezione e trascinamento con il grilletto, presa da vicino con il grip, spostamento della selezione, annulla/ripeti dai controller, riquadri colorati, presa e raggio in scala con il mondo, navigazione nelle registrazioni.
- Nucleo senza Blender: matematica di pose e quaternioni, input dei controller con soglie a isteresi, strato di comandi con annulla, strumento "afferra e sposta", statistiche dei frame, registrazione `.jsonl.gz`, riproduzione, specifica delle azioni OpenXR, geometria dei raggi e testo del riquadro.
- Collegamento con Blender: set di azioni OpenXR proprio, lettura di visore e controller, ciclo per frame con `bpy.app.timers`, scena (oggetto piu' vicino, raggio, pose, selezione, annulla), disegno nella vista 3D e nel visore, simulatore con mouse e tastiera, riproduzione, pannello, preferenze.
- Strumenti di sviluppo: `tools/run_tests.py`, `tools/check.py`, `tools/build.py`, `tools/replay.py`.

## Provato
- [test] 77 test del nucleo (0.2.3) con Python 3.11 e 3.13 (0.2.0), compresa la navigazione con un modello del visore.
- [headless] 17 test (0.2.0); in 0.1.0 erano 15 con Blender 5.2.5 LTS e 5.3.0 come modulo Python: scena, simulatore pilotato da codice, registrazione e riproduzione che riporta l'oggetto nella stessa posizione, errori contati, installazione dello ZIP come extension.
- [headless] L'API XR di Python e' identica in 5.2.5 e 5.3.0 (stesse firme).

## Provato dall'utente (2026-12-01, Steam Frame via chiavetta, Windows, Blender 5.2.0)
- [visore] Tutte le 10 prove di `docs/PROVE.md` riuscite: pannello, simulatore, annulla, replay, sessione VR, raggio in avanti dalla punta dei controller, presa a distanza e da vicino, vibrazione, annulla dopo la sessione.
- [visore] Dalle registrazioni (3 sessioni VR, 87-159 s): circa 71,5 fps costanti, intervallo mediano 13,9 ms, p95 15,3-15,8 ms. Il lavoro dell'add-on costa 0,11 ms per frame in media (massimo 1-3 ms). Zero errori.
- Il ritmo di 13,9 ms corrisponde a 72 Hz, la frequenza impostata in SteamVR. Passando a 144 Hz nella stessa sessione l'intervallo mediano scende a 6,9 ms (p95 7,8-9 ms): il ciclo segue il visore (ipotesi D3 confermata), almeno con una scena semplice.
- Il testo con fps e tempi compare solo sul monitor, non nel visore (previsto: il testo in VR arriva con la fase 3).

## Prima prova della 0.2.0 [visore]
- A (annulla) faceva chiudere Blender: corretto in 0.2.1 (D12).
- Presa del mondo: corretta nei numeri ma "si muove poco all'inizio": in 0.2.2 accelerazione della presa e volo con lo stick sinistro (D13).
- Selezione, trascinamento, presa da vicino, scala a due mani: usati nelle registrazioni senza errori; nessun riscontro esplicito.

## Prova della 0.2.2 [visore]
- L'utente tiene Grab Boost 1,18 e Fly Speed 6,63 e chiede di scalare gli oggetti invece del mondo: fatto in 0.2.3 (D14).

## Prova della 0.2.3 [visore]
- L'utente: "perfetto". Registrazione di 93 s: 10 trasformazioni a due mani (scala degli oggetti), 8 spostamenti, 0 errori, circa 142 fps (p95 7,3 ms), add-on 0,14 ms per frame. Le preferenze sono rimaste dopo la reinstallazione.
- Annulla/ripeti con A/B dopo la correzione: non risulta dalle registrazioni (Blender li esegue da se'), da confermare a voce.

## Non ancora provato
- 0.2.0 nel visore: tutta la navigazione, selezione, trascinamento, annulla/ripeti dai controller (`docs/PROVE.md`).
- Scene pesanti.

## Prossimi passi
1. Codice su GitHub (https://github.com/LorenzoColuccia/BlenderVR) con test automatici verdi. Release 0.1.0: la crea l'utente con il workflow `release`.
2. Prove della 0.2.0 nel visore (pull request `fase-2-navigazione`).
3. 0.3.0: primo menu sul polso con testo nel visore.

## Decisioni aperte (chiedere all'utente)
- Uso principale e tre differenze da Freebird.
- Nome definitivo.
- Conferma delle regole in `AGENTS.md`.
