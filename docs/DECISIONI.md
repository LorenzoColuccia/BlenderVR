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

## D7. Afferrare (aggiornata in 0.2.0)
Il grip prende solo oggetti vicini alla mano (entro 12 cm fisici dal loro riquadro); il grilletto lavora con il raggio (seleziona, e tenendo premuto trascina). In 0.1.0 il grip prendeva anche con il raggio: in una scena piena di oggetti il raggio colpisce quasi sempre qualcosa e non si potrebbe mai afferrare il mondo. Se l'oggetto preso e' selezionato insieme ad altri, si sposta tutta la selezione (come in Blender). Un oggetto si tiene con una mano sola. Se la sessione finisce mentre si tiene qualcosa, l'oggetto resta dove si trova e si registra il comando. Un clic senza movimento non crea un passo "Move".

## D8. Licenza e nome
GPL-3.0-or-later, come richiesto di fatto per le extension di Blender in Python. Nome provvisorio "VR Modeler", id `vrmodeler`.

## D9. Navigazione: come Blender compone le trasformazioni (0.2.0)
Dal sorgente di Blender (`wm_xr_session.cc`): posa nel mondo = navigazione * posa base * posa del visore, e la scala della navigazione moltiplica la matrice. La navigazione e' quindi la trasformazione piu' esterna, in coordinate del mondo: per spostare il mondo si calcola una correzione D (traslazione, rotazione attorno a Z, scala uniforme) che riporta i punti attuali delle mani sui punti dove hanno afferrato, e si applica D * navigazione. Nel ciclo principale l'aggiornamento delle azioni XR avviene prima dei timer Python, quindi le pose lette nel timer sono gia' calcolate con l'ultima navigazione impostata (nessuna doppia correzione). Blender limita la scala tra `clip_start` e `clip_end` delle impostazioni XR: usiamo gli stessi limiti.

## D10. Comodita'
Rotazione solo orizzontale (niente rollio o beccheggio del mondo). Rotazione a scatti di 30 gradi attorno alla testa, una per spinta dello stick, e mai mentre si tiene il mondo. La distanza di presa e la lunghezza del raggio seguono la scala del mondo, cosi' restano uguali in centimetri fisici.

## D11. Comandi e annulla
Nuovi comandi: `object.set_poses` (un solo passo di annulla per tutta la selezione), `select.only`, `select.none`. Gli strumenti sono in catena: presa, cronologia, navigazione; ogni strumento consuma i suoi eventi e passa gli altri.

## D12. Mai annullare da un timer (0.2.1)
In 0.2.0 A chiamava `bpy.ops.ed.undo()` dal timer Python e Blender si chiudeva (crash in `BKE_main_view_layers_synced_ensure`, dentro `wm_event_do_notifiers`). I timer Python girano dentro `wm_event_do_notifiers`, che dopo il timer continua a usare la scena di prima, mentre l'annulla l'ha ricaricata. Il percorso sicuro e' quello delle azioni VR di Blender: le voci `a` e `b` del nostro set di azioni chiamano `ed.undo` ed `ed.redo` (modo PRESS), e Blender le esegue nel gestore degli eventi XR, che riallinea scena e dati dopo l'annulla (`wm_event_handle_xrevent`). Il nostro codice vede solo la pressione e interrompe le prese in corso, senza rimettere a posto gli oggetti. `tools/check.py` blocca ogni chiamata a `ops.ed.undo(` o `ops.ed.redo(` nel codice dell'extension.
