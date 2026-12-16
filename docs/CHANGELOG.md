# Novita'

## 0.46.0
Richiesta del 2026-12-05 (20:57), dopo aver provato la 0.45.0: "forrei pero' che abbia un aspetto che non distrai, rendi le sfere piu' trasparenti e non ci devono essere nessuna linea intorno, magari rendi la sfera rossa o verde in base al fatto che aggiunge o toglie materiale ma non deve cambiare colore quando premo il grilletto".

- **Sfera del pennello piu' trasparente**: opacita' 0,06 per faccia (prima 0,16 quando pronta e 0,28 nel tratto).
- **Niente linee intorno**: tolti i tre cerchi; resta solo la palla.
- **Colore dato dal pennello**: **verde** se il pennello aggiunge, **rossa** se toglie, quasi bianca per i pennelli senza segno (Smooth, Grab, Snake Hook...); tenendo premuto Invert i due colori si scambiano (come l'anello sull'oggetto). **Non cambia piu' colore** con il grilletto, e nemmeno quando la sfera tocca o non tocca l'oggetto.
- **Cosa resta**: la linea di intersezione sull'oggetto (l'avevi chiesta; e' il bordo del cerchio dove la sfera lo taglia, con l'alone della forza). Quella linea continua a scurirsi un po' quando premi il grilletto (e' dalla 0.33.0): se vuoi che resti uguale anche lei, dimmelo.
- **Deform non e' cambiato**: li' i cerchi servono, perche' mostrano come ruota la mano, e il colore dice se dentro c'e' geometria. Se vuoi la stessa sfera discreta anche li' (con una piccola croce al centro per la rotazione), dimmelo.
- Non provato nel visore: quanto si vede (opacita' 0,06 e' una scelta mia: se e' ancora troppo o troppo poco, dimmi quale). Provato senza visore: nucleo (916 test, +2: colore per segno, mai per stato, scambio con Invert, nessuna linea intorno alla palla), Blender 5.2.5 (515 test: opacita' e colore del disegno) e il disegno fuori campo (`tools/render_ring.py`, `ring_float_ball.png`).

## 0.45.0
Richiesta del 2026-12-05 (20:27): "ogni singolo pennello sia come il deform, una sfera ad una certa distanza dal controller, l'intersezione tra sfera e oggetto ti dice quanto e' grande l'effetto, ci sara' sempre una linea a evidenziare l'intersezione, distanza si imposta nel pannello impostazioni".

- **Ogni pennello ha una sfera davanti al controller destro**, a una distanza fissa (di serie 30 cm, in scala con la navigazione). Prima la punta cercava la superficie lungo il raggio e restava li' per tutto il tratto; ora la punta e' sempre la sfera, anche in aria.
- **L'effetto e' l'intersezione sfera-oggetto**: se il centro della sfera e' sulla superficie l'impronta e' grande quanto il raggio; se la sfera affonda o si allontana l'impronta si restringe (raggio dell'impronta = radice di raggio al quadrato meno distanza del centro dalla superficie al quadrato), fino a niente quando la sfera non tocca. Anche col centro dentro l'oggetto agisce sul punto piu' vicino della superficie.
- **Linea di intersezione sempre visibile**: sull'oggetto vedi il bordo dove la sfera lo taglia (lo stesso anello di prima: verde per Add, rosso per Subtract, con l'alone della forza), e in aria vedi la sfera stessa come in Deform: tre cerchi e una palla trasparente, azzurra se tocca l'oggetto, grigia se no, verde mentre scolpisci.
- **Distanza**: Settings > nuova scheda **Brushes** > **Sphere distance**, con - e + a passi di 5 cm, da 10 a 80 cm. Si salva fra una sessione e l'altra. **Vale anche per Deform**: ho tolto il cursore Distance dalla pagina Deform (era un numero separato) e ora Deform legge lo stesso valore.
- **Il tratto**: se premi il grilletto con la sfera in aria il tratto parte lo stesso e comincia a lavorare appena la sfera arriva sull'oggetto; se esce, smette e riprende. I tocchi sono distanziati di un quarto dell'impronta (non piu' del raggio). Lo stabilizzatore ora ammorbidisce il centro della sfera.
- **Cosa non e' cambiato**: Shape, Knife, Metro e Place hanno ancora le loro distanze; il righello usa ancora il raggio fino alla superficie.
- **Dietro le quinte (Blender)**: nuovo calcolo del punto piu' vicino della superficie e della normale (0,5-0,7 ms a richiesta su mesh da 20.000 e 80.000 triangoli, misurato qui); con modificatori, Dyntopo o shape key usa `closest_point_on_mesh` sulla mesh valutata. Ogni tocco e' dato a Blender sul punto piu' vicino con il raggio dell'impronta e la vista messa lungo la normale (per far trovare a Blender proprio quel punto).
- **Non provato nel visore, e non provato nemmeno un tocco vero di Blender**: Blender senza finestra (come in questi test) non scolpisce, quindi il percorso reale (vista lungo la normale, raggio dell'impronta, normale, pennelli che trascinano come Grab e Snake Hook con impronta che cambia) l'ho provato solo con prove finte e con le misure del punto piu' vicino su mesh vere. Provato senza visore: nucleo (914 test, +23), Blender 5.2.5 (515 test, +16: punto piu' vicino contro `closest_point_on_mesh` su 250 punti casuali, triangolo piatto con piede/spigolo/angolo, uscita anticipata, oggetto mosso/ruotato/scalato, scala non uniforme, modificatori, mesh che cresce) e il disegno su schermo fuori campo (`tools/render_ring.py`, `ring_float_ball.png`).

## 0.44.0
Richiesta del 2026-12-05 (19:31): "forse sarebbe il caso di rendere l'azione del tasto contestuale, magari troviamo un modo per mostrare cosa fanno i tasti, un piccolo pannellino ancorato alla mano". Scelta fatta con te: **solo il pannellino** (le assegnazioni dei tasti restano quelle di Settings, uguali in tutte le modalita').

- **Pannellino dei tasti.** Guardando il controller destro (entro 30 gradi dallo sguardo, per un quarto di secondo) compare sopra di lui, rivolto verso di te, un pannellino con **tutti e sei i tasti** e quello che fanno adesso: Right A, Right B, Right stick, Left X, Left Y, Left stick. Resta finche' lo guardi (entro 45 gradi) e si nasconde mezzo secondo dopo che distogli lo sguardo. **Non si apre se il controller punta lontano da te** (mentre stai puntando verso la scena), cosi' non ti salta davanti mentre lavori: lo vedi quando giri il controller verso il viso (una volta aperto, resta finche' lo guardi).
- **Il testo segue il contesto**: il click dello stick destro dice cosa fara' il prossimo click ("Show gizmo (local)", poi "Gizmo: global", poi "Hide gizmo"; fuori da Object Mode "-"); il tasto del pannello dice "Pin panel" o "Unpin panel"; le azioni che servono solo in Sculpt (Stabilizer, Topology lens, Multires) mostrano "-" fuori da Sculpt; un tasto senza azione mostra "-". Il testo viene dalle assegnazioni di Settings, quindi se cambi un tasto cambia anche il pannellino.
- **Settings > Display**: nuovo interruttore **Button hints at the right controller** (acceso di serie).
- Il pannellino sta sul controller destro e mostra anche i tasti del sinistro: sul sinistro c'e' gia' il pannello principale, che si apre quando guardi il polso.
- **Non fatto**: tasti che fanno cose diverse per modalita' (Object/Sculpt/Edit): hai scelto di non farlo ora.
- Non provato nel visore. Provato senza visore: nucleo (891 test, +17: descrizione contestuale di ogni azione in ogni modalita', righe nell'ordine e con le assegnazioni correnti, posizione sopra la mano e rivolta verso la testa, comparsa dopo lo sguardo e non prima, nascosto se il controller punta lontano o se guardi altrove o se perdi la mano, interruttore di Settings e salvataggio, testo che segue il gizmo, il modo e il blocco del pannello), Blender 5.2.5 (499 test, +3: il pannellino fa parte del passaggio di disegno, senza profondita', e niente se non c'e') e un disegno su schermo fuori campo del pannellino (`tools/render_panel.py`, `hints.png`). **Non provato: il visore: se compare nei momenti giusti (angolo di 30 gradi, quarto di secondo, regola del controller che punta lontano, che e' un'ipotesi), se si legge (testo da 11 mm, pannellino di circa 17 x 10 cm sopra il controller a 7 cm), se disturba o si sovrappone al raggio, e il comportamento con il pannello principale aperto.**

## 0.43.0
Richiesta del 2026-12-05 (19:31): "la cosa che non mi convince è che il gizmo non segue l'oggetto, facciamo che adesso la deformazione è locale e il gizmo segue l'oggetto, se hai qualche idea per fare la divisione tra locale e globale falla".

- **Il gizmo segue l'oggetto.** Prima restava dov'era partito: spostavi l'oggetto con la freccia e il gizmo rimaneva indietro. Ora il centro del gizmo e le sue direzioni si ricalcolano a ogni fotogramma, anche durante la presa: spostando, ruotando o scalando, il gizmo sta sempre sull'oggetto e gira con lui.
- **Locale di serie.** Le frecce, gli anelli e i cubetti usano gli assi **dell'oggetto** (come l'orientamento Local di Blender): una freccia sposta lungo l'asse X dell'oggetto, un anello ruota attorno al suo Z, un cubetto scala quel suo asse. Con piu' oggetti selezionati il gizmo sta al centro delle origini e prende gli assi dell'**oggetto attivo** di Blender (quello cliccato per ultimo); se l'attivo non e' fra i selezionati, il primo.
- **Globale come alternativa.** Il click dello stick destro ora gira fra tre stati: **locale, globale, spento** (si parte da spento: primo click = locale). Nella scheda Transform c'e' una riga **Gizmo** con due interruttori, **Local** e **Global**: toccare quello acceso spegne il gizmo, toccare l'altro cambia. In Globale gli assi sono quelli del mondo, come nella 0.41.0. Una scala in Globale su un oggetto girato agisce sul suo asse proprio piu' vicino (non si puo' deformare in obliquo senza storcerlo, come in Blender).
- Invariati: puntamento col controller e priorita' sul puntatore (0.42.0), un solo passo di annullamento per presa, genitori prima dei figli, annulla durante la presa, comportamento fuori da Object Mode.
- **Non ancora fatto** (richiesta di oggi, in discussione): l'azione dei tasti contestuale e un pannellino ancorato alla mano che mostra cosa fanno i tasti.
- Non provato nel visore. Provato senza visore: nucleo (874 test, +9: assi locali e globali, assi dell'oggetto attivo di un gruppo, scelta della maniglia in locale e in globale con lo stesso raggio, spostamento lungo l'asse locale di un oggetto girato, scala locale di un oggetto girato, gizmo che segue durante e dopo la presa, gizmo che gira con l'oggetto, linee del gizmo negli assi dati, giro locale/globale/spento, interruttori nel pannello) e Blender 5.2.5 (496 test, +3: oggetto attivo, convenzione del quaternione della posa verificata sugli assi reali di un oggetto girato). **Non provato: il visore, se il gizmo che gira con l'oggetto durante la rotazione e' leggibile, se Locale di serie e' la scelta giusta, e il comportamento con piu' oggetti selezionati.**

## 0.42.0
Richiesta del 2026-12-05 (19:14): "fai in modo che il gizmo si posso comandare puntando il controller alle sue parti, se c'è quel gizmo attivo ha la priorità su altri comandio che usano il puntatore".

- **Il gizmo si comanda col raggio del controller.** Prima serviva avvicinare la mano a una maniglia (4 cm); ora basta **puntarla**, da qualsiasi distanza: la maniglia attraversata (o sfiorata, entro circa 4,5 cm dal raggio) si schiarisce e senti un piccolo impulso. Grilletto e muovi il controller, senza muovere il corpo.
  - **Freccia (Move)**: l'oggetto va dove il raggio passa piu' vicino al suo asse; resta solo su quell'asse.
  - **Anello (Rotate)**: il raggio incontra il piano dell'anello e l'oggetto ruota dell'angolo che quel punto spazza attorno al centro (anche oltre mezzo giro, con l'etichetta dei gradi). La linea gialla va dal centro al punto del piano. **Se guardi l'anello di taglio (raggio quasi parallelo al suo piano) l'oggetto resta fermo** invece di saltare: spostati o inclina il controller verso il piano.
  - **Cubetto (Scale)**: scala l'asse seguendo dove il raggio passa piu' vicino all'asse. **Cubetto centrale**: scala tutto; mano su = piu' grande, mano giu' = piu' piccolo (il movimento verso l'alto del controller, misurato su un piano davanti a te).
  - Se il raggio e' quasi parallelo all'asse di una freccia o di un cubetto (meno di circa 11 gradi) la posizione sull'asse non e' affidabile: l'oggetto resta fermo finche' non lo punti di traverso.
- **Priorita' sul puntatore.** Con il gizmo acceso: (1) lo strumento sta prima di tutti gli altri strumenti del puntatore (seleziona, deseleziona, forme, lame...), quindi il grilletto su una maniglia va al gizmo; (2) mentre una maniglia e' sotto il raggio, o in presa, il bordo dell'oggetto che c'e' dietro non si accende; (3) con il raggio **sul pannello** vince il pannello (le maniglie non si accendono e il grilletto preme il pulsante). Un grilletto lontano dalle maniglie passa agli altri strumenti come prima.
- Annulla durante la presa, un solo passo di annullamento per presa, genitori prima dei figli, interruttore e click dello stick destro: invariati.
- Non provato nel visore. Provato senza visore: nucleo (865 test, +13: raggio contro punto, segmento e anello, parametro lungo l'asse, intersezione con il piano, scelta della maniglia da lontano e da vicino, tolleranza, anello visto di taglio, trascinata di ogni tipo con raggi veri, priorita' sul pannello e sull'oggetto dietro, ordine degli strumenti) e Blender 5.2.5 (493 test, invariati). **Non provato: il visore, se 4,5 cm di tolleranza del raggio sono comodi a distanza (a 3 m sono circa un grado), la scelta fra maniglie sovrapposte lungo il raggio (vince la piu' vicina al raggio, a parita' quella elencata prima), il comportamento con l'anello di taglio, se il punto sul piano dell'anello segue bene la mano, se la scala col cubetto centrale e' troppo sensibile.**

## 0.41.0
Richiesta del 2026-12-05 (18:41): "nel panel object, nel pulsante add, aggiungi un altro pulsante che permette di aggiungere quell'oggetto al centro del mondo. poi l'orientamento della cam quando inizia la sessione fai in modo che guardi il centro del mondo. poi facciamo che quando si preme l'analogico destro compare un gizmo al centro dell'oggetto con tutti i comandi di trasformazione. mantieni lo stile di blender".

- **Add at world origin.** Nella scheda Add Mesh, scelta una forma, c'e' un pulsante **Add at world origin** sotto Add / Subtract: aggiunge la forma scelta in (0, 0, 0), dritta sugli assi del mondo, con la dimensione che ha ora il raggio del pennello (la stessa del grilletto: la regola lo stick destro su/giu' finche' la forma e' scelta). Aggiunge sempre, anche se Subtract e' acceso. Un passo di annullamento.
- **La vista di partenza guarda il centro del mondo.** La posizione la sceglieva gia' la 0.40.0, ma la *direzione* in cui guardavi dipendeva dallo spazio di riferimento del visore. Ora, dopo 0,3 secondi dall'avvio, il componente legge dove punta la testa (solo la direzione orizzontale; verticale e inclinazione restano tue) e gira la posa di base di Blender di quanto serve perché la testa guardi verso +Y, cioe' verso l'origine. Fino a tre correzioni, ognuna dopo 0,3 secondi per lasciare tempo alla posa di aggiornarsi, ferme appena l'errore e' sotto i 2 gradi. Non corregge se guardi dritto in su o in giu', e si ferma se afferri il mondo. **Se una correzione peggiora l'errore, la annulla e lascia la direzione di prima**. Anche "Go to the world origin" e il click dello stick sinistro ti rigirano verso il centro.
- **Gizmo di trasformazione (click dello stick destro).** In Object Mode, con qualcosa di selezionato, il click dello stick destro mostra o nasconde un gizmo al centro della selezione (la media delle origini), con i colori degli assi del tema di Blender: tre **frecce con la punta a cono** (Move lungo un asse), tre **anelli** (Rotate attorno a un asse), tre **cubetti** in cima ai bracci (Scale lungo un asse) e un **cubetto bianco al centro** (Scale uniforme). Avvicini la mano destra a una maniglia: si schiarisce e senti un piccolo impulso. Grilletto e trascini: la freccia sposta lungo il suo asse; l'anello ruota dell'angolo che la mano spazza attorno al centro (anche oltre mezzo giro, con l'etichetta dei gradi); il cubetto scala quell'asse, il centrale scala tutto. Durante la presa resta visibile solo la maniglia in uso (piu' una linea gialla dal centro alla mano per anelli e cubetti). Assi del mondo (Global). Un passo di annullamento per presa, come per il Transform del pannello. Un grilletto lontano dalle maniglie passa agli altri strumenti (seleziona, deseleziona).
- **Nel pannello**: nella scheda Transform c'e' l'interruttore **Gizmo (right stick)**, uguale al click dello stick. Scegliere Move/Rotate/Scale/Origin o una forma spegne il gizmo (usano lo stesso grilletto); accendere il gizmo spegne quelli.
- **Il click dello stick destro cambia compito.** Di serie era "Reset view": ora e' la nuova azione **Transform gizmo**, che si puo' assegnare a qualsiasi tasto in Settings. Se avevi ancora l'assegnazione di serie ("Reset view" sul destro) te la cambio **una sola volta** in gizmo (un segno `gizmo_key` nelle preferenze); se l'avevi scelta tu dopo, non la tocco. "Reset view" resta sul click dello stick sinistro. Fuori da Object Mode il click non fa niente.
- **Genitori prima dei figli** (la regola della 0.40.0) vale anche per il gizmo.
- Non provato nel visore. Provato senza visore: nucleo (852 test, +50: pulsante Add at world origin con le sue regole, la correzione di direzione con una testa finta che parte girata in tutti i versi, con ritardo della posa, con correzione che peggiora, con presa del mondo, con sguardo in basso; maniglie e zone di presa, angolo spazzato oltre mezzo giro, trascinata di ogni tipo con un solo annulla, genitori prima dei figli, interruttore, migrazione dell'assegnazione, linee del gizmo) e Blender 5.2.5 (493 test, +2: forma aggiunta in (0,0,0) dritta, colori degli assi del tema). **Non provato: il visore, il segno della rotazione di base (positivo = antiorario secondo il codice di Blender; se fosse al contrario la correzione peggiora e si annulla da sola, quindi non avresti la direzione corretta), che la posa si aggiorni entro 0,3 secondi, la comodita' delle zone di presa (4 cm) e della grandezza del gizmo (18 cm), e se le linee a 3 pixel si leggono nel visore.**

## 0.40.0
Richiesta del 2026-12-05 (17:50 e 17:55): ripensare le origini degli oggetti, come far comparire gli oggetti al centro della scena e far partire la sessione davanti al centro del mondo con la scala giusta ("partenza sempre origine del mondo, sara' il centro del nostro lavoro, scala 1:1").

- **La sessione parte sempre davanti all'origine del mondo, scala 1:1.** All'avvio il componente imposta la posa di base di Blender (`base_pose_type` = Personalizzata, posizione, angolo 0, `base_scale` = 1): gli occhi stanno a 80 cm dall'origine, sul lato -Y, e 50 cm sopra, e guardi verso +Y; l'origine ti sta davanti, un po' sotto la linea degli occhi, con la griglia del pavimento a quella distanza. Prima Blender usava la camera della scena (e non sapeva nulla dell'origine). A fine sessione le impostazioni VR di Blender tornano come erano.
- **Settings > Start view** (nuova card): **Distance** (da 20 cm a 3 m, passi da 10 cm, di serie 80) e **Height** (da -1 a +2 m, di serie 50) con - e +; cambiando un valore la vista si ricolloca subito. Il pulsante **Go to the world origin** ci riporta; il click dello stick, che gia' tornava al punto di partenza (azione "Reset view"), ora torna anche a questa vista. I due numeri restano salvati.
- **Transform > Origin** (quarto modo accanto a Move, Rotate e Scale, con l'icona del cursore di Blender): premi il grilletto destro e l'**origine** degli oggetti selezionati va dove sta la mano; la geometria non si muove. Compaiono tre trattini colorati (X rosso, Y verde, Z blu) su ogni origine (al massimo 8) e uno piu' piccolo sulla mano. Un solo passo di annullamento. Funziona su mesh con dati non condivisi e senza shape key, in Object Mode: altrimenti dice "Only single-user meshes in Object Mode" e non cambia niente.
- **Object > Origin** (nuova card): **To Geometry** mette l'origine di ogni oggetto selezionato al centro del suo riquadro (come Blender con "Origin to Geometry", centro del riquadro); **To World Origin** sposta gli oggetti selezionati *come gruppo* in modo che la media delle loro origini finisca sull'origine del mondo (la forma del gruppo resta, rotazioni e scale non cambiano). Un passo di annullamento ciascuno.
- **Genitori prima dei figli.** Trascinare con il Transform, o scrivere le pose di piu' oggetti, ora scrive prima i genitori e poi i figli: prima, se un figlio e il suo genitore erano selezionati insieme e il figlio veniva scritto per primo, finiva spostato due volte.
- Non provato nel visore. Provato senza visore: nucleo (802 test, +27: valori e limiti della vista di partenza, salvataggio, posa di base impostata una volta e di nuovo col click dello stick, card e pulsanti, origine alla mano e riquadro, gruppo sull'origine, ordine genitori-figli con una prova che fallisce se l'ordine si inverte) e Blender 5.2.5 (491 test, +13: in Blender vero scrivere il figlio prima del genitore lo sposta due volte e con i comandi no; origine spostata senza muovere la geometria, rotazione e scala mantenute, figli fermi, mesh condivise o con shape key rifiutate, impostazioni di base impostate e ripristinate). **Non provato: il visore, che Blender metta davvero gli occhi alla posizione di base all'avvio e che il Frame usi uno spazio di riferimento "locale"** (se usasse il pavimento, la quota degli occhi si sommerebbe: l'origine sarebbe piu' in basso), che il cambio della posa di base mentre la sessione gira valga subito, e che la vista di partenza (80 cm, 50 cm sotto gli occhi) sia comoda.

## 0.39.0
Richiesta del 2026-12-05 (17:31): liberare gli analogici e muoversi nella scena solo con il Grab.

- **Analogici liberi dalla navigazione.** Tolti il **volo** con lo stick sinistro e il **giro a scatti di 30 gradi** con lo stick destro; tolta anche la preferenza "Fly Speed". Gli assi degli stick non muovono piu' la scena. Restano il click dello stick (torna al punto di partenza) e due usi che non sono navigazione: stick destro su/giu' = raggio del pennello / dimensione della forma / della sfera di Deform, e stick su/giu' della mano che trascina un oggetto con il grilletto = lo avvicina o lo allontana.
- **Grip nel vuoto = muovere la scena** (gia' cosi': vicino a un oggetto il grip lo prende, lontano afferra il mondo). Con la mano destra, ora, **anche la rotazione del controller gira la scena**: la scena si comporta come un oggetto tenuto in mano. Se visto dall'alto giri il controller in senso antiorario la scena gira in senso antiorario, cioe' **la camera si muove in senso orario** attorno al centro; se lo giri in senso orario, il contrario. Conta solo la rotazione attorno alla verticale (girarsi a destra e a sinistra); inclinare il polso non fa nulla.
- **Il centro della rotazione**: l'**oggetto selezionato** (il centro del gruppo se sono piu' d'uno; in Sculpt o Edit senza selezione, l'oggetto su cui lavori) oppure, senza niente, l'**origine del mondo**. Si prende quando premi il grip. Una **croce gialla** (tre trattini da 8 cm di mondo) segna il centro mentre tieni il mondo con la sola mano destra.
- Movimento e rotazione insieme: la mano trascina la scena come prima (con "Grab Boost") e la rotazione gira la scena attorno al centro nello stesso momento. La mano sinistra sposta soltanto; con due mani sposti, ruoti e (con "Scale World") scali come prima, senza guardare i polsi.
- Non provato nel visore. Provato senza visore: nucleo (775 test, +15: segno e verso della rotazione, centro sull'oggetto selezionato e sull'origine, ogni piccolo giro somma, mano ferma senza deriva, spostare e girare insieme, inclinare non gira, sinistra solo sposta, due mani come prima, analogici inerti, centro preso alla pressione, croce gialla; tolti 5 test dei vecchi analogici) e Blender 5.2.5 (478 test). **Non provato: il visore, che la rotazione di presa del controller venga letta nello spazio del mondo con la navigazione applicata** (la documentazione di Blender dice "world space", non l'ho verificato con una scena ruotata), che il gesto sia comodo, e se la rotazione involontaria del polso dà fastidio mentre trascini la scena.

## 0.38.0
Richiesta 4 della lista del 2026-12-05: un comando per spostare, ruotare e scalare l'oggetto selezionato.

- **Scheda Transform** nella pagina Object (sotto Add Mesh): tre icone prese da Blender, **Move**, **Rotate**, **Scale**, e sotto una riga **Free / X / Y / Z**. Premi un'icona per sceglierla (di nuovo per lasciarla); sceglierla toglie la forma di Add Mesh e viceversa, e uscire dalla modalita' Object la lascia. Sotto, un suggerimento per il modo scelto e, mentre trascini, il valore in vivo ("Move 12.3 cm", "Rotate 35 deg", "Scale x1.40").
- **Si usa con la mano destra e il grilletto.** Se punti un oggetto non selezionato, premendo il grilletto lo selezioni (come il Grab), poi lavori su di lui; se punti il vuoto lavori sulla selezione; se non c'e' niente di selezionato lo dice ("Select an object first"). Con piu' oggetti selezionati si muovono, girano e scalano insieme attorno al loro centro.
- **Move**: l'oggetto segue la mano. Con un asse (X/Y/Z del mondo) segue solo la parte del movimento lungo quell'asse. **Rotate**: l'oggetto gira come gira la mano attorno al suo centro; con un asse resta solo la rotazione attorno a quell'asse (la parte di torsione della rotazione della mano, senza il resto). **Scale**: allontani la mano dal centro dell'oggetto e cresce, l'avvicini e rimpicciolisce (di quanto la mano si sposta lungo la retta centro-mano, in rapporto alla distanza di partenza; minimo x0,05). Con un asse scala solo quell'asse (l'asse locale dell'oggetto piu' vicino a quello del mondo; con piu' oggetti anche le distanze tra loro lungo quell'asse).
- **Il trasformatore si vede**: tre assi nei colori di Blender (rosso, verde, blu) incrociati al centro della selezione, lunghi come 15 cm di mondo; con un asse scelto quello e' pieno e lungo il doppio e gli altri tenui; mentre trascini una corda gialla va dal centro alla mano.
- **Un solo passo di annullamento** per trascinata, come il Grab (un solo comando al rilascio; non provato con il Ctrl-Z della finestra di Blender, solo con i test). Se non hai mosso nulla non si registra niente. Se usi l'annulla del pannello, cambi modalita' o scegli un'altra cosa a meta' trascinata, tutto torna com'era.
- Non provato nel visore. Provato senza visore: nucleo (760 test, +42: la matematica di spostamento, rotazione con torsione, scala libera e a un asse; le linee del trasformatore; lo strumento (selezionare, muovere, ruotare, scalare, annullare, un oggetto e un gruppo); la scheda e le sue scelte) e Blender 5.2.5 (478 test, +1: le tre icone si trovano tra i file di Blender). Immagine del pannello con `tools/render_panel.py` (scena nuova `xform`) guardata. **Non provato: il visore, che il trasformatore si legga bene in VR, che le sensazioni di Rotate e di Scale siano quelle giuste.** I tre assi e la corda passano dalle stesse linee degli altri disegni (nessun programma grafico nuovo): non ne ho una immagine.

## 0.37.0
Correzioni dalle tue prove del 2026-12-05 sulle 0.33.0 e 0.34.0, e la checklist.

- **Alone = forza.** Il raggio dell'alone e' la forza per il raggio dell'anello: con forza 1 il colore riempie tutto il cerchio fino all'anello (bordo morbido nel 30% esterno), con 0,5 arriva a meta' raggio, con 0,15 e' un punto. Prima la forza cambiava solo l'opacita' e l'alone arrivava sempre al bordo. Le copie dell'anello sul lato specchiato seguono la stessa regola, piu' tenui.
- **L'anello non sparisce piu' sotto la geometria mentre scolpisci.** Causa (dedotta dal codice, e riprodotta con una superficie alzata a mano nel disegno di prova, non con un tratto vero in Blender): durante il tratto la mesh su cui e' disegnato l'anello non si ricostruisce (costerebbe troppo), quindi con un pennello che aggiunge materiale la superficie vera sale sopra l'anello e lo nasconde. Ora, con il pennello premuto, l'anello e' disegnato una seconda volta senza controllo di profondita': attraverso la geometria si vede solo la linea, piu' tenue (60%), senza l'alone. Finito il tratto la mesh si ricostruisce e l'anello torna normale. Solo con il pennello premuto: il costo in piu' e' un secondo passaggio degli anelli attivi.
- **Piani della simmetria: due interruttori** in Settings > Display, al posto di uno: **Show mirror axes** (i tre piani e i tre assi, sempre, tenui; spento di serie) e **Light up the plane of an active symmetry** (l'alone del piano di ogni simmetria accesa; acceso di serie). Con tutti e due: piani tenui e quelli accesi evidenziati (come nella 0.34.0); solo assi: tre piani tenui uguali; solo alone: compaiono solo i piani delle simmetrie accese; tutti e due spenti: niente. Chi aveva acceso "Mirror planes" li trova tutti e due accesi.
- **Checklist** in `docs/CHECKLIST.md`: le sette richieste con lo stato di ognuna, le tue correzioni, cosa aspetta una tua risposta o prova.
- Non provato nel visore. Provato senza visore: nucleo (718 test, +8: piani con le due opzioni, interruttori in Settings con salvataggio, migrazione della vecchia impostazione, la vista che porta i due flag) e Blender 5.2.5 (477 test, +10, 32 sullo schermo; con il programma grafico software di Mesa: alone largo quanto la forza, a forza piena arriva all'anello e a mezza forza no, anello nascosto da geometria cresciuta se non premi e visibile ma piu' tenue se premi, senza alone; piani: solo alone senza il piano non acceso, solo assi tre piani uguali, niente se spenti). Immagini di `tools/render_ring.py` (casi nuovi: forza 0,5 e anello sepolto) e `tools/render_mirror.py` (assi, alone, nessuno) e del pannello guardate. **Non provato: il visore, la GPU e il Vulkan del PC.** Il programma grafico dell'anello ha un valore in piu' (Xray): costanti di spinta 168 byte (erano 164; sopra i 128 garantiti da Vulkan, nota di D42).

## 0.36.0
Quarta delle sette cose chieste il 2026-12-05: le forme come icone, ancorate al controller, con Add e Subtract.

- **Icone, non nomi.** Nel pannello Object la scheda "Add Mesh" e' una riga di 8 icone: cubo, sfera UV, ico-sfera, cilindro, cono, toro, piano, scimmia. Le icone sono disegnate dal codice a partire dalle mesh stesse (vista fissa di tre quarti, ombreggiate): Blender non ne ha per ico-sfera e scimmia, e cosi' sono tutte dello stesso stile.
- **Premi una forma e resta in mano.** La forma si evidenzia, compare il riquadro **Add / Subtract** (predefinito Add) e un **fantasma semitrasparente** si ancora alla mano destra, davanti a lei (30 cm), e ruota con il polso. **Verde = Add, rosso = Subtract.** Riprema la stessa forma per lasciarla; cambiando modo (Sculpt, Edit) la forma si lascia da sola.
- **Dimensione**: quella del pennello (stick destro, come in scultura): il diametro del fantasma e' il doppio del raggio.
- **Grilletto destro = una forma.** Con **Add** mette la forma dove sta il fantasma (stessa posizione, rotazione e dimensione) e la lascia selezionata. Con **Subtract** toglie la forma a **ogni oggetto mesh visibile che interseca** (al massimo 8): un Boolean Difference (solver Manifold) per oggetto, applicato subito, tutto in un solo passo di annullamento. Tenere premuto non ne mette altre; dopo il posizionamento il fantasma lampeggia per un quarto di secondo e il controller vibra (breve se non e' andata).
- Subtract rifiuta con un messaggio nel pannello: nessun oggetto intersecato, piano (non e' un solido), mesh non chiusa, mesh condivisa con un altro oggetto, shape key, multires o dyntopo accesi, troppe facce, risultato vuoto (la forma inghiotte l'oggetto: l'oggetto resta com'e').
- Tolti i vecchi tasti che mettevano la forma 30 cm davanti alla testa: li sostituisce questo.
- Sotto il cofano: `core/place_tool.py` (fantasma, grilletto, lampo), `blender/place_ops.py` (Add con gli operatori di Blender e la rotazione; Subtract con la stessa valutazione del Bool - e gli stessi controlli di `boolean_ops`), `primitive_mesh.py` (mesh con bmesh, nella stessa scatola unitaria delle primitive di Blender: confrontata nei test), `place_ghost.py` (triangoli traslucidi ombreggiati, nello stesso passaggio dei piani e dei coltelli), `prim_icons.py` (icone), pannello e `menu_actions` (`prim:` e `primsign:`).
- Non provato nel visore. Provato senza visore: nucleo (`test_place_tool.py`: 21: otto icone in una riga senza nomi, scelta e riquadro Add/Subtract, cambio di forma che tiene il segno, ripremere lascia la forma, nota dell'ultimo tentativo, uscire da Object lascia la forma, fantasma sulla mano destra davanti a lei, tre assi perpendicolari che girano con la mano, niente fantasma senza forma o fuori da Object, lo stick ridimensiona, il grilletto posiziona con tipo, segno, centro, assi e dimensione, Subtract va alla scena come Subtract, una pressione = una forma, un fallimento dice perche' e non entra nel registro dell'annullamento, il lampo, il grilletto non passa oltre) e con Blender 5.2.5 (`test_place.py`: 20: mesh di ogni forma nella stessa scatola di Blender, Add con posizione, dimensione e rotazione, rifiuti, Subtract su oggetto mosso, ruotato e in scala, su piu' oggetti, con forma tonda, dove non c'e' niente, piano, forma che inghiotte l'oggetto, mesh aperta o condivisa, niente resti, oggetti nascosti; `test_place_draw.py`: 16: icone, fantasma verde e rosso, trasparenza e lampo, ombreggiatura, e 3 sullo schermo) e sullo schermo con il programma grafico software di Mesa (fantasma verde/rosso, lampo piu' forte, ogni forma disegna qualcosa; immagini di `tools/render_place.py` e `tools/render_panel.py` guardate). **Non provato: il visore, la GPU e il Vulkan del PC, e il passo di annullamento** (in background `steps.push` non gira: la parte con la finestra vera non e' vista).

## 0.35.0
Terza delle sette cose chieste il 2026-12-05: vedere dove agisce il pennello sul lato specchiato.

- Con la simmetria accesa (X, Y o Z dal pannello) l'anello del pennello compare **anche sul lato specchiato**: una copia per ogni combinazione di assi accesi (1 asse = 1 copia, 2 = 3, 3 = 7). Ha lo stesso colore (verde, rosso, bianco), lo stesso raggio e la stessa posizione rispetto al piano, riflessa; e' piu' tenue dell'originale (linea al 60%, alone al 50%), cosi' si capisce quale e' sotto la penna.
- Non serve l'interruttore dei piani: i due sono indipendenti.
- Il punto e' **riflesso rispetto all'origine e agli assi dell'oggetto** (gli stessi dei piani), non proiettato sulla superficie: l'anello e' la sfera del pennello che taglia la mesh, quindi se la mesh non e' simmetrica la copia si vede dove la sfera riflessa la taglia davvero (e l'alone al centro non c'e' se la superficie non passa li').
- Una copia sul piano (a meno di 1 mm dall'originale) non si disegna.
- Limiti per non pesare sul visore: al massimo **8 anelli** in tutto (gli originali hanno la precedenza), e le copie **solo sotto i 300.000 vertici** (ogni anello e' un passaggio sulla mesh: sopra quella soglia resta solo l'anello vero).
- Sotto il cofano: `core/mirror_rings.py` (riflessione e copie), `ring_spec.mirrored` (la copia e' segnata con il segno meno nell'alfa del colore, dove viaggia la forza: il programma dell'anello lo legge e la fa piu' tenue; nessuna uniforme nuova), `Session.mirror_view` (calcola la simmetria una volta per immagine, solo se serve), `surface.draw` (limiti).
- Non provato nel visore. Provato senza visore: nucleo (`test_mirror_rings.py`: 12: riflessione sui tre assi e con assi ruotati e origine spostata, due volte = punto di partenza, 1/3/7 posti, copia con stesso raggio, stato e tinta, niente copia sul piano, due assi e due mani, copie dopo gli originali, la simmetria nel `view` anche con l'interruttore dei piani spento) e con Blender 5.2.5 (`test_surface_ring.py`: +3: copie disegnate dopo l'originale con l'alfa segnato, mesh pesante solo l'originale, tetto di 8 anelli) e sullo schermo con il programma grafico software di Mesa (`test_ring_gpu.py`: +1: la copia compare dall'altra parte, l'originale no, ed e' piu' tenue; due immagini di `tools/render_ring.py` guardate). Non provato: il visore, la GPU e il Vulkan del PC, **e che Blender scolpisca davvero dove disegno la copia** (il tratto vero non gira in background).

## 0.34.0
Seconda delle sette cose chieste il 2026-12-05: vedere i piani usati dalla simmetria.

- Nuovo interruttore **Mirror planes (X red, Y green, Z blue)** in Settings > Display (spento di serie, si ricorda). Acceso, con un oggetto in Sculpt Mode o in Edit Mode compaiono sull'origine dell'oggetto **tre piani e tre assi**: X rosso, Y verde, Z blu, presi dai colori degli assi del tema di Blender (se il tema non li ha: i valori di fabbrica #FF3352, #8BDC00, #2890FF).
- Gli assi sono quelli **dell'oggetto** (ruotano con lui; la scala non li deforma), non quelli del mondo, perche' la simmetria di Blender usa gli assi locali.
- Il piano di un asse e' quello perpendicolare a quell'asse (il piano della simmetria X e' quello che taglia l'oggetto a meta' da sinistra a destra, il piano YZ): lastra traslucida con il bordo sfumato come quella delle lame, piu un **bordo netto** quadrato e la **linea dell'asse**. Con la simmetria **accesa su quell'asse** la lastra e il bordo sono piu' forti (lastra 30% contro 7%, bordo 85% contro 20%); con la simmetria spenta restano deboli, cosi' vedi dove sarebbero.
- La lastra e' nascosta dalla mesh dove passa dentro (si vede dove taglia l'oggetto); gli assi e i bordi si vedono sempre.
- Grandezza: 0,75 volte la dimensione maggiore dell'oggetto (almeno 12 cm), uguale per i tre piani.
- Sotto il cofano: `core/mirror_planes.py` (geometria, alfa, colori), `blender/mirror_frame.py` (origine, assi, grandezza e simmetria dell'oggetto), `theme.axis_colors()`; la lastra si disegna in `blade_draw`, le linee con le altre; `tools/render_mirror.py` per le immagini.
- Non provato nel visore. Provato senza visore: nucleo (`test_mirror_planes.py`: 12: piani perpendicolari all'asse e centrati sull'origine con la rotazione, bordo che sfuma, piu' forte se acceso, colori, assi lunghi un poco piu' dei piani, bordo sul piano giusto, grandezza, righe che entrano nell'overlay, interruttore in Settings salvato, niente piani senza oggetto, preferenza che sopravvive e valori strani ignorati) e con Blender 5.2.5 (`test_mirror_frame.py`: 6: niente senza oggetto, origine/assi/grandezza/simmetria, assi dell'oggetto ruotato e scalato, anche in Edit Mode, colori del tema, lastre in tre gruppi di triangoli) e sullo schermo con il programma grafico software di Mesa (`test_mirror_gpu.py`: 4, con `VRM_GPU_TESTS=1`: ogni piano tinge la scena col suo colore, piu' forte se acceso, assi nei loro colori, niente agli angoli; quattro immagini di `tools/render_mirror.py` guardate). Non provato: il visore, la GPU e il Vulkan del PC.

## 0.33.0
Prima delle sette cose chieste il 2026-12-05: l'anello del pennello dice che cosa sta per fare.

- L'anello e' **verde** se il pennello aggiunge materiale e **rosso** se ne toglie. Con **Invert (hold)** o il cambio di direzione i due colori si scambiano (Draw che scava e' rosso). Durante il tratto il colore e' piu' vivo (prima l'anello diventava rosso quando scolpivi: ora rosso vuol dire solo "toglie").
- Pennelli con direzione: Blob, Clay, Clay Strips, Crease, Draw, Draw Sharp, Inflate/Deflate, Layer (verde con Add o Inflate, rosso con Subtract o Deflate: Crease Sharp parte rosso perche' incide). Gli altri (Smooth, Grab, Pinch/Magnify, Mask, Paint e il resto) hanno l'anello bianco, azzurro con Invert, come prima.
- **Alone al centro**: un disco morbido dentro l'anello, dello stesso colore, che si accende con la forza del pennello (forza 1 = luminoso, forza bassa = appena visibile, mai del tutto spento). Cambiando la forza dal pannello l'alone cambia subito.
- **Programma grafico a parte**: l'anello ora e' disegnato da un suo programma (`ring_shader.py`) e non piu' da quello della maschera e del piano di taglio, che torna com'era prima dell'anello (e piu' piccolo: niente piu' centro, colore e raggio dell'anello). Se il programma dell'anello non si compila l'anello manca, ma maschera e piano di taglio restano.
- Sotto il cofano: `core/ring_spec.py` (palette e alone), `blender/brush_look.py` (segno e forza dal pennello di Blender), `BlenderScene.brush_look()`; l'alone viaggia nel canale alfa del colore dell'anello.
- Non provato nel visore. Il programma dell'anello **si compila e disegna** sul programma grafico software di Mesa (llvmpipe, Blender 5.2.5, con `xvfb-run`): 11 immagini guardate (`tools/render_ring.py`, con nuovi casi verde, verde debole, rosso, rosso nel tratto, verde largo) e 5 prove sullo schermo (`test_ring_gpu.py`, con `VRM_GPU_TESTS=1`: i due programmi si compilano, l'interno e' verde se aggiunge e rosso se toglie, l'alone cresce con la forza e sta al centro, fuori dall'anello non cambia niente). Non e' la GPU ne' il Vulkan del tuo PC: li' non compilato. Maschera e piano di taglio: le immagini sono quasi uguali a quelle di prima (al massimo 3 su 255 su 13 pixel nella sola lama; con anello bianco c'e' ora un alone appena visibile al centro, al massimo 6 su 255). Provato anche senza visore: nucleo (`test_ring_spec.py`: 9: palette, scambio con Invert, alone che segue la forza e non sparisce, anello con colore e alone nel `view`) e con Blender 5.2.5 (`test_brush_look.py`: 7 con i pennelli veri: segno di Draw, Inflate/Deflate, Crease Sharp, Clay Strips, neutri per Smooth, Grab e Pinch/Magnify, forza dal pennello; `test_surface_ring.py`: 8 con la GPU simulata: anello disegnato dal suo programma con colore, centro e alone, due mani, margine di profondita' del tratto, niente anello senza il programma, nessuna uniforme dell'anello nel programma della maschera).

## 0.32.0
Settima e ultima idea della ricerca sui software simili: aggiungere dettaglio dove scolpisci, senza dover rimettere a posto la mesh. Sperimentale.

- Nuova scheda **Dyntopo (experimental)** nella pagina Brushes (dopo Remesh, prima di Multires): l'interruttore **Dynamic topology**, due metodi **Constant** e **Brush**, e uno slider.
- **Constant**: lo slider e' la lunghezza massima dei bordi in metri reali ("Edge 5.0 mm  ~12k faces", da 0,5 mm a 10 cm, scala logaritmica); le facce sono la stima se tutta la superficie arrivasse a quella lunghezza (un limite alto: Dyntopo lavora solo dove scolpisci). Dovrebbe restare la stessa con un oggetto ingrandito (da come ricordo il sorgente di Blender; non verificato).
- **Brush**: lo slider e' la percentuale del raggio del pennello ("Detail 25% of the brush", da 0,5 a 100): cambiando la dimensione del pennello cambia anche il dettaglio.
- Accendendo Dyntopo dal pannello: se il metodo di Blender era "Relative" (in pixel dello schermo: in VR non ha senso) o "Manual" passa a Constant; e se la lunghezza e' ancora quella di fabbrica di Blender (33 cm, che rischierebbe di semplificare la mesh sotto il pennello) viene messa alla lunghezza media dei bordi della mesh. Valori scelti da te non si toccano.
- **Rifiuti**: con Dyntopo acceso la mesh letta dai dati di Blender non e' aggiornata (Blender la rimette a posto solo uscendo dal modo o salvando), quindi **Deform, Knife, Shape, Bool (sull'oggetto da modificare), Remesh, Fill all, Pick color e Subdivide (Multires)** dicono "Turn off Dyntopo first" e non fanno niente. Per la stessa ragione la cache di puntamento e' spenta: il raggio passa da Blender.
- **Non si accende** con un Multires ("Not with Multires levels"; Blender lo accenderebbe lo stesso scrivendo "Not supported in dyntopo" nel log) o con le chiavi di forma ("Not with shape keys"; Blender qui non lo accende e non lo dice). Se Blender dice di si' ma non cambia niente: "Blender could not change Dyntopo".
- Un tocco dell'interruttore = un annulla del visore; metodo e dettaglio sono impostazioni, non passi di annulla. Un tratto con Dyntopo resta un passo di annulla come gli altri.
- Sotto il cofano: `blender/dyntopo_ops.py` (stato, accensione, metodo, dettaglio), `scene_dyntopo.py`, `panel_extras.py` (raccoglie gli stati del pannello di Colore, Multires e Dyntopo), `core/dyntopo_spec.py` (scale e testi), `core/dyntopo_actions.py` (scheda e slider); `mask_ops.not_flat` raccoglie i rifiuti di Multires e Dyntopo. Nuova sonda per il tuo Blender: `tools/spikes/dyntopo_probe.py` (misura il costo di un tratto con Dyntopo spento e acceso, e se i dati sono davvero vecchi): da eseguire solo con il tuo permesso, non ancora eseguita da nessuna parte.
- Non provato nel visore. Provato senza visore: nucleo (`test_dyntopo_panel.py`: 14) e con Blender 5.2.5 (`test_dyntopo_ops.py`: 15: stato, accensione con metodo e lunghezza sensati, valori dell'utente tenuti, spegnimento senza cambiare la mesh, rifiuti con Multires e chiavi di forma, Blender che dice si' senza cambiare, metodi e dimensioni, i rifiuti di ogni strumento, cache di puntamento spenta). Non provato: **nessun tratto vero con Dyntopo** (in background Blender non esegue i tratti), il costo di un tratto, quanto la mesh letta e' vecchia, l'annulla con Dyntopo, il puntamento con la mesh del vecchio stato.

## 0.31.0
Sesta idea della ricerca sui software simili: scolpire a livelli (come ZBrush e Blender Multires) senza uscire dal visore.

- Nuova scheda **Multires** nella pagina Brushes (dopo Remesh). Senza livelli dice "No levels yet: 1.3k faces" e ha due pulsanti: **Subdivide** (suddivisione liscia, Catmull-Clark: la forma si arrotonda e rimpicciolisce un po') e **Keep shape** (suddivisione semplice: la superficie resta dov'era e le facce diventano quattro volte di piu'). Il primo premuto aggiunge il modificatore Multires all'oggetto.
- Con dei livelli compaiono due righe con **-** e **+**: **Sculpt n/N** (il livello che vedi e scolpisci in Sculpt Mode) e **View n/N** (il livello che vedi fuori da Sculpt Mode, per esempio in Object Mode). Sotto, "3 levels: 8.2k faces at Sculpt" (le facce del livello Sculpt). Un - o + che non si puo' fare e' grigio. Abbassare il livello Sculpt non cancella il dettaglio: tornando su lo ritrovi (e' come funziona il Multires di Blender).
- Dopo un Subdivide, Sculpt, View e Render vanno tutti al nuovo livello. In Sculpt Mode Blender di suo lascia il livello View dov'era (usciresti in Object Mode con la forma grezza): qui lo allineiamo (provato: in Object Mode le facce sono quelle del livello nuovo).
- Il **limite** e' 2 milioni di facce (come per Shape e Remesh): oltre, la scheda dice "Too many faces: about 2.1M" e non fa niente. Il conteggio e' esatto (angoli x 4 per ogni livello dopo il primo; confrontato con le facce che Blender costruisce nei primi due livelli).
- Due nuove azioni assegnabili in Settings > Controller shortcuts: **Multires level +** e **Multires level -** (nessun tasto di default): cambiano il livello Sculpt mentre scolpisci, solo in Sculpt Mode, e vicino alla mano compare "Sculpt level 2/3" (oppure "Sculpt level is already the top").
- **Annulla**: ogni Subdivide e ogni cambio di livello e' una voce di annulla del visore (un tocco = un annulla). Il Subdivide usa l'operatore di Blender (con il suo passo di annulla); il cambio di livello aggiunge un passo con `ed.undo_push`.
- Con un Multires sull'oggetto, **Shape, Knife, Bool (sull'oggetto da modificare), Deform e Remesh** dicono "Not with Multires levels" e non fanno niente. Prima Shape e Knife davano un errore di Blender ("Cannot move above a modifier requiring original data") dentro il visore, anche con un Multires fatto in Blender. Il voxel remesh di Blender con Multires non parte comunque.
- Sotto il cofano: `blender/multires_ops.py` (stato, Subdivide, passo di livello), `scene_multires.py`, `core/multires_spec.py` (testo), `core/multires_actions.py` (scheda, pulsanti, azioni dei tasti); `mask_ops.multires_of` e `WITH_MULTIRES` servono ai rifiuti.
- Non provato nel visore. Provato senza visore: nucleo (`test_multires_panel.py`: 15) e con Blender 5.2.5 (`test_multires_ops.py`: 18: modificatore e livelli dopo il Subdivide, facce uguali a quelle valutate da Blender in Object Mode, Keep shape sulla superficie originale contro lo smussamento del Catmull-Clark, limite di facce, rifiuto di Blender che toglie il modificatore appena aggiunto, passi e limiti, i cinque rifiuti, stato del pannello, annulla). Non provato: il pennello a livelli diversi, i passi di annulla dentro una finestra vera (in background non ci sono), il costo di Subdivide e del cambio di livello su mesh grandi.

## 0.30.0
Quinta idea della ricerca sui software simili: dipingere in VR senza dover uscire a Blender per scegliere il colore.

- Scegliendo un pennello **Paint** (Paint Soft, Paint Hard, Paint Blend...) nella pagina Brushes compare la scheda **Color**: il colore attuale (campione + codice, "Color #D93636"), tre cursori **Hue / Sat / Val** (con il valore scritto: "Hue 210", "Sat 45%", "Val 80%"), una **tavolozza di 12 colori** (bianco, grigio, nero, rosso, arancio, giallo, verde, ciano, blu, viola, pelle chiara, pelle scura) con un anello bianco su quello in uso, e due pulsanti: **Fill all** e **Show colors**. Con gli altri pennelli la scheda non compare.
- Il colore e' quello del pennello di Blender (quello unificato se e' acceso, altrimenti quello del pennello): cambiarlo qui lo cambia anche in Blender e viceversa. I cursori ricordano la tinta: se porti la saturazione a zero e poi la rialzi la tinta torna quella di prima.
- **Fill all** riempie tutta la mesh con il colore scelto. Rispetta la **maschera** (dove la maschera e' piena non cambia niente, a meta' maschera mescola) e i vertici **nascosti**. Un solo passo di annulla ("Fill color"). Se l'oggetto non ha ancora uno strato colore ne crea uno bianco chiamato "Color" (per vertice, float); se ne ha gia' uno attivo usa quello. Se e' tutto mascherato o nascosto lo dice e non cambia niente.
- **Show colors** passa la vista del visore da "Material" a "Vertex" (e viceversa): e' lo stesso interruttore della pagina Look (Color). Senza di questo in VR si vedrebbe il grigio del materiale e non quello che dipingi.
- Nuova azione assegnabile **Pick color** (contagocce, pagina Settings > Controller shortcuts, nessun pulsante di default): lancia il raggio dalla mano destra sull'oggetto in scultura, prende il colore del vertice piu' vicino al punto colpito e lo mette come colore del pennello (la nota dice "Picked #336699", oppure "Aim at the object to pick a color"). E' un'azione e non un pulsante del pannello perche' il pannello lo si usa con la mano destra, la stessa che deve puntare.
- Nuovo tipo di elemento del pannello, il **campione** (`swatch`): un rettangolo pieno del colore, con l'anello bianco se e' scelto.
- Sotto il cofano: `core/color_spec.py` (tavolozza, conversioni HSV/hex, "stesso colore"), `core/color_actions.py` (scheda, pulsanti, cursori, Pick color), `blender/color_ops.py` (colore del pennello, Fill, Pick), `blender/scene_color.py`; il pannello ha il nuovo `widgets.swatch`.
- Non provato nel visore. Provato senza visore: nucleo (`test_color_spec.py` 6, `test_color_panel.py` 14) e con Blender 5.2.5 (`test_color_ops.py` 10, `test_color_pick.py` 7: Fill su strato per vertice e per angolo, float e byte, maschera piena e a meta', nascosti, nessuno strato, Pick su oggetto ruotato e scalato, campione disegnato). Non provato: la pittura vera con il pennello (in background Blender non esegue i tratti), il costo del Fill su mesh grandi, come appaiono i campioni nel visore.

## 0.29.0
Quarta idea della ricerca sui software simili: misurare quello che scolpisci senza uscire dal visore.

- Nuovo strumento **Metro** nella pagina Sculpt (dopo Deform; l'icona e' quella del righello di Blender). Con il Metro scelto, la mano destra mostra una piccola croce: azzurra sulla superficie dell'oggetto in scultura dove punta il raggio, grigia (a 30 cm dalla mano, in scala con il mondo) se il raggio non colpisce niente.
- **Tieni premuto il grilletto** su un punto, **trascina** e **rilascia** sull'altro: compare una linea (gialla mentre trascini, bianca quando hai finito) con una piccola croce a ogni estremita' e, a meta' strada, un'etichetta che guarda verso di te con la distanza: "12.3 cm", e in metri ("1.25 m") da 100 cm in su. Mentre trascini il numero cambia.
- La misura e' la distanza in linea retta nella scena (non cambia se ingrandisci o rimpicciolisci il mondo con la navigazione).
- Fino a **8 righelli** restano visibili (anche con un altro strumento di scultura, finche' sei in Sculpt Mode; spariscono in Object ed Edit Mode e tornano). Il nono fa sparire il piu' vecchio. Un tocco involontario (meno di 2 mm della mano) non lascia niente.
- Sulla pagina del Metro: "Last: 12.3 cm" (l'ultima misura), **Remove last** e **Clear all (n)**.
- I righelli non sono nel file .blend e non sono un passo di annulla (non cambiano la scena); si perdono chiudendo il visore o l'add-on, e restano dov'erano se sposti o scolpisci l'oggetto.
- Sotto il cofano: `core/metro_tool.py` (gesto e righelli), `metro_spec.py`, `metro_lines.py` (le linee), `metro_actions.py` (i due pulsanti); il disegno dell'etichetta riusa il distintivo del polso (`panel_draw.draw_badge`) e le linee passano da `overlay.segments`. I righelli stanno in `ToolState.rulers`.
- Non provato nel visore. Provato senza visore: test del nucleo (`tests/core/test_metro_tool.py`: 14, `test_metro_panel.py`: 6) e con Blender 5.2.5 (`test_metro_session.py`: gesto completo con il simulatore su un'icosfera di raggio 0,5: i punti cadono sulla superficie (a 1 cm), la corda fra x = -0,2 e 0,2 misura 40 cm +- 1, in aria il punto e' alla distanza giusta; `test_metro_draw.py`: icona e disegno delle etichette). Come appaiano la croce, la linea e l'etichetta nel visore non si puo' provare qui: punti X1-X7.

## 0.28.0
Terza idea della ricerca sui software simili: salvare ed esportare senza togliere il visore.

- Nella pagina **Settings** c'e' una scheda nuova in cima, **File**: il nome del file aperto ("Not saved yet" se non e' mai stato salvato; un asterisco se ci sono modifiche non salvate), i pulsanti **Save** e **Save new version**, e **Export selected** con **STL**, **GLB** e **OBJ**. Dopo ogni pulsante una riga dice com'e' andata ("Saved model.blend in ...", "Exported model_Ball.stl in ...", "Nothing to export: select an object").
- **Save** scrive il file aperto (come Ctrl+S). Se il file non e' mai stato salvato lo crea in `Documenti\VR Modeler\model.blend` (la cartella viene creata; se esiste gia' un `model.blend` non lo tocca e usa `model_001.blend`).
- **Save new version** salva una copia numerata (`model.blend` > `model_001.blend` > `model_002.blend` ...) e da quel momento lavori sulla nuova: le versioni precedenti restano com'erano. Non sovrascrive mai un file che c'e' gia' (salta al numero libero).
- **Export** scrive gli oggetti selezionati (o l'oggetto attivo se non c'e' selezione) nella stessa cartella del file .blend, con il nome `<file>_<oggetto>.stl` (con piu' oggetti `<file>.stl`). Non sovrascrive mai: se il nome c'e' gia' aggiunge `_001`, `_002`... L'**STL e' in millimetri** (1 unita' di Blender = 1 m, quindi 10 cm diventano 100 nel file: e' quello che si aspettano gli slicer); il **GLB** e' in metri come vuole glTF; l'**OBJ** non cambia scala.
- Si esporta da Object, Sculpt ed Edit Mode: in Edit Mode le modifiche non ancora uscite dall'Edit Mode sono comprese; se l'esportatore fa uscire dalla modalita' (OBJ e GLB lo fanno) si torna in quella di prima. La selezione di prima viene rimessa.
- Due nuove azioni da assegnare a un tasto in Settings > Controller shortcuts: **Save** e **Save new version** (di serie nessuno ha un tasto). Il risultato compare nel testo del pannello della scultura e nella scheda File.
- Salvare ed esportare non sono passi di annulla (non cambiano la scena).
- Sotto il cofano: `core/savenames.py` (nomi e numeri di versione, senza Blender), `core/file_actions.py` (scheda, pulsanti, azioni), `blender/file_ops.py` e `scene_files.py`; i tasti della scheda hanno il prefisso `fileop:` (`file:` era gia' delle immagini).
- Non provato nel visore, ne' aprendo i file in uno slicer o in un visualizzatore 3D. Provato in background con Blender 5.2.5: scrittura dei file, controllo delle dimensioni dentro l'STL e dell'OBJ, firma `glTF` del GLB. Tempi misurati in background (sfera): 12.642 vertici: salva 9 ms, STL 4 ms, OBJ 14 ms, GLB 56 ms; 79.602: 52, 17, 56, 163 ms; 319.277: 167, 93, 299, 729 ms (l'esportazione GLB e' la piu' lenta: in un oggetto molto denso il visore si ferma per quel tempo).

## 0.27.0
Seconda idea della ricerca sui software simili (Nomad, Medium, Substance 3D Modeler): il Deform fa tre cose in piu'. Nella pagina Deform c'e' una riga nuova: Rotation, Continuous, Normal e un pulsante "Falloff <nome>".

- **Falloff** (la curva con cui la geometria segue la mano dal centro al bordo della sfera): il pulsante passa in giro fra Smooth (quella di prima, resta di serie), Linear, Sharp (punta stretta, solo il centro segue), Round (segue quasi tutto fino al bordo) e Flat (tutto quello che e' dentro si muove uguale, con il bordo netto).
- **Continuous** (presa continua, come lo Snake Hook): la sfera non porta solo la geometria che aveva dentro quando hai premuto, ma raccoglie quella che incontra mentre la sposti. Si trascina una "pasta" lungo un percorso: utile per tirare fuori corna, code, creste. Con Continuous la rotazione della mano vale a piccoli passi (quanto hai girato dall'ultimo spostamento), non rispetto al grilletto premuto.
- **Normal** (vincolo): la mano muove la geometria solo lungo la normale della superficie sotto la sfera nel momento in cui premi (tira fuori o spingi dentro). Gli spostamenti di lato vengono ignorati. Con Normal la rotazione e' spenta. Se in quel punto non c'e' una direzione chiara compare "No clear surface direction: moving freely" e la presa e' libera.
- Rispettano ancora maschera, vertici nascosti e simmetria; un passo di annulla per presa anche con Continuous. La sfera sullo schermo segue sempre la mano: con Normal e' la geometria a muoversi solo sull'asse.
- Sotto il cofano: nuovi moduli `deform_geo.py` (curve e rotazione) e `deform_flow.py` (presa continua); `deform_begin` ha i parametri `kind` e `continuous`, nuova `deform_pull` (direzione della normale).
- Non provato nel visore. Misurato in background con Blender 5.2.5 su una sfera (non in una finestra vera): un passo della presa rigida costa 0,05 ms a 12.000 vertici, 0,26 ms a 80.000, 0,9 ms a 320.000; un passo della presa continua 0,4, 2,3 e 8,5 ms (riscrive la posizione di tutta la mesh a ogni passo, quindi cresce con il numero di vertici); inizio presa piu' calcolo della normale 1,6, 8,8 e 32 ms (una volta per presa). In un oggetto molto denso la presa continua puo' far scendere i fotogrammi: punto E4.

## 0.26.0
Idea presa da Substance 3D Modeler (tasto compagno e Smooth dalla mano di supporto): due nuove azioni da assegnare ai tasti, che valgono solo mentre li tieni premuti.

- In Settings > Controller shortcuts la lista delle azioni ha ora "Smooth (hold)" e "Invert (hold)" (assegnabili a A, B, X, Y e ai click delle levette, anche con "Assign by pressing a button").
- **Smooth (hold):** finche' tieni il tasto il pennello e' Smooth (nel testo del pannello compare "Smooth"); quando lo lasci torna quello di prima. Se nel frattempo scegli un altro pennello dal pannello, questo resta.
- **Invert (hold):** finche' tieni il tasto ogni colpo e' invertito, come il Ctrl di Blender: Draw scava invece di alzare, Inflate sgonfia, ecc. L'anello del pennello diventa azzurro mentre l'inversione e' attiva. Non cambia il pennello e non tocca la "Brush direction" (quella resta com'e': un'azione che alterna).
- Se premi il tasto con il tratto gia' in corso il pennello non cambia a meta' tratto: lo Smooth parte al tratto dopo; l'inversione invece vale dal colpo successivo.
- Sotto il cofano: il tratto di Blender 5.2 accetta solo i modi NORMAL e INVERT (SMOOTH non c'e' piu'), quindi Invert e' il modo del colpo e Smooth cambia pennello per la durata della pressione. `sculpt_dab` ha un parametro `mode`.
- Non provato nel visore. Provato senza visore: test del nucleo (`tests/core/test_quickmode.py`: 12) e con Blender (`tests/blender/test_quick_mode.py`: i due modi accettati dal tratto, il modo che arriva al ponte, Smooth che va e torna). Non si puo' provare in background che il colpo scavi o levighi davvero: serve una finestra (punto M2 e M5). Misurato in background: il primo passaggio a Smooth costa 20-50 ms (carica il pennello), poi 0,1-0,3 ms.

## 0.25.1
Tolta la camera di render dalle collection, su richiesta ("il simbolo di canera (render) toglilo dalle collections, non serve").

- La pagina delle collection non ha piu' nessuna camera: ne' quella della collection nella testata (aggiunta nella 0.25.0) ne' quelle delle righe degli oggetti (c'erano dalla 0.19.0). Restano l'occhio della collection (sistemato nella 0.25.0), l'occhio degli oggetti, "Move selection here", "New objects here" e "Delete this collection".
- Nessun cambiamento a Blender: i flag di render di oggetti e collection non vengono letti ne' toccati dal pannello. Chi aveva gia' spento il render di un oggetto con la 0.19.0-0.25.0 lo trova com'era; si cambia dall'Outliner sul desktop.
- Nel codice: tolti i glifi della camera, i due pulsanti, i campi "render" della vista e la funzione che spegneva il render di una collection; `object_visibility` non ha piu' il tipo (solo la vista).
- Non provato nel visore: com'e' la pagina senza la camera. Provato: tutti i test (542 del nucleo, 298 con Blender 5.2), il disegno fuori schermo della pagina (`tools/render_panel.py`).

## 0.25.0
Tre richieste insieme: il Deform segue anche la rotazione della mano, le collection sono state sistemate (occhio, render, elimina) e il pannello ha la seconda rotazione nelle impostazioni.

- **Deform e rotazione.** La geometria presa dalla sfera segue la mano come se fosse attaccata: oltre a spostarsi, ruota intorno al centro della sfera di quanto ruota la mano (rispetto al momento del grilletto). La rotazione sfuma come lo spostamento (piena al centro, zero al bordo, con la forza che hai scelto), quindi non c'e' nessun taglio netto. Ruotare il polso con la sfera a 30 cm fa anche muovere il centro in arco, come con un bastone: e' la presa rigida vera. Con la simmetria della mesh l'altro lato ruota in specchio. Con l'oggetto ruotato o scalato la rotazione e' quella del mondo (con scala non uniforme e' approssimata).
- Nella pagina Sculpt, con Deform, c'e' l'interruttore "Rotation" accanto al testo (acceso di serie): spento, la presa segue solo lo spostamento come nella 0.24.0. I tre cerchi della sfera ruotano con la mano, cosi' si vede da dove prende la rotazione. A fine presa il testo e' sempre "Deformed N vertices".
- Limiti della rotazione: fino a mezzo giro (180 gradi) dal momento del grilletto, oltre prende la strada piu' corta; la forma non e' ripulita (triangoli stirati: serve il Remesh); le due meta' della simmetria si sommano vicino al piano di specchio.
- **Collection: occhio che non faceva niente.** Il pulsante occhio nella testata della collection non faceva niente in tre casi, ora funziona: (1) sulla "Scene Collection" (la radice, dove stanno gli oggetti non messi in una collection: Blender non permette di nasconderla, quindi ora nasconde e mostra i suoi oggetti diretti); (2) su una collection esclusa (la spunta dell'Outliner): ora la riattiva; (3) su una collection dentro un'altra nascosta: ora mostra anche quella sopra, e nella lista risulta nascosta se lo e' la sopra. Nascondere una collection figlia lascia stare quella sopra.
- **Collection: render.** Nella testata c'e' ora anche la camera di render della collection (come nell'Outliner: "Disable in Renders"; sulla Scene Collection agisce sui suoi oggetti), accanto all'occhio. La camera di un oggetto spento ora si vede barrata (prima cambiava solo il colore). Un passo di annulla per occhio e per camera.
- **Collection: elimina.** Nella card "Selection" un pulsante "Delete this collection (objects move up)": la collection sparisce e i suoi oggetti e le sue collection figlie passano a quella sopra (come "Delete" dell'Outliner, non "Delete Hierarchy": gli oggetti non si perdono). Non si puo' sulla Scene Collection e solo in Object Mode. Dopo, il pannello apre la collection sopra (o si chiude se la Scene Collection e' vuota). Un passo di annulla.
- **Pannello, seconda rotazione.** Settings > Panel position ha la riga "Turn" (da -45 a +45 gradi a passi di 5, di partenza 0) accanto a "Tilt": Tilt inclina il pannello avanti e indietro, Turn lo gira a sinistra e a destra intorno al suo asse verticale (positivo = la faccia va verso destra). Si salva con gli altri valori, Reset la riporta a 0 e le posizioni gia' salvate restano valide. Il punto in cui il pannello e' attaccato al controller non cambia.
- Non provato nel visore: la sensazione della rotazione del Deform (soprattutto con il polso che trema), gli fps con la rotazione su mesh dense, il verso di Turn, e le tre collection che prima non rispondevano nella tua scena vera (le ho provate con Blender vero ma non so quale caso incontravi). Provato con Blender vero (senza visore): rotazione intorno al centro, sfumatura uguale allo spostamento, presa rigida (spostamento + rotazione), spostamento puro identico a prima, simmetria, oggetto ruotato e scalato (`tests/blender/test_deform_turn.py`); radice, esclusa, antenati nascosti, camera di render, eliminazione con oggetti, figlie, doppi collegamenti, pivot dell'array, rifiuti (`tests/blender/test_collections_edit.py`); nel nucleo strumento, interruttore, pagina e posizione del pannello (`test_deform_turn_tool.py`, `test_collections_edit.py`, `test_placement.py`); la pagina fuori schermo (`tools/render_panel.py`, `tools/render_deform.py`).

## 0.24.0
Il pennello Deform: una sfera ancorata alla mano destra, a una certa distanza. Quello che sta dentro la sfera, tenendo premuto il grilletto, segue la mano in tutte e tre le direzioni.

- Nella pagina Sculpt un nuovo strumento "Deform" (icona di Blender, accanto a Knife; i sei strumenti vanno ora su due righe da quattro). Quando e' attivo, davanti alla mano destra compare una sfera: azzurra se dentro c'e' geometria, grigia e quasi invisibile se e' vuota, verde mentre la tieni.
- Come si usa: avvicina la sfera alla parte da muovere, tieni premuto il grilletto destro e muovi la mano: i punti dentro la sfera seguono lo spostamento della mano (non la rotazione). Rilascia per finire. Se la sfera e' vuota il grilletto non fa niente e il pannello scrive "Nothing inside the sphere".
- Intorno al centro l'effetto e' pieno e sfuma verso il bordo (curva morbida, come un pennello Grab con falloff liscio): la geometria al centro segue tutta la mano, quella al bordo quasi niente, senza gradini.
- Tre cursori nella riga sotto gli strumenti: Radius (la grandezza della sfera, la stessa del pennello; si cambia anche con lo stick destro su/giu), Distance (da 10 a 80 cm, di serie 30: a che distanza dalla mano sta il centro; col mondo scalato segue la scala) e Strength (da 0,05 a 1,00, di serie 1,00: 1,00 = al centro la geometria segue la mano per intero, meno = segue una parte).
- Rispetta la maschera (i punti mascherati non si muovono, quelli mezzo mascherati seguono la meta') e i vertici nascosti, e con la simmetria della mesh (X, Y, Z) muove anche il lato opposto in specchio.
- Non e' il pennello Grab di Blender: quello sposta solo nel piano della vista e ha bisogno della finestra 3D. Questo lavora direttamente sui punti (con numpy), quindi segue la mano in profondita' e funziona anche senza finestra.
- Un passo di annulla per ogni presa (A e B destro). Il testo "Deformed N vertices" dice quanti punti si sono mossi.
- Rifiuti, con il motivo scritto nel pannello quando premi il grilletto: shape key ("Deform needs a mesh without shape keys"), mesh con piu' di 2 milioni di punti ("The mesh is too heavy for Deform"), tutto quello che sta dentro e' mascherato o nascosto ("Everything inside the sphere is masked or hidden"); fuori da Sculpt Mode lo strumento non c'e'.
- Limiti: solo la mano destra, una presa alla volta; solo spostamento (niente rotazione ne' scala della presa); lavora sulla mesh di base, quindi i modificatori (per esempio "VRM Array") non vengono considerati; la forma non e' ripulita dopo il movimento (se allunghi molto i triangoli restano allungati: serve Remesh).
- Non provato nel visore: come si sente il movimento (la sfera a 30 cm, lo spessore delle linee, la trasparenza), quanto costa a ogni fotogramma sulle mesh dense (la scrittura dei punti e' veloce, ma l'aggiornamento di Blender nella finestra vera non e' misurato), l'annulla in una sessione di scultura vera, il pannello piu' alto per le due righe di strumenti. Provato con Blender vero (senza visore): conteggio dei punti nella sfera, falloff liscio, forza, riparto dalla geometria originale a ogni passo, sfera vuota, maschera, vertici nascosti, simmetria, trasformazione dell'oggetto, shape key, solo in Sculpt Mode, risultato visibile nell'oggetto valutato (`tests/blender/test_deform.py`); lo strumento, i cursori e la pagina nel nucleo (`test_deform_tool.py`, `test_deform_panel.py`); la sfera e la pagina fuori schermo (`tools/render_deform.py`, `tools/render_panel.py`).

## 0.23.0
L'array lineare e circolare: nella pagina Object una card "Array" fa copie dell'oggetto in fila o su un anello. E' un modificatore Array di Blender vero, quindi resta modificabile finche' non lo applichi.

- Card "Array" sotto "Boolean": Linear e Circular (il modo attivo e' acceso); quando c'e' un array compaiono anche Apply e Remove.
- Linear: copie in fila lungo X, Y o Z (tasti X Y Z; Flip inverte il verso). Cursori Count (2-24) e Spacing (0,1-5 volte la dimensione dell'oggetto: 1,00x = si toccano).
- Circular: copie ruotate intorno a un asse (di serie Z). Cursori Count, Angle (15-360 gradi a passi di 5: con 360 le copie si dividono tutto il giro, con meno la prima e l'ultima stanno agli estremi dell'arco) e Radius (distanza del centro dell'anello dall'origine dell'oggetto, da 0 a 4 volte la dimensione, scritta in cm). Il centro sta a sinistra dell'oggetto (lungo -X per l'asse Z, e cosi' via); Flip lo mette dall'altra parte e inverte il giro. Il primo Circular sceglie un raggio che tiene le copie staccate.
- I cursori cambiano l'array mentre trascini; un passo di annulla per ogni trascinamento e per ogni pulsante (A e B destro).
- Apply trasforma le copie in geometria vera (un passo; non si puo' con shape key o mesh condivisa); Remove toglie l'array. Per l'anello Blender ha bisogno di un Empty come "Object Offset": e' figlio dell'oggetto, nascosto, non selezionabile e non compare nella lista degli oggetti; sparisce con Apply, Remove, il passaggio a Linear e la cancellazione dell'oggetto dal pannello.
- Il modificatore si chiama "VRM Array" e si vede anche nella pagina Modifiers (li' ha solo Count); i valori del pannello Array sono salvati nell'oggetto.
- Limiti: con scala non uniforme l'anello si deforma (usa Apply Scale prima); il centro dell'anello si sceglie solo con il raggio, non con il controller; niente Merge e Fit di Blender; l'array e' di un oggetto alla volta (quello attivo).
- Non provato nel visore: come si usano i cursori (due per riga, larghezza di meta' pannello), se il centro dell'anello a sinistra e' intuitivo, il pannello ora piu' alto, il tempo con mesh pesanti e molte copie. Provato con Blender vero (senza visore): posizioni delle copie su fila e anello (asse, verso, arco, scala), pivot creato e tolto, Apply e Remove, rifiuti, lista oggetti e cancellazione, duplicato, pagina Modifiers (`tests/blender/test_array.py`); pannello e cursori nel nucleo (`test_array_panel.py`, `test_array_spec.py`); la pagina fuori schermo (`tools/render_panel.py`).
- Nel codice: le azioni dei modificatori sono passate da `menu_actions.py` a `modifier_actions.py` (nessun cambiamento per chi usa il pannello).

## 0.22.0
Le booleane fra oggetti: nella pagina Object tre pulsanti, Bool + (unione), Bool - (sottrazione) e Intersect, che fanno la booleana dell'oggetto selezionato con un altro.

- Nella pagina Object, sotto "Object", c'e' la card "Boolean" con Bool +, Bool - e Intersect. L'oggetto selezionato (attivo) e' quello che resta; l'altro e' un secondo oggetto selezionato oppure, se non ce n'e', quello piu' vicino (che si tocca o sta entro 10 cm, o un quarto della dimensione dell'oggetto se e' piu' grande). Con piu' oggetti selezionati si usano tutti, in ordine.
- Mettili vicini, seleziona uno, premi Bool + per unirli in un solo oggetto, Bool - per scavare il secondo dal primo, Intersect per tenere solo la parte in comune. Il secondo oggetto sparisce (A annulla e lo riporta). L'oggetto tiene nome, collection, materiali e modificatori; la mesh e' quella calcolata dalla booleana (Manifold).
- Bool - e Intersect vogliono che i due oggetti si tocchino (si sovrappongano i loro riquadri); Bool + funziona anche se sono solo vicini (diventano due parti nello stesso oggetto).
- Sotto i pulsanti un testo dice cosa e' successo ("Bool -: Cube with Cube.001") o perche' non e' successo niente: nessun oggetto vicino, oggetti che non si sovrappongono, risultato vuoto, mesh non chiusa, con shape key o condivisa, troppo pesante, non in Object Mode.
- In Settings le azioni per i tasti dei controller hanno due voci nuove, Bool + e Bool -, per assegnarle a un tasto (per esempio al Left Y).
- Un solo passo di annulla (A e B destro).
- Non provato nel visore: come si usa con la selezione fatta con i controller, quanto e' chiaro quale oggetto sceglie "il piu' vicino" (il pannello non lo mostra prima di premere: lo dice dopo), il tempo su mesh pesanti. Provato con Blender vero (senza visore): unione, sottrazione e intersezione di due cubi (volumi esatti), piu' oggetti, il piu' vicino contro il selezionato, i rifiuti, modificatori e nome della mesh (`tests/blender/test_boolean.py`); la pagina fuori schermo (`tools/render_panel.py`).

## 0.21.0
Lo strumento Coltello: disegni una curva in aria, dalla curva parte un fascio luminoso perpendicolare e l'oggetto si divide in due pezzi.

- In Sculpt c'e' un sesto strumento, Knife (icona del coltello di Blender, dopo Line Mask). Tieni premuto il grilletto e disegna una curva davanti a te (a 30 cm dalla mano, scalati con il mondo): si vede la curva bianca e, da ogni suo punto, un fascio luminoso azzurro perpendicolare al piano della curva, che sfuma ai due capi. Rilascia: l'oggetto e' tagliato lungo il fascio.
- Il fascio e' perpendicolare al piano che meglio contiene la curva (se la curva e' quasi dritta, al piano che contiene la curva e la direzione in cui guardavi la mano). Disegnala come su uno schermo davanti all'oggetto: il fascio va nella direzione in cui guardi.
- Curva aperta: il taglio e' una superficie curva che prosegue dritta oltre i due capi della curva (come una lama infinita): l'oggetto diventa due pezzi chiusi. Curva chiusa (il capo finale torna vicino all'inizio): si ritaglia la parte dentro la curva, che diventa un pezzo a parte, e nell'oggetto resta un foro passante.
- I due pezzi sono mesh chiuse: l'originale resta l'oggetto in Sculpt Mode e il nuovo pezzo (stessa collection, stessi modificatori) e' selezionato. Il testo sotto Remesh dice "Cut in two: A + B". Un solo passo di annulla (A e B destro).
- Il taglio e' una booleana (Manifold) con un prisma ricavato dalla curva, come lo strumento Shape. Rifiuta con un messaggio: curva troppo corta ("Draw a longer curve"), curva che si incrocia ("Draw a simpler curve"), fascio che non attraversa l'oggetto o lo contiene tutto ("The beam does not cross the object"), mesh non chiusa, con shape key o condivisa con un altro oggetto, troppo pesante, o non in Sculpt Mode.
- Non provato nel visore: come si disegna la curva a mano libera in aria e quanto e' stabile il piano (il fascio si orienta da come muovi la mano), l'aspetto e la dimensione del fascio con le luci del visore, il tempo del taglio su mesh pesanti (decine di migliaia di facce). Sul modello non c'e' la banda gialla delle lame (la superficie di taglio e' curva). Provato con Blender vero (senza visore): taglio dritto, curva chiusa, modificatori, rifiuti, una sola operazione di annulla (`tests/blender/test_knife.py`, `test_knife_session.py`); fuori schermo il pannello e il fascio (`tools/render_panel.py`, `tools/render_knife.py`).

## 0.20.0
Il piano delle lame (Line Project, Line Trim, Line Mask) non e' piu' un rettangolo arancione: e' una lastra con il bordo sfumato, e sul modello la parte attraversata dal piano e' evidenziata molto meglio.

- La lastra: al posto del rettangolo con il bordo arancione c'e' una superficie traslucida (arancione quando e' pronta, rossa quando tieni il grilletto) che sfuma fino a sparire, senza spigoli, e si estende anche dietro la mano: il piano di taglio e' infinito e adesso si vede come tale. E' piu' grande di prima (160 cm per 80 contro 120 per 50, scalati con il mondo).
- Sul modello: la banda gialla dove il piano lo attraversa (arancione acceso quando la lama e' armata) e' piu' spessa, non scende mai sotto qualche pixel sullo schermo anche da lontano, ha un alone morbido intorno e si vede meglio anche con MatCap chiari. La parte del modello da un lato del piano resta colorata di rosso, piu' leggera di prima.
- Tolti i contorni e i trattini dell'overlay delle linee: la lama e' solo la lastra.
- Non cambia niente nei comandi: il grilletto arma e rilascia come prima.
- Non provato nel visore: come si legge la lastra grande e quella banda con le luci del visore, e il colore sulle superfici scure. Provato su GPU software (senza visore): la lastra non ha spigoli duri (salto fra pixel vicini sotto la soglia), la banda e' larga almeno 3 pixel e ha l'alone (`tools/render_cut.py` e `tests/blender/test_blade_draw.py` con `VRM_GPU_TESTS=1`), la geometria della lastra e' sul piano di taglio e sfuma ai bordi (`tests/core/test_sheet.py`).

## 0.19.0
Le collection nel pannello: una scheda per ogni collection sul lato destro, il "+" per crearne di nuove e la pagina con gli oggetti dentro (occhio, fotocamera di render, selezione).

- Sul lato destro, fra Modifiers e Look, c'e' una scheda per ogni collection della scena (l'icona e' quella delle collection di Blender, del colore dell'etichetta se ne ha una); sotto di loro il "+" crea una collection nuova e ne apre la pagina. Scene Collection compare solo se ha oggetti direttamente dentro.
- Toccando una scheda si apre la pagina della collection (la scheda si fonde con il pannello come le altre): una riga per oggetto con icona del tipo (mesh, camera, luce, empty, immagine di riferimento), il nome (toccandolo l'oggetto diventa quello selezionato; solo in Object Mode), l'occhio (visibile nella vista) e la fotocamera (visibile nel render). In cima alla card l'occhio della collection nasconde tutta la collection.
- Nella card "Selection": "Move selection here" sposta gli oggetti selezionati in questa collection (li toglie dalle altre) e "New objects here" la rende la collection attiva: le primitive che aggiungi dal pannello finiscono li'. Premuto di nuovo torna alla Scene Collection.
- Oltre 8 oggetti la pagina ha le frecce per sfogliare (8 per volta, in ordine alfabetico senza badare alle maiuscole).
- Il pannello cresce quanto serve per far stare le schede (fino a 4 collection e il "+", circa 40 cm); con piu' collection l'ultima scheda e' "More collections" e fa scorrere l'elenco.
- Occhio, fotocamera, nuova collection e sposta fanno un passo di annulla (A e B destro); la selezione no.
- Non provato nel visore: come si legge e si usa la colonna di schede con piu' collection, la grandezza del pannello alto, il comportamento con scene da centinaia di oggetti. Provato con Blender vero (senza visore): elenco, selezione, occhio, fotocamera, nuova, sposta, attiva, e le pagine disegnate con `tools/render_panel.py`.

## 0.18.0
Il pannello nello stile dello schizzo: schede grandi ai lati, colore per modalita', schede (card) con il titolo, pulsanti e pagine come nei mockup.

- Schede grandi ai due lati del corpo del pannello: a sinistra le modalita' (Object, Edit, Sculpt dall'alto in basso), a destra Images e Modifiers in alto, Look e Settings in basso. La scheda aperta si fonde con il corpo: il bordo la segue e la contorna. La modalita' in uso resta cerchiata anche mentre guardi una pagina a parte.
- Colore per modalita': arancio per Object, blu per Sculpt, verde per Edit (cerchio e riempimento della scheda, bordo del pannello); sfondo del pannello e delle card come nel tema scuro di Blender.
- Ogni pagina e' una colonna di card con il titolo: in Sculpt "Tool" (cinque strumenti, cursori Radius, Strength e Stabilizer, direzione e Mirror X/Y/Z), "Brushes" (Favorites e All Brushes, tessere da sei per riga con il nome su due righe) e "Remesh"; in Edit "Select", "Tools" e "Operations"; in Object "Add Mesh" e "Object"; Images, Modifiers, Look e Settings anch'esse a card.
- Cambio rispetto a prima: Remesh sta solo nella pagina Brushes (come nel mockup); la pagina Mask ha le sue card (Brush, Paint mask, Change mask, Use mask). Il pulsante per tornare indietro in Settings si chiama "Back to settings".
- Gli angoli vuoti accanto alle schede non fanno parte del pannello: puntarli non cattura il grilletto (sculpisce o seleziona come sempre).
- Il pannello e' piu' largo di prima (41 cm contro 34, con le schede) e piu' basso o piu' alto secondo la pagina; Settings > Panel position > Size lo riduce. In basso restano la riga di stato, gli fps e la X (non sono nel mockup, li ho tenuti: la X serve a nasconderlo).
- Tutto il disegno e' fatto da forme (sagoma con angoli arrotondati triangolata nel nucleo e disegnata nel visore con la cache): niente di nuovo nei tasti, nelle azioni o nelle impostazioni salvate.
- Non provato nel visore: leggibilita' del testo a quella dimensione, dimensione e posizione con il pannello piu' largo, angoli rientranti fra scheda e corpo (potrebbero essere piu' netti del mockup). Provato fuori schermo: tutte le pagine disegnate con `tools/render_panel.py` e confrontate con i mockup, e i test della sagoma, del layout, delle card e del puntatore.

## 0.17.0
Il pannello compare quando guardi il polso sinistro e sparisce quando guardi altrove; Left Y (Y sinistro) e' un tasto assegnabile come gli altri.

- Si apre guardando dove comparirebbe il pannello (sul controller sinistro) con il palmo girato verso di te, e solo dopo circa 0,25 s di sguardo continuo. Resta aperto finche' lo guardi e si chiude dopo circa 0,5 s che guardi altrove: una guardata veloce da un'altra parte non lo fa lampeggiare. Mentre trascini un cursore o tieni premuto il grilletto sul pannello non si chiude mai.
- Per "sguardo" si intende la direzione della testa (non gli occhi): l'angolo e' fra dove punta la testa e il centro del pannello. Apre sotto i 30 gradi; una volta aperto resta finche' non superi di 15 gradi quel valore (45 di partenza), cosi' puoi guardare tutto il pannello (e' alto) senza che si chiuda.
- Non si apre se il palmo e' girato via da te (vedresti il retro), ne' mentre tieni stretto il grip sinistro (stai prendendo o navigando). Se e' gia' aperto e giri il polso, resta aperto e mostra il retro scuro come nella 0.10.0.
- Ancoraggio uguale alla 0.10.0: stessa posa rispetto al controller (profondita', altezza, lato, inclinazione e dimensione di Settings), stessi due lati (fronte e retro).
- La X del pannello lo nasconde finche' continui a guardare il polso: si riapre solo dopo che hai guardato altrove e poi di nuovo il polso.
- Settings > Panel position: nuovo cursore "Gaze angle" (da 0 a 60 gradi a passi di 5, di partenza 30; 0 = spento, il pannello non compare piu' da solo). Si salva con gli altri valori della posizione e "Reset position" lo riporta a 30.
- Left Y: nella lista di Settings c'e' la riga "Left Y" e puoi assegnargli qualunque azione (anche premendo il tasto). Non apre piu' il pannello da sola.
- Nuova azione "Pin panel": tiene il pannello aperto dovunque guardi e un secondo colpo lo lascia tornare allo sguardo. E' quello che Y sinistro fa di serie, cosi' hai sempre un modo per aprire il pannello anche se lo sguardo non funziona come previsto; per liberare il tasto: Settings > Left Y > Nothing (o l'azione che vuoi).
- Tolta la pallina (puntare la mano sinistra col raggio destro e premere il grilletto): non serviva piu' e il grilletto non viene piu' preso da quel punto.
- Simulatore: M (con la mano sinistra attiva, Tab) preme Y sinistro e quindi "Pin panel"; lo sguardo non apre il pannello nel simulatore perche' la mano simulata non gira il palmo verso la vista.
- Dati salvati: le preferenze di prima restano valide (Left Y parte da "Pin panel", Gaze angle da 30).
- Non provato nel visore: se 30 gradi sono quelli giusti, i ritardi di 0,25 e 0,5 s, i falsi inneschi (mano sinistra davanti agli occhi mentre scolpisci), se il pannello alto resta aperto mentre punti i pulsanti in alto e in basso.
## 0.16.0
Lente topologica: intorno alla punta del pennello compare la griglia vera della mesh (gli spigoli), per vedere la risoluzione proprio dove stai scolpendo.

- Nella pagina Look, sotto "Reset look", c'e' la riga "Lens": Off, Small, Medium, Large. La zona e' un multiplo del raggio del pennello (1,5, 2,5 e 4 volte), quindi segue il pennello quando lo ingrandisci o lo rimpicciolisci. E' spenta di partenza e la scelta si salva fra una sessione e l'altra.
- Cosa si vede: gli spigoli veri della mesh, non quelli dei triangoli: su una mesh a quad (dopo un Remesh a voxel, per esempio) vedi quadrati e non le diagonali; su una mesh a triangoli vedi i triangoli. Sono linee azzurre di 2 pixel, piene vicino alla punta e sempre piu' trasparenti verso il bordo della zona, nascoste dietro la superficie come tutto il resto.
- Se gli spigoli sullo schermo sono piu' piccoli di circa 2-6 pixel (mesh molto fitta o guardata da lontano) le linee sfumano fino a sparire invece di diventare una macchia: avvicinati per vederle.
- Se la mesh e' cosi' fitta che dentro la zona ci sono piu' di 40.000 spigoli, la zona si rimpicciolisce (restano quelli piu' vicini alla punta). Sopra 600.000 vertici la lente non si disegna.
- Ogni mano che sta puntando la mesh ha la sua lente. Il bordo del pennello resta com'e'.
- Settings: nuova azione per i tasti, "Topology lens", che in scultura passa da Off a Small, Medium, Large e di nuovo Off.
- La mesh si rilegge quando la punta esce dalla zona gia' calcolata (al massimo ogni 0,06 s) e quando la mesh cambia (al massimo ogni 0,25 s, anche mentre scolpisci). Con una mesh da 490.000 vertici una ricostruzione costa 8-17 ms su un PC di prova lento; con 100-200.000 vertici circa 2-4 ms (stimato).
- Come la sovrimpressione del bordo del pennello: usa la mesh di base (modificatori, multires e chiavi di forma non cambiano le linee), solo nell'area XR (non nella vista 3D del PC), e con la simmetria non compare una seconda lente dal lato specchiato.
- Sotto il cofano: lo shader del bordo e quello della lente ora si costruiscono con lo stesso codice (`shaderkit`); il bordo si disegna identico (confronto fra le immagini di `tools/render_ring.py` prima e dopo). Lo shader della lente usa 112 byte di costanti, sotto i 128 che Vulkan garantisce.
- Non provato nel visore: se la lente si vede e si legge, lo spessore e il colore, la distanza a cui le linee spariscono, gli scatti sulle mesh dense, come segue la superficie mentre scolpisci.

## 0.15.0
Pagina "Look" nel pannello: cambia l'aspetto della scena nel visore (luce, MatCap, colore, cavita', contorno, raggi X, pavimento) senza toccare la vista 3D del desktop.

- Nell'intestazione del pannello, nel blocco a parte fra Modifiers e Settings, c'e' la scheda "Look" (icona: sfera lucida). La pagina ha: View (Wire, Solid, Material), Light (Studio, MatCap, Flat) con le frecce per scegliere fra le luci o i MatCap (ordinati con i "clay" per primi e le prove di riflessione per ultime, con la posizione nella lista, per esempio "Clay Brown 1/27"), "World light" (luce ferma nel mondo oppure che segue la testa; solo con Studio), Color (Material, Object, Single, Vertex), Cavity, Outline, X-ray, Floor e "Reset look".
- Cosa cambia: le impostazioni di sessione del visore di Blender (`window_manager.xr_session_settings`: shading e pavimento), con cui il visore disegna a ogni fotogramma. Non cambia la vista 3D del desktop e non scrive niente nelle preferenze del componente.
- Quello che non c'entra con la vista scelta e' grigio: Light, Color, Cavity e Outline solo con Solid, World light solo con Studio, X-ray solo con Solid e Wire. Con Material le frecce scelgono l'ambiente (city, forest...).
- Blender copia lo shading della vista 3D da cui hai avviato la sessione quando la sessione parte e ogni volta che cambi lo shading di quella vista dal desktop: in quei momenti la scelta fatta dalla pagina viene sostituita e la pagina mostra di nuovo lo stato vero. Per un aspetto che parte sempre uguale impostalo nella vista 3D prima di avviare il visore: la pagina non salva niente fra una sessione e l'altra.
- "Reset look" torna all'aspetto che il visore aveva quando la pagina e' stata letta la prima volta nella sessione.
- Nelle registrazioni compare la nota "look" con l'aspetto dopo ogni scelta.
- Non provato nel visore: se l'aspetto cambia subito, quanto costano in fps cavita' e contorno, come si legge un MatCap girando la testa, l'ordine delle luci.

## 0.14.0
Stabilizzatore del tratto: una corda lega la punta del pennello alla mano e smorza il tremito.

- Nel pannello, in scultura con lo strumento Brush, sotto Radius e Strength c'e' il cursore "Stabilizer": "off" a sinistra, poi da 2 mm a 8 cm (scala logaritmica, come il Voxel). Il valore resta salvato fra una sessione e l'altra, ed e' spento finche' non lo accendi: fino ad allora lo scolpire e' identico a quello della 0.13.0.
- Come funziona: mentre tieni premuto il grilletto la punta del pennello e' legata alla punta del controller da una corda lunga quanto il valore (centimetri della tua mano, come il raggio: segue la scala del mondo). Finche' la mano resta dentro la corda il pennello sta fermo; quando esce, la corda lo trascina restando a quella distanza. Un tremito piu' piccolo della corda non arriva al tratto e il pennello non torna mai indietro. Il primo tocco cade dove sta la mano.
- Il prezzo e' il ritardo: il pennello sta sempre indietro di quanto e' lunga la corda, gli angoli piu' stretti della corda si arrotondano e il tratto finisce dove e' il pennello, non dove hai lasciato la mano.
- Nel visore: il bordo del pennello e i tocchi seguono il pennello (dietro la mano) e una linea azzurra va da li' alla punta del controller mentre scolpisci, cosi' vedi la corda tesa.
- Vale per i pennelli che disegnano lungo il percorso (Draw, Clay, Clay Strips, Clay Thumb, Smooth, Mask, Flatten, Crease e gli altri). Non vale per quelli che trascinano la superficie con la mano (Grab, Snake Hook, Thumb, Elastic Deform, Pose, Rotate, Boundary, Cloth, Nudge): li' il ritardo si sentirebbe come una molla e restano come prima. Non vale per Shape e per le linee.
- Settings: nuova azione per i tasti, "Stabilizer", che in scultura alterna spento e ultimo valore (2 cm la prima volta) e salva la scelta.
- Nelle registrazioni la nota "stroke" ha il campo `rope_cm` per i tratti fatti con la corda.
- Non provato nel visore: lunghezza utile, quanto disturba il ritardo (soprattutto con i pennelli piccoli), leggibilita' della linea azzurra.

## 0.13.0
Strumento Forme: una palla o un cubo in mano, da piazzare con un clic o da trascinare come un tubo, in aggiunta o in sottrazione.

- In scultura la seconda icona della barra degli strumenti e' "Shape". Con quello strumento, davanti al controller destro (a 30 cm dalla punta, 30 cm per la scala della scena) compare una palla (tre cerchi) o un cubo (dodici spigoli), grande come il raggio del pennello: verde se aggiungi, rosso se togli. Lo stick destro su e giu' ne cambia la grandezza, come per il pennello. La mano sinistra non ha il raggio, come prima.
- Grilletto premuto e rilasciato subito: la forma viene piazzata dove si trova. Grilletto tenuto premuto mentre muovi la mano: durante il tratto vedi il percorso e gli anelli del tubo, al rilascio resta un tubo (tondo con le estremita' arrotondate per la palla, a sezione quadrata con le teste piatte per il cubo). Il cubo ha l'orientamento del controller nel momento in cui premi il grilletto.
- Aggiungi unisce la forma alla mesh, Sottrai ne toglie il volume. Nel pannello, sotto lo strumento: Radius, Sphere / Cube, Add / Subtract. In Settings ci sono tre azioni nuove da dare ai tasti: Shape tool (alterna Brush e Shape), Add / Subtract e Sphere / Cube; "Next tool" passa anche da Shape.
- Come funziona: la forma e' una mesh chiusa che Blender applica alla tua con un modificatore Boolean (solver Manifold), creato, applicato e tolto al volo. Un colpo di A toglie la forma intera (con la simmetria, tutte le sue copie) e B la rimette. Non si esce dalla scultura. Il tratto lungo viene ridotto (al massimo 400 punti), levigato e semplificato per tenere la forma leggera.
- Quando non lo fa, lo dice con una nota sotto il cursore Voxel e non cambia niente: "Mesh is not closed" (la mesh ha bordi aperti), "No change (inside or bad mesh)" (il solver non ha cambiato la mesh: forma tutta dentro o facce rovesciate), "Nothing to subtract here" (Sottrai fuori dall'oggetto), "Shape keys are not supported", "Mesh is shared with another object", "Too many faces for a Shape" (oltre 2 milioni).
- Simmetria: se la mesh ha attiva la simmetria X, Y o Z (le caselle della mesh in Blender) la forma viene applicata anche alle sue copie speculari, rispetto ai piani che passano per l'origine dell'oggetto. Le copie che non si toccano entrano in un solo Boolean; quelle che si sovrappongono (un tratto che attraversa il piano, una palla vicina al piano) vanno una dopo l'altra, perche' il Boolean non fonde le parti sovrapposte di una stessa forma e le contava due volte. La copia speculare non compare nell'anteprima, solo al rilascio.
- Limiti: le facce nuove hanno la finezza della forma (24 lati per giro), non quella dei voxel dell'oggetto: un Remesh le uniforma. Un tratto che si incrocia, o una curva piu' stretta del raggio, lascia dentro la forma facce che si attraversano (non si vedono, ma restano nella mesh): provato che un Remesh le ripulisce (il volume torna a quello dell'unione). Al rilascio il visore aspetta il Boolean: in prova senza visore 70-90 ms a 10.000 vertici e 200-250 ms a 41.000 (il doppio se le copie speculari si sovrappongono), non misurato sopra. La forma sta a distanza fissa davanti alla mano.
- Non provato nel visore: aspetto dell'anteprima, comodita' del gesto, tempo del Boolean su mesh dense, annulla di una forma in una sessione vera (in prova senza visore annulla e ripeti tolgono e rimettono la forma, anche quando le copie speculari sono due passi).

## 0.12.0
Puntamento della scultura che vede subito le sporgenze, voxel del Remesh che si capiscono e si vedono, colori dei tre pulsanti di modalita'.

- Puntamento: se in scultura facevi crescere una sporgenza, il bordo del pennello (e il punto da cui parte il tratto) non la colpiva finche' non facevi un Remesh. Causa (letta nel sorgente di Blender e ricostruita con prove senza visore, non ancora vista nel visore): mentre scolpisci Blender scrive le posizioni nuove nella mesh dell'oggetto ma non rifa' la copia "valutata" che usa il raggio `ray_cast` che usavamo; un Remesh la rifa'. Ora il puntamento non usa piu' quella copia: tiene un indice proprio dei triangoli (`aim_tree.py`), costruito sulla mesh dell'oggetto e aggiornato a fine tratto (e comunque ogni 5 secondi, per le modifiche fatte senza passare dal pennello).
- Prestazioni del nuovo puntamento (ico-sfera da 163.842 vertici, Blender 5.2.5 come modulo, senza visore): costruzione 55 ms (solo quando cambia la topologia, per esempio dopo un Remesh), aggiornamento a fine tratto 12 ms, 0,6 ms per raggio; a 10.242 vertici 3,3 ms, 0,7 ms e 0,4 ms. Stessi colpi e stessa normale del raggio di Blender su 300 raggi casuali (differenza massima 0,7 micron).
- Gli oggetti con modificatori attivi nella vista, con chiavi di forma o con piu' di 1.000.000 di vertici restano sul metodo di prima, che puo' ancora vedere la mesh in ritardo.
- Voxel del Remesh: l'etichetta e' ora "Voxel 5.0 mm  ~48k faces": la misura e' in millimetri sotto il centimetro (prima mezzo millimetro era "0.05 cm") e c'e' il numero di facce che il Remesh fara'. La stima e' corretta: prima contava l'area divisa per il voxel al quadrato, fino a 1,6 volte meno facce del vero su forme curve; ora e' entro il 4% su sfera, scimmia, toro e cubo (confronto con il Remesh vero di Blender). Lo stesso numero decide il rifiuto sopra i 2 milioni di facce.
- Reticolo dei voxel: mentre punti il cursore Voxel o lo trascini compare nella scena un reticolo di 5x5x5 celle grandi come i voxel veri, con una cella in giallo, attaccato all'ultimo punto che hai scolpito (al centro dell'oggetto se non hai ancora scolpito) e orientato come gli assi dell'oggetto (segue rotazione e scala). Cambia mentre muovi il cursore. E' un metro di misura: i vertici del Remesh non cadono sulle sue linee.
- Le lunghezze del pannello (voxel in mm e cm, raggio in cm) presuppongono che 1 unita' di Blender sia 1 metro, cioe' la scala delle unita' 1,0 predefinita: non la leggo dalla scena. Se la tua e' diversa dimmelo.
- Pannello: i tre pulsanti di modalita' hanno ognuno il suo colore: Object arancione, Sculpt blu, Edit verde. Acceso, pieno e luminoso; spento, lo stesso colore scuro. Non ho toccato altro nel pannello e la sua posizione e' rimasta com'era (la regoli tu da Settings).

## 0.11.0
Bordo del pennello sulla mesh e pannello con una sezione a parte.

- Pennello: il cerchio appoggiato alla superficie non c'e' piu'. Al suo posto vedi sulla mesh il bordo dell'area che il pennello sta toccando, cioe' la linea dove una sfera (centro sulla punta, raggio del pennello) incontra la superficie: e' la stessa regione su cui scolpisce Blender. Bianco quando e' pronto, rosso mentre scolpisci, niente se il raggio non tocca l'oggetto. La superficie non cambia colore.
- Il bordo si vede solo nel visore (non nella vista 3D del PC) e segue la mesh com'era prima della pennellata: durante il tratto resta quella, a fine tratto si aggiorna. Non segue modificatori, multires e simmetria (non compare un secondo bordo dal lato specchiato); non si vede se il raggio e' piu' grande dell'oggetto e non c'e' sopra 1.000.000 di vertici.
- Pannello: Images, Modifiers e Settings sono ora un blocco a parte nell'intestazione, accanto alla X (tre pulsanti quadrati con le loro icone su fondo piu' scuro), separato dalle modalita' di lavoro Object, Sculpt, Edit. Aprendone uno la sua pagina prende il posto di tutta l'area di lavoro (impostazioni dello strumento, strumenti a sinistra, schede a destra) e usa tutta la larghezza; il pulsante aperto resta evidenziato. Si richiude premendo di nuovo la sua icona oppure una qualunque modalita': torni allo strumento e alla scheda di prima.
- Le schede verticali a destra sono solo quelle della modalita' di lavoro: Brushes e Mask in scultura. Object ed Edit Mode hanno una pagina sola e non hanno piu' la colonna.
- Edit Mode: i pulsanti vertici, spigoli e facce sono ora nella riga sotto l'intestazione, prima di Extend, All, None e Invert (prima stavano nell'intestazione).
- Se cambi modalita' con un tasto del controller (per esempio X sinistro verso Edit Mode) la pagina Settings, Images o Modifiers aperta resta aperta, cosi' puoi assegnare i tasti senza che il pannello cambi sotto le mani.
- La posizione del pannello e' quella della 0.10.0 (attaccato al controller sinistro, regolabile da Settings > "Panel position"): non l'ho cambiata prima della tua prova.

## 0.10.0
Pannello fissato al controller sinistro.

- Il pannello e' un oggetto rigido attaccato al controller sinistro: segue la mano in posizione e in rotazione e non si muove piu' per conto suo quando muovi la testa o avvicini la mano al viso. Prima era girato verso gli occhi e spinto ad almeno 50 cm: nelle tue registrazioni, a mano ferma, si spostava di 2-8 gradi al secondo (con punte di 15-48) e saltava quando la mano era vicina al viso.
- Posizione di partenza scelta dai tuoi movimenti (3.875 clic delle versioni 0.7 e 0.8.2): il pannello sta 10 cm dietro il palmo, centrato sul controller, a circa 55 cm dagli occhi (nella 0.8.2 era a 38-41 cm, troppo vicino). Il bordo alto resta fermo rispetto al controller: cambiando scheda l'intestazione non si sposta.
- Si vede dal davanti, cioe' quando il palmo sinistro e' rivolto verso di te. Se giri il controller e lo guardi da dietro compare una piastra scura senza contenuto: non si preme e il grilletto scolpisce come sempre.
- Settings > "Panel position" (punta il titolo per aprirlo): Depth (distanza dagli occhi), Height, Side, Tilt e Size con i tasti - e +, e "Reset position". La scelta resta salvata.
- Il puntamento non salta piu' da un pulsante all'altro quando le mani tremano (tolleranza di 3 mm) e ogni pulsante da' una sola vibrazione.
- La pallina: con il pannello aperto e rivolto verso di te non c'e' piu' (il pannello copre la mano e punti lui): si chiude con la X in alto a destra o con Y sinistro. La pallina serve ancora per aprirlo e per chiuderlo quando lo guardi da dietro.
- Le registrazioni (.jsonl.gz) riportano a ogni cambio i valori della posizione del pannello ("placement").

## 0.9.1
Analisi di tutto il progetto: meno lavoro per frame con molti oggetti, errori che non fermano la sessione, immagini di OneDrive.

- Fluidita' con molti oggetti: la ricerca dell'oggetto piu' vicino alla mano (due volte per frame), la selezione e le immagini non scorrono piu' tutta la scena a ogni frame ma usano un indice numerico. In prova senza visore, con 2000 oggetti la ricerca passa da 15,5 a 0,46 ms (con 500 da 3,7 a 0,15 ms). Un oggetto nascosto con l'occhio o una collezione spenta puo' restare raggiungibile per mezzo secondo.
- Edit Mode: la sovrimpressione non si ricostruisce piu' ogni 2 secondi (20-90 ms a ricostruzione nelle scene di prova) ma quando la mesh cambia davvero, con un intervallo che segue il costo misurato. Dopo Annulla o Ripeti dalla VR si aggiorna subito.
- Errori: un errore che si ripete non riempie piu' il registro (i primi 3 di ogni tipo, poi uno ogni 100) e un guasto delle anteprime o della sovrimpressione dell'Edit Mode non ferma piu' la sessione. Alla chiusura ogni strumento viene chiuso anche se un altro fallisce.
- Immagini su OneDrive: i file "solo online" (non scaricati sul PC) non si aggiungono alla scena e la scheda Images dice "Online only (OneDrive)" invece di bloccare Blender mentre OneDrive li scarica. Le loro anteprime, e quelle dei file oltre 48 MiB, restano un segnaposto.
- Annulla: il registro della VR tiene solo le azioni che Blender puo' ancora annullare (32 passi, 256 dopo il primo tratto di scultura) invece di 512 azioni.
- Estensione: il manifest richiede Blender 5.2.0 (prima 4.2, mai provata); descrizione e permessi (cartelle e appunti) aggiornati.
- Tolto codice non piu' usato.

## 0.9.0
Pannello riorganizzato come le Proprieta' di Blender, maschera e remesh, piu' fluidita'.

- Schede verticali con icone sul lato destro del pannello, come le Proprieta' di Blender (nome quando le punti). In alto quelle della modalita' (Brushes e Mask in scultura, Mesh in Edit Mode, Object in modalita' oggetto), sotto, staccate, quelle comuni: Images, Modifiers (chiave inglese), Settings (ingranaggio).
- Scultura: "Voxel" (grandezza del voxel, da 0,05 mm a 10 cm) e pulsante "Remesh" sempre in alto nel pannello. Se il voxel e' troppo piccolo per l'oggetto (oltre circa 2 milioni di facce) il remesh non parte e lo dice, per non bloccare Blender.
- Nuova scheda Mask: Mask Brush, Line Mask; Clear, Invert, Fill, Smooth, Sharpen, Grow, Shrink, Contrast + e -; Extract e Slice. Ognuna e' un passo di annulla.
- Il pannello compare accanto alla mano sinistra (a destra della mano), girato verso di te e ad almeno 50 cm dagli occhi, invece che davanti al viso.
- La mano sinistra non ha piu' il raggio e il suo grilletto non scolpisce, non taglia e non seleziona (resta il grip per prendere e muovere).
- Fluidita': la grafica del pannello si costruisce solo quando il pannello cambia e serve a tutti e due gli occhi (prima ogni frame, per ogni occhio); mentre scolpisci la sovrimpressione della maschera non rilegge la mesh a ogni pennellata ma alla fine.

## 0.8.2
- Pannello come nella 0.7 (stessa posizione sul polso), ma non compare piu' da solo: si apre e si chiude con Y sinistro, oppure puntando la pallina nella mano sinistra con il controller destro e premendo il grilletto (quando la punti compare un cerchio e senti una vibrazione). Nuovo pulsante X in alto a destra per chiuderlo.
- Y sinistro resta sempre il tasto del menu e non compare piu' fra i tasti assegnabili in Settings; "Show menu" tolto dalle azioni.
- Settings: "Status near the hand" ora si chiama "Mode and brush label at the left hand" (la scritta con modalita', oggetto, pennello e raggio vicino alla mano sinistra a menu chiuso).

## 0.8.1
- Scheda Images: pulsanti "A-Z" e "Newest" accanto al percorso. Con "Newest" le immagini vengono prima, dalla piu' recente (data di modifica), e le cartelle dopo. La scelta resta salvata.

## 0.8.0
Correzioni dalla prova nel visore del 2026-12-02 e comandi personalizzabili.

- Corretto: ridimensionare un oggetto con due mani funzionava solo a volte. Nella registrazione il grip sinistro del controller resta a circa 0,41 anche a mano aperta (il destro a 0), quindi dopo la prima stretta restava "premuto" e la stretta successiva non veniva vista. Ora il punto di riposo di ogni grip si misura da solo.
- Il menu sul polso compare solo con il gesto dell'orologio: dorso della mano sinistra verso gli occhi e sguardo sul polso, per un quinto di secondo. Compare sopra il polso, girato verso di te. La scritta di stato vicino alla mano e' spenta (si riaccende in Settings).
- Eliminare: pulsante "Delete" nella scheda Object (oggetti selezionati, immagini comprese) e azione "Delete" assegnabile a un tasto (in Edit Mode cancella vertici, spigoli o facce).
- Contorno degli oggetti: al posto della gabbia intera solo gli angoli; in Settings si sceglie Corners, Box oppure Off.
- Nuova scheda "Settings": a ogni tasto (A, B, X, Y, click delle levette) si assegna un'azione dalla lista, oppure "Assign by pressing a button": scegli l'azione e premi il tasto che preferisci. Azioni: Undo, Redo, Show menu, Reset view, Object/Sculpt/Edit Mode, Next tool, Delete, Duplicate, Brush direction, Mirror X. Le scelte restano salvate.
- Cambiando modalita' resti nella stessa scheda (Images, Modifiers, Settings) se esiste anche li'.

## 0.7.0
Immagini di riferimento scelte dal visore.

- Nuova scheda "Images" in tutte le modalita': sfogli le cartelle del PC dal visore (Home, Desktop, Pictures, Downloads, Documents, OneDrive e i dischi; freccia per salire; 12 elementi per pagina), con le anteprime delle immagini.
- Toccando un'immagine la metti nella scena davanti a te, girata verso di te, larga 30 cm (in scala con il mondo). E' un'immagine di riferimento di Blender (empty di tipo immagine), quindi la vedi anche sul PC e resta nel file.
- Le immagini si prendono con il grip, si spostano, si ruotano e si scalano con due mani come gli altri oggetti, anche mentre scolpisci o sei in Edit Mode. Con il grilletto si selezionano.
- Nel visore le immagini sono disegnate dall'add-on (la vista VR di Blender non mostra le immagini di riferimento), con i colori giusti e la trasparenza dell'oggetto.
- La cartella scelta si ricorda finche' Blender resta aperto.

## 0.6.0
Pannello in stile Blender, modificatori e prima Edit Mode in VR.

- Pannello rifatto come l'interfaccia di Blender: intestazione con le modalita' (Object, Sculpt, Edit), barra degli strumenti verticale a sinistra con le icone di Blender (nome dello strumento quando lo punti), impostazioni dello strumento sotto l'intestazione, schede come nelle Proprieta', barra di stato in basso. Colori, arrotondamento e testo presi dal tema di Blender in uso.
- Modalita' oggetto: scheda "Object" con le primitive (Cube, UV Sphere, Ico Sphere, Cylinder, Cone, Torus, Plane, Monkey, create davanti a te a 20 cm di grandezza) e Shade Smooth/Flat, Duplicate, Apply Scale.
- Scheda "Modifiers" in tutte le modalita': pila dei modificatori dell'oggetto attivo con occhio, apri/chiudi, su/giu', applica, elimina; "Add Modifier" con Subdivision, Mirror, Solidify, Bevel, Array, Remesh, Decimate, Smooth, Weld, Wireframe, Displace, Triangulate e i loro parametri principali.
- Edit Mode: vertici, spigoli e facce disegnati nel visore con i colori del tema; selezione vertici/spigoli/facce dall'intestazione; strumenti Select, Move, Extrude Region, Inset Faces, Bevel con il grilletto (si vede il risultato mentre muovi la mano); scheda "Mesh" con Subdivide, Fill, Bridge Loops, Merge, Dissolve, Delete, Duplicate, Smooth Verts, Flip/Recalc Normals, Shade Smooth/Flat.
- Cambiare modalita' dal pannello ora e' un passo di annulla, come in Blender.
- Corretto: dopo il primo testo del pannello Blender spegneva la trasparenza, quindi le icone dei pennelli potevano avere il fondo bianco e le parti disegnate dopo il pannello (maschera, lama) perdere la trasparenza.

## 0.5.3
Correzione: con gli strumenti a lama il visore non disegnava niente.

- Nella vista passata al disegno, la direzione della lama veniva sovrascritta dal nome della mano ("right"). Con Line Project/Trim/Mask attivo il disegno nel visore falliva tutto (raggi, lama, linea di taglio) e il componente della superficie si spegneva, quindi spariva anche la maschera. Era cosi' dalla 0.5.0.
- Ogni parte del disegno ora e' protetta da sola: un errore non spegne il resto, e gli errori compaiono nel riquadro della vista 3D del PC.
- Lato che cambiera' un po' piu' rosso.

## 0.5.2
Maschera visibile nel visore e linea di taglio sulla superficie.

- La maschera ora si vede nel visore: la vista VR di Blender riparte ogni frame con le impostazioni di sovrimpressione a zero, quindi l'opacita' della maschera e' sempre 0. Il componente la ridisegna scurendo le parti mascherate (come sul PC, 0,75).
- Con Line Project/Trim/Mask: linea gialla esattamente dove la lama incontra la superficie e lato che cambiera' colorato di rosso (piu' acceso mentre tieni premuto il grilletto). Sostituisce la sezione del riquadro della 0.5.1, che restava nascosta dentro l'oggetto.

## 0.5.1
Annulla che funziona e lama che mostra cosa taglia.

- A non annullava la scultura: Blender non registra nella cronologia gli operatori chiamati da Python, a meno che la chiamata non lo chieda. I tocchi e i tagli della VR non diventavano passi di annulla, e A annullava passi vecchi che non c'entravano. Ora ogni tocco e ogni taglio e' un passo, e A annulla l'ultimo tratto o l'ultimo taglio.
- La lama mostra dove taglia l'oggetto (sezione gialla, piena dove si vede e leggera attraverso la mesh) e quale parte cambiera' (spigoli rossi del riquadro dell'oggetto da quel lato).

## 0.5.0
Pannello con le icone di Blender, attaccato al polso, e strumenti a lama.

- Pannello con le anteprime dei pennelli di Blender e le icone degli strumenti. Fila degli strumenti: Brush, Line Project, Line Trim, Line Mask, "All brushes".
- "All brushes" allarga il pannello: schede come nello scaffale di Blender (Add & Subtract, Contrast, Transform, Utilities, Paint) con tutti i pennelli Essentials, tranne quelli di simulazione del tessuto.
- Il pannello e' attaccato al polso: segue posizione e rotazione della mano invece di girarsi verso la testa.
- Raggio del pennello giusto anche sugli oggetti scalati: prima, su un oggetto rimpicciolito a meta', il pennello agiva su meta' del cerchio (e quindi anche con meno forza).
- Line Project, Line Trim e Line Mask con il controller come lama: il piano passa per il raggio del controller e per il suo "su"; tieni premuto il grilletto per vedere la lama accesa, rilascia per tagliare. Il lato che cambia e' quello a destra del controller (le tacche sul piano lo indicano): ruota il polso per cambiare lato. A annulla un taglio.

## 0.4.0
Menu sul polso e disegno piu' pulito.

- Pannello sul polso sinistro: si apre girando il palmo sinistro verso di te (resta finche' lo tieni girato) o con B sinistro (resta aperto finche' non lo ripremi). Si usa con il raggio della mano destra e il grilletto.
- Nel pannello: 12 pennelli preferiti, raggio e forza come cursori, direzione del pennello (Add/Subtract, Inflate/Deflate...), simmetria X/Y/Z, passaggio tra modalita' oggetto e scultura, fps.
- Annulla e ripeti restano su A e B destro (B sinistro ora apre il menu).
- Il pennello e' un cerchio appoggiato alla superficie, orientato come la superficie nel punto puntato, invece della sfera.
- Raggi dei controller e riquadri degli oggetti ora spariscono dietro gli oggetti; il cerchio del pennello e il pannello restano sempre visibili.
- Scritta piccola sopra il controller sinistro in scultura: pennello, raggio, fps.
- Simulatore: M = B (con Tab sulla mano sinistra apre il menu).

## 0.3.2
Pennelli che mancavano e presa dell'oggetto in scultura.

- Clay Strips, Flatten/Fill/Scrape (tipo Plane), Pinch, Multiplane Scrape, Slide, Paint e Smear non facevano nulla: Blender salta il primo punto di ogni tratto o ha bisogno della direzione dal punto precedente, e ogni tocco VR era un tratto di un solo punto. Ora ricevono anche il punto precedente.
- Clay Thumb accumula argilla lungo il tratto (inclinazione che cresce, pressione mediata sugli ultimi 10 punti): ogni tocco VR ora porta con se' un "riscaldamento" sul punto precedente che riproduce in parte questo accumulo.
- In scultura il grip vicino all'oggetto lo prende in mano: lo sposti e lo ruoti; con la seconda mano lo scali. Lontano dall'oggetto il grip afferra il mondo come prima.
- Blender in scultura non registra gli spostamenti degli oggetti nella sua cronologia: A/B li annullano e ripetono dal registro VR. A mentre tieni l'oggetto annulla lo spostamento in corso.

## 0.3.1
Scultura che tocca davvero la superficie.

- Nella 0.3.0 il pennello era un punto 6 cm davanti al controller: dalla registrazione era quasi sempre a piu' di 10 cm dalla superficie (solo 80 frame su 8.647 a portata), quindi non scolpiva nulla. Ora il pennello va dove il raggio del controller colpisce la mesh, come il mouse sul PC: la sfera si appoggia sulla superficie (bianca), diventa rossa mentre scolpisci, grigia se il raggio non colpisce l'oggetto.
- Il punto esatto lo calcola Blender per ogni tocco (stessa ricerca della superficie che usa con il mouse).
- Raggio iniziale 5 cm.

## 0.3.0
Scultura in VR, prototipo.

- Metti un oggetto in modalita' scultura (in Blender, sul PC: Ctrl+Tab o il menu delle modalita') e avvia la sessione VR. Grilletto: scolpisci con il pennello attivo di Blender, nel punto davanti al controller (sfera bianca, rossa mentre scolpisci). La pressione del grilletto decide la forza (se il pennello usa la pressione).
- Stick destro su/giu': raggio del pennello, in centimetri reali (resta uguale anche se scali il mondo).
- A annulla tutto l'ultimo tratto in un colpo, B lo ripete. Durante la sessione VR la cronologia di annulla di Blender sale a 256 passi (ogni tocco del pennello e' un passo), poi torna com'era.
- In modalita' scultura il grip non prende gli oggetti: afferra sempre il mondo.
- Nel simulatore la mano si appoggia sulla superficie sotto il mouse: si scolpisce con il tasto sinistro.
- Funzionano tutti i pennelli di Blender; Grab, Snake Hook e simili ricevono il movimento tra un frame e l'altro.

## 0.2.3
Scalare gli oggetti, non il mondo.

- Tieni un oggetto con una mano e premi il grip con l'altra (nel vuoto o sullo stesso oggetto): allargando e stringendo le mani lo scali, ruotandole lo giri, muovendole lo sposti. Vale per tutta la selezione presa. Un solo passo di annulla ("VR Transform").
- Il mondo con due mani ora si sposta e gira, ma non si scala piu'. Per riavere la scala del mondo: "Scale World" nel pannello.
- Se con la seconda mano tocchi un altro oggetto, prendi quello (come prima).
- Valori predefiniti presi dalle tue prove: Grab Boost 1,2 e Fly Speed 6,5.

## 0.2.2
Muoversi piu' lontano.

- Afferrare il mondo con una mano spostava troppo poco all'inizio: ora i movimenti veloci portano piu' lontano (fino a 6 volte), quelli lenti restano 1:1. Regolabile con "Grab Boost" nel pannello (0 = sempre 1:1).
- Stick sinistro: si vola avanti e indietro dove punta il controller sinistro, e di lato. Velocita' in "Fly Speed", in proporzione alla scala del mondo.
- La rotazione a scatti ora e' solo sullo stick destro.

## 0.2.1
Correzioni dopo la prima prova della 0.2.0.

- A e B (annulla e ripeti) facevano chiudere Blender: l'annulla veniva chiamato da un timer Python, e Blender subito dopo usava dati della scena non piu' validi. Ora A e B passano dal sistema di azioni VR di Blender, che gestisce l'annulla in modo sicuro. Se tieni un oggetto quando premi A o B, la presa si interrompe.
- Nel simulatore annulla e ripeti si fanno con Ctrl+Z e Ctrl+Shift+Z.

## 0.2.0
Fase 2, prima parte: muoversi nella scena e selezionare.

- Grip nel vuoto: afferri il mondo e lo sposti. Con due mani lo sposti, lo ruoti in orizzontale e lo scali.
- Stick a destra o a sinistra: rotazione a scatti di 30 gradi. Click dello stick: ritorno al punto di partenza.
- Grilletto su un oggetto: lo selezioni; tenendolo premuto lo trascini a distanza, e con lo stick su/giu' lo allontani o lo avvicini. Grilletto nel vuoto: deselezioni tutto.
- Grip vicino a un oggetto: lo prendi in mano. Se l'oggetto e' selezionato insieme ad altri, si sposta tutta la selezione.
- A annulla, B ripete.
- Riquadri colorati: giallo l'oggetto puntato, arancione i selezionati, verde quelli in mano; raggio viola quando tieni il mondo.
- Presa e raggio seguono la scala del mondo.
- Le registrazioni salvano anche la navigazione (formato 2).

## 0.1.0
Prima versione: le fondamenta.

- Set di azioni OpenXR proprio (Index, Touch, Vive; Steam Frame tramite la rimappatura di SteamVR).
- Afferra e sposta gli oggetti con il grip, vicino alla mano o puntandoli con il raggio. Ogni rilascio si annulla con Ctrl+Z.
- Raggi colorati nel visore e nella vista 3D, vibrazione quando afferri e rilasci.
- Simulatore con mouse e tastiera, registrazione di ogni sessione e replay.

Provata sullo Steam Frame (chiavetta, 72 Hz, Blender 5.2.0 su Windows): 10 prove su 10, circa 72 fps stabili, l'add-on usa 0,11 ms per frame.

Installazione: in Blender, Preferenze > Get Extensions > Install from Disk, scegli `vrmodeler-0.1.0.zip`.
