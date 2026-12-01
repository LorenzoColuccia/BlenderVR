# VR Modeler (nome provvisorio)

Extension per Blender che porta la modellazione in VR. Versione 0.1.0: solo le fondamenta, cioe' l'infrastruttura su cui costruire gli strumenti. Pensata per lo Steam Frame in streaming dal PC con SteamVR, ma usa OpenXR e dovrebbe funzionare con qualunque visore che SteamVR supporta.

## Cosa fa la 0.1.0
- Durante una sessione VR legge visore e controller con un proprio set di azioni (Valve Index, Oculus Touch, HTC Vive; i controller del Frame arrivano tramite la rimappatura di SteamVR).
- Uno strumento di prova, "afferra e sposta": tieni premuto il grip vicino a un oggetto (entro 12 cm) o puntandolo con il raggio, muovi la mano, rilascia. Ogni rilascio e' un passo di annulla (Ctrl+Z).
- Raggi dei controller disegnati nel visore e nella vista 3D: blu a riposo, giallo sopra un oggetto, verde mentre lo tieni. Vibrazione breve quando afferri e quando rilasci.
- Simulatore: lo stesso strumento si usa con mouse e tastiera, senza visore.
- Registrazione di ogni sessione (input, tempi dei frame, errori) e riproduzione.
- Nella vista 3D, in alto a sinistra: fps, tempo per frame e tempo usato dall'add-on.

Non c'e' ancora un modo per muoversi nella scena in VR (arriva nella fase 2): ci si sposta camminando.

## Installazione
Lo ZIP si scarica dalla pagina Releases del repository (https://github.com/LorenzoColuccia/BlenderVR/releases); le versioni in prova sono allegate ai controlli delle pull request.

1. Blender 5.2 LTS o successivo (il manifest accetta dalla 4.2, ma e' provato solo su 5.2.5 e 5.3.0 in background).
2. Modifica > Preferenze > Get Extensions > menu in alto a destra > Install from Disk... > `vrmodeler-0.1.0.zip`.
3. Nella vista 3D premi N: scheda "VR Modeler".

Non serve l'add-on "VR Scene Inspection". Se e' attivo, durante la sessione vale il set di azioni di VR Modeler.

## Uso in VR (PC + Steam Frame)
1. In SteamVR: Impostazioni > OpenXR > imposta SteamVR come runtime OpenXR predefinito.
2. Frame collegato al PC (chiavetta), SteamVR aperto.
3. Scheda "VR Modeler" > Start VR Session.

## Simulatore
Scheda "VR Modeler" > Simulate Controllers, poi con il mouse sopra la vista 3D:
- mouse: punta il controller; rotella: avvicina o allontana la mano; Ctrl+rotella: zoom della vista
- tasto sinistro tenuto: grip (afferra); T: grilletto; A / B: pulsanti
- Tab: cambia mano; Esc: chiude il simulatore

## Registrazioni
- Attive di default (opzione "Record Sessions"). Una per sessione, file `AAAAMMGG-hhmmss-*-xr.jsonl.gz` (o `-sim`).
- "Open Recordings Folder" apre la cartella; "Copy Recording Path" copia il percorso dell'ultima.
- "Replay Recording" la rigioca in Blender, rimettendo prima gli oggetti dove erano all'inizio (annullabile).
- Per far riprodurre un problema: manda il file `.jsonl.gz` e, se serve, il `.blend`.

## Sviluppo
- `vrmodeler/core/`: logica pura (matematica, input, comandi, strumenti, registrazione), senza Blender.
- `vrmodeler/blender/`: collegamento con Blender (sessione XR, scena, disegno, operatori, pannello).
- `tests/core/` girano con qualunque Python 3.11+; `tests/blender/` con il modulo `bpy`.
- Regole e comandi in `AGENTS.md`; stato in `docs/STATO.md`; scelte in `docs/DECISIONI.md`; cosa provare nel visore in `docs/PROVE.md`.

Licenza: GPL-3.0-or-later.
