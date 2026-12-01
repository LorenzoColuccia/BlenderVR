# Registro delle decisioni

## D1. Extension Python, con un nucleo separato da Blender (2026-12-01)
Si parte come extension di Blender (formato 4.2+), non come fork in C++ ne' come app VR separata. La logica sta in `vrmodeler/core/` senza import di Blender, cosi' si prova con test veloci e senza visore; `vrmodeler/blender/` e' un adattatore sottile. Se servira' qualcosa che l'API Python non offre (per esempio lo sguardo), si valutera' una piccola patch in C++.

## D2. Set di azioni OpenXR proprio
Al via della sessione (`xr_session_start_pre`) si crea il set `vrmodeler` con pose grip e aim, grilletto, grip, A, B, click e assi dello stick, vibrazione. Si attiva al primo frame della sessione, dopo gli eventuali handler di "VR Scene Inspection". I percorsi dei profili Index, Touch e Vive sono gli stessi che usa Blender nei suoi default. Il profilo dei controller del Frame non e' incluso: SteamVR rimappa da quelli dell'Index; lo si aggiunge solo dopo una prova.

## D3. Ciclo per frame con un timer
Nessun handler Python "per frame XR" esiste: si usa `bpy.app.timers` con intervallo 0 durante la sessione VR, 1/90 s nel simulatore. Ipotesi da verificare: in VR il ciclo principale di Blender e' scandito dai frame del visore. Gli fps registrati lo confermeranno o no.

## D4. Strato di comandi
Ogni modifica definitiva passa da un comando con nome e parametri (`object.set_pose`). Il comando fa un passo di annulla e finisce nella registrazione. Durante il trascinamento la scena si aggiorna direttamente, senza passi di annulla.

## D5. Registrazioni
JSON Lines compresso con gzip, scaricato su disco ogni 90 righe (dopo un crash si perde al massimo circa un secondo). Posizioni a 6 decimali, rotazioni a 7: con meno decimali la riproduzione non tornava identica. All'inizio la registrazione salva le matrici di tutti gli oggetti, per rimetterli a posto prima di riprodurre. Attive di default, disattivabili.

## D6. Direzione del raggio
Il raggio esce lungo -Z della posa aim, come fa Blender nel suo disegno dei controller (`wm_xr_draw`: `madd_v3_v3v3fl(ray, mat[3], mat[2], -scale)`).

## D7. Afferrare
Prima l'oggetto piu' vicino alla mano (distanza dal suo riquadro, entro 12 cm), altrimenti quello colpito dal raggio. Un oggetto si tiene con una mano sola. Se la sessione finisce mentre si tiene qualcosa, l'oggetto resta dove si trova e si registra il comando.

## D8. Licenza e nome
GPL-3.0-or-later, come richiesto di fatto per le extension di Blender in Python. Nome provvisorio "VR Modeler", id `vrmodeler`.
