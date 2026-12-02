# Stato del progetto

Aggiornato: 2026-12-03. Versione stabile: 0.2.3 (pull request #1 unita in `main`). Esperimento di scultura fatto (E1). Pronte da unire: 0.3.2, scultura in VR (ramo `scultura-vr`, pull request #3) e 0.5.3, menu sul polso con icone e strumenti a lama (ramo `menu-polso`, pull request #4), entrambe provate nel visore. In prova: 0.6.0, pannello in stile Blender, modificatori ed Edit Mode (ramo `interfaccia-modifica`, pull request #5, sopra `menu-polso`) e 0.7.0, immagini di riferimento dal visore (ramo `immagini`, pull request #6), provate nel visore il 2026-12-02 ("esperienza molto positiva"). Provata nel visore: 0.8.2 (2026-12-02: pannello aperto puntando la mano sinistra va bene, troppo vicino alla faccia; fps in calo). In prova: 0.9.0, pannello come le Proprieta', maschera, remesh, fluidita' (ramo `pannello-proprieta`, sopra `comandi`). In prova: 0.9.1, analisi del progetto e miglioramenti (ramo `analisi-miglioramenti`, sopra `pannello-proprieta`). In prova: 0.10.0, pannello fissato al controller sinistro (ramo `pannello-ancorato`, sopra `analisi-miglioramenti`); l'utente, dopo aver provato la 0.9.1 ("sembra andare abbastanza bene"), non e' convinto del pannello e di come si muove: deve essere ancorato al controller. In prova: 0.11.0, bordo del pennello sulla mesh e sezione a parte del pannello (ramo `linea-pennello-e-sezione-a-parte`, sopra `pannello-ancorato`); richieste dell'utente (2026-12-02 sera): togliere il cerchio tangente alla superficie e mostrare l'effetto del pennello (chiarito: basta l'intersezione fra una sfera e la mesh con il bordo evidenziato, senza colorare), mettere Settings, Images e Modifiers in una sezione a parte rispetto alla modalita' di lavoro, pannello attaccato alla mano (la 0.10.0 lo fa gia', non ancora provata). La 0.8.1 e' stata provata nel visore il 2026-12-02: il gesto dell'orologio per il menu non e' piaciuto, sostituito nella 0.8.2 (Y sinistro o puntare la mano sinistra).

## Cosa c'e'
- 0.2.0: navigazione (presa del mondo a una e due mani, rotazione a scatti, ritorno), selezione e trascinamento con il grilletto, presa da vicino con il grip, spostamento della selezione, annulla/ripeti dai controller, riquadri colorati, presa e raggio in scala con il mondo, navigazione nelle registrazioni.
- Nucleo senza Blender: matematica di pose e quaternioni, input dei controller con soglie a isteresi, strato di comandi con annulla, strumento "afferra e sposta", statistiche dei frame, registrazione `.jsonl.gz`, riproduzione, specifica delle azioni OpenXR, geometria dei raggi e testo del riquadro.
- Collegamento con Blender: set di azioni OpenXR proprio, lettura di visore e controller, ciclo per frame con `bpy.app.timers`, scena (oggetto piu' vicino, raggio, pose, selezione, annulla), disegno nella vista 3D e nel visore, simulatore con mouse e tastiera, riproduzione, pannello, preferenze.
- Strumenti di sviluppo: `tools/run_tests.py`, `tools/check.py`, `tools/build.py`, `tools/replay.py`.

## Provato
- [test] 89 test del nucleo con Python 3.11 e 3.13 (0.3.0), compresi navigazione su un modello del visore, scultura e registro di annulla.
- [headless] 22 test con Blender 5.2.5 come modulo Python (0.3.0): scena, simulatore pilotato da codice, registrazione e riproduzione, errori contati, installazione dello ZIP come extension, ponte di scultura (in background non scolpisce, D17). In 0.1.0 provati anche con 5.3.0.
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

## Prova della 0.3.0 [visore] e verifica della 0.3.1
- 0.3.0: "premere il grilletto non fa nulla". Registrazione: 73 tratti, 1.299 tocchi eseguiti da Blender, nessuno fallito, ma la punta era quasi sempre lontana dalla superficie. Corretto in 0.3.1 (D17).
- 0.3.1, verifica nel Blender dell'utente (con permesso, scena temporanea, codice nuovo caricato al volo, senza visore): raggio sulla sfera trovato a 1,0 m, 30 tocchi su 30 riusciti, mesh deformata (pennello Draw, 3 cm, sfera da 10.242 vertici), vista e pennello rimessi come prima.

- 0.3.1 [visore]: "funziona molto meglio"; Clay Strips e Clay Thumb non funzionavano (causa e correzione in D18, 0.3.2). Richiesta: prendere e ruotare l'oggetto con il grip in scultura (0.3.2).
- 0.3.2, verifica nel Blender dell'utente (con permesso, scena temporanea poi rimossa, pennelli Essentials, senza visore): tratto di 16 tocchi su una sfera da 10.242 vertici con la regola vecchia e con la nuova. Con la vecchia non deformavano nulla Clay Strips, Clay Thumb, Flatten/Contrast, Fill/Deepen, Scrape/Fill, Pinch/Magnify, Scrape Multiplane e Relax Slide; con la nuova deformano tutti. Draw, Clay, Smooth, Inflate, Layer, Crease, Grab e Snake Hook uguali con le due regole. Clay Thumb 3,2 ms per tocco (max 6,2). Oggetto spostato e ruotato in scultura: il tocco cade dove punta il raggio (picco a 1 cm), trasformazione rimessa com'era. Scena dell'utente intatta (ancora in scultura, vista e pennelli com'erano).
- 0.3.2 [visore]: "funziona tutto" (pennelli con direzione, presa e rotazione dell'oggetto in scultura).
- 0.4.0, verifica nella vista 3D del PC dell'utente (con permesso, disegno temporaneo poi tolto): pannello con testo `blf` in 3D leggibile, raggio con depth test che si ferma sul bordo della sfera, scritta sotto il pannello. Nessun errore.

- 0.4.0 [visore]: "mi sta piacendo molto". Richieste: icone di Blender e pannello ingrandibile con tutti i pennelli, raggio e forza sbagliati dopo aver rimpicciolito l'oggetto, pannello attaccato al polso, strumenti tipo Line Project con il controller come lama (0.5.0).
- 0.5.0, incidente durante la verifica: Blender dell'utente caduto per i nomi dei pennelli letti con `bpy.data.temp_data()` (D20). Il file era salvato. Corretto: icone incluse nell'add-on.
- 0.5.0, verifica nel Blender dell'utente dopo la correzione (con permesso, a passi, tutto rimosso alla fine): un'icona e poi i due pannelli (normale e "All brushes") disegnati senza errori; Line Project appiattisce il lato a destra della lama esattamente sul piano (0,3 ms), Line Trim lo taglia (18 ms, 10.242 vertici), Line Mask lo maschera (1 a destra, 0 a sinistra); raggio 4,95 cm per 5 cm chiesti su un oggetto a scala 0,5. Blender rimasto aperto, scena dell'utente intatta.
- 0.5.0 [visore]: "con Line Project non vedo cosa sto facendo"; "con A non va indietro nello sculpting", dopo Line Project A non ha annullato solo quella azione. Causa: nessun tocco o taglio dalla VR era un passo di annulla (D21). Corretto in 0.5.1, con anteprima del taglio.
- 0.5.1, verifica nel Blender dell'utente (con permesso, scena temporanea poi rimossa): tre tocchi = tre passi "Draw" nella cronologia; Ctrl+Z premuto dall'utente dopo Line Project ha tolto solo il taglio. Anteprima della lama non ancora vista (solo test).
- 0.5.1 [visore]: la sezione gialla della lama non si vede (era dentro l'oggetto); la maschera non si vede nel visore (D22). Corretto in 0.5.2.
- 0.5.2, verifica nella vista 3D del PC dell'utente (con permesso, disegno temporaneo sul suo oggetto, nulla modificato, vista e impostazioni rimesse): linea di taglio e lato rosso giusti, maschera scurita dal componente.
- 0.5.2 [visore]: ancora niente linea di taglio ne' maschera. Causa trovata leggendo lo stato della sessione dell'utente: la normale della lama sovrascritta dal nome della mano, disegno fallito e componente della superficie spento ("can't multiply sequence by non-int of type 'float'"). Corretto in 0.5.3; verificato con le pose reali dei controller nella vista 3D del PC.

- 0.5.3 [visore]: "i test di ieri funzionavano tutti" (2026-12-02): pannello sul polso, icone e schede, raggio sugli oggetti scalati, Line Project/Trim/Mask con linea di taglio e maschera nel visore, annulla.
- 0.6.0 [test]: 128 test del nucleo (Python 3.11 e 3.13) e 40 con Blender 5.2 come modulo, tra cui pila dei modificatori, primitive in grandezza reale, Edit Mode (puntamento per vertice/faccia, Move, Extrude annullato, Inset, Bevel, Subdivide) e dati della sovrimpressione.
- 0.6.0, verifica nel Blender dell'utente (con permesso, 2026-12-02, Blender 5.2.0, RTX 4070 SUPER con OpenGL, codice del commit fa80f74 scaricato da GitHub in una cartella temporanea, scena temporanea, poi tutto rimosso): cubo da 20 cm creato davanti, Subdivision/Mirror aggiunti, spostati, rimossi e applicati, voxel del Remesh 5,6 mm su un oggetto di 40 cm; passaggio a Edit Mode con passo di annulla; puntamento per faccia e spigolo, selezione, Extrude, Inset, Bevel a 3 segmenti (3 ms), Smooth, deseleziona tutto: ogni operazione ha registrato il suo passo (`ed.undo_push` accettato). Pannello della Edit Mode e sovrimpressione disegnati nella vista 3D senza errori, uguali alle immagini fuori schermo; shader della sovrimpressione compilato. Ctrl+Z non provato (l'utente non poteva in quel momento): da verificare nel visore.
- 0.6.0 [fuori schermo]: pannello di ogni modalita' e sovrimpressione della Edit Mode disegnati con la GPU software (llvmpipe) e guardati come immagini: aspetto corretto, shader compilato. Non e' il visore.

- 0.7.0 [test]: 133 test del nucleo (Python 3.11 e 3.13) e 42 con Blender 5.2 come modulo: cartelle (ordine, pagine, salita, errori, dischi), aggiunta di un'immagine dal pannello, presa di un'immagine in scultura, immagine girata verso l'utente e scelta con il raggio e con il grip, anteprima fatta da Blender, salvata e poi riletta dalla cache.
- 0.7.0 [fuori schermo]: pagina "Images" disegnata e guardata come immagine; colori dell'immagine nel disegno misurati (0,5 resta 128/255 con lo shader scelto).

- 0.6.0 e 0.7.0 [visore, 2026-12-02]: "il resto in generale sembra funzionare"; problemi: niente modo di eliminare, menu sempre presente, ridimensionamento a due mani che non va, gabbia attorno agli oggetti da rivedere (corretti nella 0.8.0, D27-D29).
- 0.8.0 [registrazione]: causa del ridimensionamento trovata nella registrazione della sessione dell'utente (letta con permesso, sola lettura): grip sinistro a riposo a 0,41 (D27).
- 0.8.0 [test]: 140 test del nucleo (Python 3.11 e 3.13) e 43 con Blender 5.2 come modulo, tra cui la sequenza reale del grip (riposo 0,41, stretto 1,0, rilasciato, stretto di nuovo), gesto dell'orologio con attesa, assegnazione dei tasti per lista e premendo il tasto, Delete, preferenze salvate. Pagina Settings disegnata fuori schermo.

- 0.9.0 [test]: 142 test del nucleo e 44 con Blender 5.2 come modulo (schede, pagina Mask, remesh con stima e rifiuto, mano sinistra senza grilletto, posizione del pannello). Pannelli disegnati fuori schermo. Disegno del pannello misurato prima e dopo la cache (D30).

- 0.9.0, verifica nel Blender dell'utente (con permesso, 2026-12-02, commit 5a53106 scaricato da GitHub in una cartella temporanea, scena temporanea "VRM Test 090", poi tolta; la scena dell'utente si chiama "VRM Check" e non e' stata toccata, il Cone e' rimasto in scultura): Fill, Invert, Smooth, Sharpen, Grow, Shrink, Contrast +/-, Clear tutte riuscite (0,1-0,3 ms su una sfera); dopo Fill la maschera vale 1. Voxel Remesh a 1 cm su una sfera di 30 cm: 4.446 facce in 11 ms; voxel 0,1 mm rifiutato ("about 28.0M faces"). Extract e Slice creano il nuovo oggetto e, come in Blender, lasciano attivo il pezzo nuovo in modalita' oggetto (Slice con maschera piena svuota l'originale). Pannello con le schede disegnato sulla RTX 4070 SUPER: 0,2 ms per disegno con la cache (3,6 ms la prima volta).

- 0.9.1 [test]: 157 test del nucleo (Python 3.11 e 3.13) e 70 con Blender 5.2.5 come modulo: indice della scena (16 test, confronto con la ricerca di prima su scene casuali, oggetti rimossi, visibilita', immagini), errori ripetuti e chiusura degli strumenti, Edit Mode (intervalli, firma della mesh, annulla dalla VR), immagini solo online, capacita' del registro annulla.
- 0.9.1 [headless] (Blender 5.2.5 come modulo, scena sintetica, in questo sandbox, senza visore): ricerca dell'oggetto piu' vicino per chiamata da 15,5 a 0,46 ms con 2000 oggetti e da 3,7 a 0,15 ms con 500; `selected()` circa 1000 volte piu' veloce; `EditBridge.state()` da 5,5/20 a 0,004 ms; tolte le ricostruzioni periodiche della sovrimpressione (21,6/91,6 ms). Non e' il visore ne' il PC dell'utente: l'effetto vero si vede dagli fps nel visore (`docs/PROVE.md`, punti 7 e 9).

- 0.10.0 [test]: 174 test del nucleo e 70 con Blender 5.2.5 come modulo: montaggio rigido (stessa posa rispetto al controller con tre pose diverse, offset e scala, inclinazione), valori puliti e limitati, tasti - e + con salvataggio e Reset, retro del pannello (inerte, il grilletto scolpisce, la pallina lo chiude), isteresi del puntamento (una vibrazione invece di sei sul bordo), nota "placement" nelle registrazioni.
- 0.10.0 [registrazioni, sola lettura, sei sessioni del 2026-12-02, rigiocate nel nucleo senza visore]: pannello aperto il 25-72% del tempo, puntato l'1-8% di quel tempo; applicando i valori iniziali ai frame in cui il pannello era aperto, il centro del pannello sta a 0,52-0,59 m dagli occhi (mediana per sessione); e' visto dal davanti nel 98-99% dei frame in 4 sessioni su 6 e nell'86% e 81% nelle altre due (202359 e 221845); in 3 sessioni la mediana dell'angolo fra la normale del pannello e lo sguardo e' 8,0-9,0 gradi, nelle altre 43-60. Numeri e scelte in D33. Non e' il visore: come si sente il pannello in mano non e' provato.
- Aperto, non indagato: nella registrazione 20261202-222119 il lavoro dell'add-on (`w`) supera 100 ms in 23 frame (37 s in tutto) e tre frame durano 5,9, 9,4 e 11,4 s, tutti con il grilletto destro premuto e il pannello chiuso (pennellate); nella 192400 un frame da 8,7 s con il pannello aperto. Nessun errore, nessun tratto fallito. Il lavoro medio per frame resta 0,4-0,55 ms. Sospetto: pennellate o passo di annulla su una mesh molto densa dopo un Remesh; non verificato. Da indagare con il permesso dell'utente (mesh, vertici, voxel usato).

- 0.11.0 [test]: 189 test del nucleo e 77 con Blender 5.2.5 come modulo (prima 174 e 70): dati del bordo del pennello (colori per stato, niente quando la punta manca l'oggetto, non piu' un cerchio nello spazio), cache della mesh (non si costruisce senza maschera, lama o bordo; con il bordo si costruisce una volta e non si rinnova a tempo; si ricostruisce dopo i cambiamenti solo a pennello fermo, mai durante il tratto; maschera e lama tengono il rinnovo ogni 2 s), intestazione con il blocco a parte, pagine di utilita' a tutta larghezza, utilita' e pagina di lavoro separate, clic.
- 0.11.0 [fuori schermo]: pannelli disegnati con la GPU software (llvmpipe) e guardati come immagini (Sculpt, Edit, Object, Mask, Images, Modifiers, Settings con "Panel position"): intestazione con le tre icone in un blocco scuro, pagine a tutta larghezza, riga degli strumenti di Edit Mode con vertici, spigoli e facce. Bordo del pennello disegnato su un'ico-sfera con `tools/render_ring.py` (pronto, attivo, raggio grande e piccolo, lama armata e non): linea, alone e lato rosso della lama come previsto. Non e' il visore.
- 0.11.0 [headless] (Blender 5.2.5 come modulo, ico-sfera da 163.842 vertici): lettura della mesh per la cache a fine tratto 5,5 ms con i triangoli riusati e 37 ms con triangolazione nuova (D34). Il caricamento sulla GPU e il costo per frame del disegno non sono misurati.

## Non ancora provato
- 0.11.0 nel visore: tutto (`docs/PROVE.md`, punti B1-B8 e S1-S7): in particolare come si vede il bordo del pennello (spessore, colore, scatto a fine tratto, mesh dense, simmetria) e se le tre icone nell'intestazione si puntano bene.
- 0.10.0 nel visore: tutto (`docs/PROVE.md`, punti P1-P9): in particolare come si sente il pannello fisso al controller, la distanza di partenza di 55 cm, il retro, i tasti - e + e la pallina spenta a pannello aperto.
- 0.9.0 e 0.9.1 nel visore: tutto (`docs/PROVE.md`: punti 1-8 per la 0.9.0, 9-12 per la 0.9.1). Mai provati nel visore: l'indice della scena con la scena dell'utente, il comportamento dei file solo online di OneDrive su Windows vero, il limite dell'annulla.
- 0.8.0 nel visore: tutto (`docs/PROVE.md`); l'operatore dei tasti riceve `event.xr.action` solo nella sessione VR vera.
- 0.7.0 nel visore e su Windows: tutto (`docs/PROVE.md`), in particolare luoghi e dischi veri, tempo delle anteprime, immagini nel visore.
- 0.6.0 nel visore e nel Blender dell'utente: tutto (`docs/PROVE.md`). In particolare: passi di annulla dopo cambio di modalita' e nelle operazioni della Edit Mode (in background Blender non ha la cronologia), sovrimpressione della Edit Mode nel visore, prestazioni.
- 0.2.0 nel visore: tutta la navigazione, selezione, trascinamento, annulla/ripeti dai controller (`docs/PROVE.md`).
- Scene pesanti.

## Prossimi passi
1. Prove della 0.11.0 nel visore (`docs/PROVE.md`, punti B1-B8 e S1-S7), poi della 0.10.0 (P1-P9) e quelle ancora aperte della 0.9.1 (1-12), con gli fps prima e dopo in una scena con molti oggetti.
2. Quando le prove riescono l'utente dice "unisci": le pull request #3-#10 e la nuova (0.11.0) sono impilate una sopra l'altra e vanno unite in ordine; la nuova e' la cima della pila.
3. Tasti fisici del Frame: serve sapere quali corrispondono ad A e B (destro) e a X e Y (sinistro) per un binding SteamVR dedicato (D29).
4. Release: la crea l'utente con il workflow `release` dopo l'unione.

## Decisioni aperte (chiedere all'utente)
- Uso principale e tre differenze da Freebird.
- Nome definitivo.
- Conferma delle regole in `AGENTS.md`.
