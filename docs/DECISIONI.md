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

## D13. Spostarsi piu' lontano (0.2.2)
Prova dell'utente sulla 0.2.0: "all'inizio il movimento e' minimo anche se muovo la mano di molto, poi scalando aumenta". Le registrazioni mostrano che la presa del mondo era corretta (1:1, la mano resta attaccata al mondo entro 1-2 cm), ma la sessione parte dalla camera della scena, a circa 10 m dagli oggetti: 30 cm di trascinamento si notano appena. Due rimedi:
- Accelerazione della presa a una mano: guadagno = 1 + boost * 3 * max(0, velocita' - 0,3 m/s), massimo 6, velocita' fisica della mano media su qualche frame. I movimenti lenti restano 1:1 (precisione), quelli veloci viaggiano di piu'. Con guadagno diverso da 1 la mano scivola sul mondo di (guadagno - 1) volte il movimento: il punto di presa si aggiorna ogni frame. La presa a due mani resta esatta.
- Volo con lo stick sinistro, nella direzione del controller sinistro (anche in alto e in basso), di lato in orizzontale; curva quadratica con zona morta 0,15; velocita' in proporzione alla scala del mondo. Disattivo mentre si tiene il mondo o mentre la mano sinistra tiene un oggetto. Per questo la rotazione a scatti resta solo sullo stick destro.
Da valutare dopo le prove: vignettatura durante il volo se da' nausea.

## D14. Due mani: si scala l'oggetto, non il mondo (0.2.3)
Richiesta dell'utente dopo la 0.2.2. Se una mano tiene degli oggetti e l'altra preme il grip nel vuoto (o sugli stessi oggetti), la seconda mano si unisce alla presa: trasformazione di similitudine dai due punti di presa iniziali ai due attuali, con scala uniforme = distanza attuale / distanza iniziale, rotazione minima che porta il vettore tra le mani iniziale su quello attuale (in 3D, senza rollio attorno all'asse tra le mani), traslazione del punto medio. Quando la seconda mano lascia, la prima continua da dove si trova l'oggetto, senza salti. Alla fine un solo comando `object.set_transforms` con posizione, rotazione e scala. Se la seconda mano tocca un altro oggetto, lo prende come presa separata. La presa del mondo a due mani resta per spostare e ruotare; la scala del mondo e' un'opzione ("Scale World", spenta).

## D15. Priorita' alla scultura, numpy ammesso (2026-12-01)
Scelta dell'utente. L'ordine diventa: esperimento di scultura, poi menu sul polso pensato per la scultura (pennello, raggio, forza), poi interfaccia e modellazione poligonale. numpy e' incluso in Blender e serve per i pennelli propri e per le misure; il nucleo puo' usarlo, ma i test del nucleo che lo richiedono devono installarlo anche in CI.

## D16. Scultura con i pennelli di Blender (2026-12-01)
Esito di E1: `sculpt.brush_stroke` con punti 3D, un tratto breve per frame, raggio in unita' di scena e falloff a sfera. Si hanno tutti i pennelli, la simmetria e le prestazioni di Blender (0,3 ms per frame, indipendente dai vertici). Il pennello numpy resta solo come riserva. Da risolvere nel prototipo: l'annulla di un tratto VR in un passo e l'inizio del tratto (serve una vista del PC che guardi il pennello).

## D17. Scultura in VR: tocchi, vista e annulla (0.3.0)
- Un tocco (`sculpt.brush_stroke` in exec) quando la punta del pennello si e' spostata di almeno il 25% del raggio; raggio in centimetri fisici (5 cm all'inizio). Punta (da 0.3.1): punto del raggio aim alla distanza della superficie colpita, misurata con un raycast sull'oggetto quando non si scolpisce e bloccata durante il tratto; il punto vero del tocco lo trova Blender (`override_location=True`) con il suo raycast dalla vista allineata al raggio. In 0.3.0 la punta era 6 cm davanti al controller e quasi mai sulla superficie (mediana 13,6 cm, 80 frame su 8.647 entro il raggio). Quali punti riceve ogni pennello: D18.
- Prima di ogni tocco la vista 3D del PC viene messa con la camera sul controller, a guardare lungo il raggio: il centro della vista e' il punto mirato, e Blender ci trova la superficie. A fine tratto torna com'era. Nel simulatore no (la vista e' quella del mouse).
- Raggio in unita' di scena e falloff a sfera impostati a inizio tratto sul pennello e sulle impostazioni unificate, ripristinati a fine tratto.
- Annulla: ogni tocco e' un passo di Blender (vedi E1). Un registro (`UndoLog`) conta i passi di ogni azione VR (1 per i comandi, N per un tratto). A e B chiamano `vrmodeler.undo`/`redo`, operatori eseguiti dal gestore eventi XR (mai da un timer), che ripetono `ed.undo`/`ed.redo` per quei passi. Durante la sessione la cronologia sale a 256 passi e torna al valore di prima alla fine. Limite noto: azioni fatte sul PC durante la sessione non sono nel registro e lo sfasano; Ctrl+Z sul PC annulla un tocco alla volta.
- `tools/check.py` ammette `ops.ed.undo`/`redo` solo in `vrmodeler/blender/history_ops.py`.
- In Blender in background un tratto di scultura seguito dall'accesso al pennello fa cadere il processo: in background il ponte non scolpisce (i tocchi risultano falliti). Solo test con finestra, cioe' sul PC dell'utente.

## D18. Punti per tipo di pennello e presa dell'oggetto in scultura (0.3.2)
- Ogni tocco VR e' un tratto di Blender a se' (exec). Nel codice di Blender (5.0, `editors/sculpt_paint`) alcuni pennelli non agiscono al primo punto di un tratto: Pinch, Multiplane Scrape, Clay Thumb, Slide Relax (id `TOPOLOGY`) e Paint lo saltano; Clay Strips, Plane (Flatten, Fill, Scrape), Pinch, Multiplane Scrape e Clay Thumb non fanno nulla se la direzione del tratto (`grab_delta`) e' zero, e al primo punto lo e' sempre; Smear e Displacement Smear spostano di quanto si e' mossa la punta dal punto prima. Con un solo punto per tocco non facevano nulla.
- Regole in `core/brushes.py`: pennelli che trascinano (come prima) e questi pennelli "con direzione" ricevono `[precedente, attuale]`, cosi' il primo punto (saltato o senza direzione) da' la direzione al secondo; gli altri (Draw, Clay, Smooth, Inflate, Crease, Layer...) solo `[attuale]`, per non toccare due volte lo stesso punto.
- Clay Thumb: Blender aumenta l'inclinazione del "pollice" di 0,8 gradi a ogni punto del tratto (fino a 60) e usa la media della pressione degli ultimi 10 punti. Ogni tocco VR manda `[precedente] * (n + 1) + [attuale]`: i punti ripetuti hanno direzione zero, quindi non deformano ma fanno crescere inclinazione e media. n = 10 + 3 per ogni tocco gia' fatto nel tratto, al massimo 30 (24 gradi): limite scelto per il costo. Misurato nel Blender dell'utente su 10.242 vertici e raggio 5 cm: 3,2 ms in media per tocco, 6,2 al massimo (gli altri pennelli 0,4-0,7 ms).
- In scultura il grip vicino all'oggetto scolpito (entro 12 cm dal suo riquadro, in scala con il mondo) lo prende in mano come in modalita' oggetto: posizione e rotazione seguono la mano, la seconda mano scala. Solo quell'oggetto: la selezione non cambia (cambiarla in scultura farebbe cambiare l'oggetto attivo). Lontano, il grip afferra il mondo.
- Blender in scultura non registra le modifiche alle proprieta' (`ED_undo_is_legacy_compatible_for_property` salta le modalita' di pittura e scultura) e la cronologia li' e' fatta di passi di scultura: per non mescolarci passi globali, `undo_push` in scultura non viene chiamato. Lo spostamento finisce nel registro VR come voce "transforms" con prima/dopo; A/B la annullano/ripetono rimettendo le trasformazioni, gli altri passi restano su `ed.undo`/`ed.redo`. A o B mentre si tiene l'oggetto annullano la presa in corso (l'oggetto torna dov'era) senza toccare la cronologia. Limite: Ctrl+Z sul PC non annulla questi spostamenti.

## D19. Menu sul polso e disegno (0.4.0)
- Il menu e' un pannello attaccato al polso sinistro, rivolto verso la testa (asse x allineato alla destra della testa), 24 cm di larghezza fisica sopra il controller; si usa con il raggio destro e il grilletto. Si apre girando il palmo verso la testa (asse +X della posa grip sinistra, che per OpenXR esce dal palmo; mostrato sopra 0,7 di coseno, nascosto sotto 0,45, non mentre si tiene il grip) o con B sinistro (fissato finche' non lo si ripreme). L'asse del palmo e' dedotto dalla specifica OpenXR, non ancora visto nel visore.
- B sinistro non fa piu' "ripeti": l'operatore `vrmodeler.redo` ignora le pressioni della mano sinistra (`event.xr.user_path`) e la sessione legge B sinistro come tasto del menu.
- Grilletto destro sul pannello: lo prende il menu e non arriva alla scultura; fuori dal pannello scolpisce come prima. I cursori seguono il raggio anche fuori dal pannello finche' il grilletto e' premuto.
- Annulla e ripeti non sono nel menu: il menu gira nel timer della sessione, e `ed.undo` da un timer fa chiudere Blender (D12).
- Cambio di modalita' dal menu con `object.mode_set` senza passo di annulla: con il passo (`undo=True`) Blender in background va in crash, e non serve per scolpire. Non e' nel registro VR: A dopo un cambio di modalita' annulla l'azione VR precedente.
- Pennelli dalla libreria Essentials (`brush.asset_activate`), nomi in `core/panel.py`. Forza sulle impostazioni unificate se attive, altrimenti sul pennello. Direzione: le coppie di Blender (Add/Subtract, Smooth/Enhance Details, Magnify/Pinch, Inflate/Deflate, Sharpen/Soften). Simmetria: `use_mirror_x/y/z` della mesh.
- Testo nel visore: `blf` disegnato in 3D nel callback POST_VIEW (anche nella regione XR) con la matrice del pannello. Verificato nella vista 3D del PC dell'utente; nel visore da provare.
- Profondita': raggi e riquadri con depth test (spariscono dietro gli oggetti); pannello disegnato sempre davanti e scritto nel depth buffer, cosi' il raggio dietro il pannello sparisce; cerchio del pennello sempre visibile (come il cursore di Blender), perche' durante il tratto la punta puo' finire appena dentro la superficie.
- Cerchio del pennello: normale della superficie dal raycast quando non si scolpisce; durante il tratto resta quella di inizio tratto (un raycast per frame durante il tratto ricostruirebbe l'albero BVH della mesh appena modificata, costoso sulle mesh grandi).
