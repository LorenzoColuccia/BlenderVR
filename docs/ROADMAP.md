# Roadmap

Ogni fase si chiude quando le prove nel visore della sua versione riescono. Le versioni escono come pull request: test automatici verdi, ZIP da provare, elenco di prove in `docs/PROVE.md`.

## Fase 1: fondamenta (0.1.0) - fatta
Nucleo testabile senza Blender, set di azioni OpenXR, ciclo per frame, comandi con annulla, afferra e sposta, simulatore, registrazione e replay, test automatici.
Esito: 10 prove su 10 nel visore (Steam Frame, 72 Hz), add-on a 0,11 ms per frame.

## Fase 2: interazione di base
- 0.2.0 (in prova): muoversi nella scena (presa del mondo con una e due mani: sposta, ruota, scala), rotazione a scatti, ritorno al punto di partenza; selezione con il grilletto e trascinamento a distanza; spostamento di tutta la selezione; annulla e ripeti dai controller; riquadri colorati sugli oggetti.
- Da decidere dopo le prove: aggiungere oggetti alla selezione (oggi solo da Blender o dal menu che verra').
- 0.3.0 (in prova): scultura in VR, prototipo. Grilletto sulla mesh in modalita' scultura = tratto con il pennello attivo di Blender; pressione dal grilletto; raggio in centimetri regolabile; vista del PC allineata per l'inizio del tratto; prova delle strade per l'annulla (E1).
- 0.3.1-0.3.2: scultura con il raggio, pennelli con direzione, presa dell'oggetto in scultura (provate nel visore).
- 0.5.0 (in prova): icone di Blender nel pannello, "All brushes" con le schede, pannello attaccato al polso, raggio corretto sugli oggetti scalati, Line Project/Trim/Mask con il controller come lama.
- 0.4.0 (provata nel visore): menu sul polso con testo nel visore (pennelli, raggio, forza, direzione, simmetria, modalita'); cerchio del pennello sulla superficie; raggi e riquadri nascosti dietro gli oggetti. Annulla/ripeti restano su A/B (D19).
Traguardo: 30 minuti di lavoro senza nausea ne' frustrazione, frame stabili alla frequenza del visore.

## Esperimento: scultura con i pennelli di Blender (fatto: E1 in `docs/ESPERIMENTI.md`)
Esito: si'. Un tratto per frame costa circa 0,3 ms anche su 160.000 vertici; il pennello numpy no (16 ms). Aperto: come annullare un tratto VR in un passo.

Pilotare `sculpt.brush_stroke` con punti 3D e pressione dal grilletto. Esito atteso: si' o no, con misure. Se no: pennelli propri per la bozza (numpy) o patch in C++. Dal sorgente di Blender: in modalita' scultura i passi del tratto usano direttamente la posizione 3D che passiamo; il raggio in unita' di scena ("locked size" = SCENE) non dipende dalla vista; solo l'inizio del tratto controlla con il mouse 2D che si sia sopra la mesh.

## Fase 3: interfaccia VR
- 0.6.0 (in prova): pannello in stile Blender (intestazione con le modalita', barra degli strumenti, schede, barra di stato, colori del tema), scheda dei modificatori.
- 0.7.0 (in prova): scheda "Images" con le cartelle del PC e le anteprime; immagini di riferimento messe davanti a te e prese con le mani.
- 0.8.0 (provata nel visore): scheda Settings con i tasti assegnabili, Delete e il contorno degli oggetti; il gesto dell'orologio per il menu non e' piaciuto ed e' stato sostituito nella 0.8.2 da Y sinistro o dal puntare la mano sinistra.
- 0.9.0 (in prova): schede verticali come le Proprieta', scheda Mask, Remesh nel pannello.
- 0.9.1 (in prova): analisi del progetto: ricerca degli oggetti con indice numerico, Edit Mode senza ricostruzioni inutili, errori che non fermano la sessione, immagini OneDrive solo online, annulla allineato a Blender.
- 0.10.0 (in prova): pannello fissato al controller sinistro, con posizione regolabile da Settings e retro scuro quando lo guardi da dietro.
- 0.11.0 (in prova): bordo del pennello sulla mesh (sfera che taglia la superficie) al posto del cerchio; Images, Modifiers e Settings in un blocco a parte nell'intestazione, separato dalla modalita' di lavoro.
- 0.12.0 (in prova): puntamento della scultura che vede subito le sporgenze (senza Remesh), voxel del Remesh in millimetri con facce attese e reticolo da vedere nella scena, colori dei pulsanti di modalita'.
- 0.13.0 (in prova): strumento Forme in scultura: palla o cubo in mano, piazzati con un clic o trascinati come un tubo, in aggiunta o in sottrazione, con la simmetria della mesh.
- 0.14.0 (in prova): stabilizzatore del tratto: una corda lega la punta del pennello alla mano e smorza il tremito (cursore nel pannello e azione per un tasto).
- 0.15.0 (in prova): pagina Look nel pannello: luce, MatCap, colore, cavita', contorno, raggi X e pavimento della vista nel visore (non tocca la vista 3D del desktop).
- 0.16.0 (in prova): lente topologica: gli spigoli veri della mesh (quad come quad) intorno alla punta del pennello, in tre grandezze (Look o tasto), per decidere dove serve piu' risoluzione.
- 0.17.0 (in prova): il pannello compare guardando il polso sinistro (angolo regolabile da Settings, 0 = spento); Left Y diventa un tasto assegnabile e di serie fa "Pin panel"; la pallina e' tolta.
- 0.18.0 (in prova): il pannello nello stile dello schizzo: schede grandi ai lati, colore per modalita', card con il titolo, bordo che segue la scheda aperta.
- 0.19.0 (in prova): le collection nel pannello: una scheda per collection a destra con il "+" per crearne, pagina con gli oggetti (selezione, occhio, fotocamera, sposta).
- 0.20.0 (in prova): il piano delle lame e' una lastra con il bordo sfumato e la parte attraversata e' evidenziata meglio.
- 0.21.0 (in prova): strumento Coltello: una curva in aria, un fascio luminoso perpendicolare e l'oggetto diviso in due pezzi chiusi (curva chiusa: si ritaglia la parte dentro).
- 0.22.0 (in prova): booleane fra oggetti: Bool +, Bool - e Intersect nella pagina Object (e Bool +/- assegnabili a un tasto), con il secondo oggetto selezionato o il piu' vicino.
- 0.23.0 (in prova): array lineare e circolare nella pagina Object: copie in fila o su un anello con un modificatore Array vivo, cursori per numero, distanza, angolo e raggio.
- 0.24.0 (in prova): pennello Deform: una sfera ancorata alla mano destra a distanza regolabile; la geometria dentro segue la mano mentre tieni il grilletto (cursori Radius, Distance e Strength).
- 0.25.1 (in prova, include 0.25.0): Deform con rotazione della mano; collection sistemate (occhio, pulsante elimina, niente camera di render); seconda rotazione "Turn" del pannello nelle impostazioni.
- 0.26.0 (in prova): Smooth e Invert tenuti: due azioni assegnabili in Settings che valgono solo finche' tieni premuto il tasto (Smooth cambia pennello, Invert scava o fa il contrario).
- 0.27.0 (in prova): Deform+: scelta della curva (Smooth, Linear, Sharp, Round, Flat), presa continua come lo Snake Hook (la sfera raccoglie geometria mentre si muove) e vincolo lungo la normale.
- 0.28.0 (in prova): Salva, Salva nuova versione ed Esporta STL/GLB/OBJ dalla pagina Settings (e Salva come azione per un tasto), senza togliere il visore.
- 0.29.0 (in prova): Metro: nuovo strumento di scultura, un righello fra due punti (sulla superficie o in aria) con la distanza in cm scritta a mezza via.
- 0.30.0 (in prova): Colore: con un pennello Paint la pagina Brushes mostra la scheda Color (tavolozza di 12, cursori Hue/Sat/Val, Fill all, Show colors) e un'azione 'Pick color' assegnabile che prende il colore dal modello.
- 0.31.0 (in prova): Multires: la scheda Multires nella pagina Brushes (Subdivide, Keep shape, livello Sculpt e View con - e +), due azioni assegnabili 'Multires level +/-', e Shape, Knife, Bool, Deform e Remesh che dicono 'Not with Multires levels' invece di fallire.
- 0.32.0 (in prova): Dyntopo (sperimentale): scheda Dyntopo nella pagina Brushes (interruttore, metodo Constant o Brush, lunghezza dei bordi o percentuale del pennello); con Dyntopo acceso Deform, Knife, Shape, Bool, Remesh, Fill color, Pick color e Subdivide dicono 'Turn off Dyntopo first'.
- 0.33.0 (in prova): anello del pennello verde se il pennello aggiunge materiale e rosso se ne toglie (l'inversione li scambia), con un alone al centro che segue la forza; i pennelli senza direzione restano bianchi.
- 0.34.0 (in prova): interruttore nelle impostazioni (Display) che mostra i tre piani e i tre assi dell'oggetto con i colori degli assi del tema di Blender; i piani con la simmetria accesa sono piu' evidenti.
- 0.35.0 (in prova): con la simmetria accesa l'anello del pennello compare anche dove agisce sul lato specchiato (una copia piu' tenue per ogni combinazione di assi accesi, fino a 7), con lo stesso colore e raggio.
- 0.36.0 (in prova): nel pannello Object le forme sono icone; premuta una forma resta ancorata alla mano destra come fantasma (verde = Add, rosso = Subtract) e il grilletto la aggiunge o la sottrae agli oggetti che interseca.
- 0.37.0 (in prova): alone della forza che arriva al cerchio con la forza 1; l'anello si vede anche attraverso la geometria mentre scolpisci; due interruttori (assi sempre / alone della simmetria accesa); `docs/CHECKLIST.md`.
- 0.38.0 (in prova): scheda Transform nella pagina Object: Move, Rotate, Scale come icone di Blender, asse Free/X/Y/Z, grilletto destro per trascinare, un solo passo di annullamento.
- 0.39.0 (in prova): analogici liberi (tolti il volo e il giro a scatti); il grip nel vuoto con la destra sposta la scena e la rotazione del controller la gira attorno all'oggetto selezionato o all'origine, con una croce gialla sul centro.
- 0.40.0 (in prova): la sessione VR parte sempre davanti all'origine del mondo in scala 1:1 (distanza e altezza regolabili in Settings > Start view); nella pagina Object il modo Origin del Transform e la scheda Origin (To Geometry, To World Origin).
- 0.41.0 (in prova): pulsante Add at world origin; la vista di partenza si gira verso il centro del mondo; click dello stick destro = gizmo di trasformazione stile Blender (frecce, anelli, cubetti) al centro dell'oggetto selezionato.
- 0.42.0 (in prova): il gizmo si comanda puntando il controller (raggio) alle sue parti; quando e' attivo ha la priorita' sugli altri comandi che usano il puntatore.
- 0.43.0 (in prova): il gizmo usa gli assi dell'oggetto (Local) e segue l'oggetto mentre lo sposti, lo giri o lo scali; Globale e' l'alternativa; il click dello stick destro gira fra locale, globale e spento.
- 0.44.0 (in prova): pannellino ancorato al controller destro che mostra cosa fa ogni tasto adesso (testo contestuale); si spegne da Settings.
- 0.45.0 (in prova): ogni pennello e' una sfera davanti al controller (distanza unica in Settings > Brushes, uguale a quella di Deform); l'effetto e' il cerchio dove la sfera taglia l'oggetto e la linea di intersezione si vede sempre.
- 0.46.0 (in prova): sfera del pennello molto trasparente, senza cerchi intorno, verde se il pennello aggiunge e rossa se toglie, uguale anche con il grilletto premuto.
- 0.47.0 (in prova): il menu si apre con Y sinistro (tenuto, o un colpo breve per fissarlo) e non ha piu' Edit Mode; Clay (la vecchia Shape) e' lo strumento principale, con volume traslucido, Boolean e rimesh uniforme, Invert su X sinistro e New Clay per partire da zero; pennelli ridotti a Clay Strips, Crease Sharp, Flatten/Contrast e Deform; i controller compaiono nella scena (cilindro schiacciato, due tasti, uno stick).
- 0.48.0 (in prova): il Clay aggiunge (o toglie) di continuo mentre tieni il grilletto, a pezzi uniti con il Boolean ogni 0,1 s o piu' se la mesh e' pesante; la parte non ancora applicata resta come anteprima traslucida; un solo passo di annulla per tratto; Single (un'impronta per pressione) e stabilizzatore.
- 0.49.0 (in prova): il Clay che aggiunge cresce a ogni frame come in Substance: un campo di distanze del tratto (blocchi da 8 voxel), la superficie rifatta solo nei blocchi cambiati e disegnata solida; al rilascio un solo Boolean con la mesh e un solo passo di annulla; provato dall'utente per l'aggiunta (la cancellazione e' stata rifatta nella 0.50.0).
- 0.50.0 (in prova): il cubo segue la rotazione del controller durante il tratto e il Subtract/Invert scava a ogni frame (i vertici dell'oggetto vanno sulla superficie del volume di taglio, al rilascio un solo Boolean esatto sulla mesh originale).
- 0.51.0 (in prova): l'oggetto diventa un campo di distanze tenuto in memoria fra un tratto e l'altro (interruttore sperimentale nelle Settings, cella fissa da 2 a 30 mm, solo con Keep uniform): aggiunta e sottrazione lavorano sul campo e al rilascio la mesh e' riscritta dalla sua superficie, senza Boolean e senza Remesh a voxel.
- Poi: inserimento numeri, menu radiali, piu' pagine delle Proprieta' (materiali, oggetto), opacita' e profondita' delle immagini dal visore.

## Fase 4: modellazione poligonale
- 0.6.0 (in prova): primitive, Edit Mode con selezione vertici/spigoli/facce, Move, Extrude Region, Inset, Bevel, operazioni della scheda Mesh.
- Poi: Loop Cut e selezione ad anello, Knife, rotazione e scala della selezione con il controller, simmetria e proporzionale, aggancio, misure.

## Decisioni prese
- 2026-12-01: la scultura ha la priorita' sulla modellazione poligonale; numpy ammesso.

## Decisioni aperte
- Nome dell'extension (il nome del repository resta BlenderVR).
