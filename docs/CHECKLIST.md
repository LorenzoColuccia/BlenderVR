# Checklist

Aggiornata il 2026-12-17 (0.50.0 unita in `main`, 0.51.0 in prova nella pull request #51). `[x]` = fatto e provato con i test; `[ ]` = da fare o in attesa. "Nel visore" lo scrivo solo quando lo hai provato tu: l'elenco delle prove per versione e' in `docs/PROVE.md` e in `docs/STATO.md` (Non ancora provato).

## Richieste del 2026-12-05 (le sette)
- [x] 7. Anello del pennello verde se aggiunge e rosso se toglie, con un alone al centro che segue la forza (0.33.0; dalla 0.37.0 forza 1 = cerchio pieno)
- [x] 1. Assi e piani della simmetria dell'oggetto in Settings, nei colori di Blender (0.34.0; dalla 0.37.0 due interruttori: assi e alone)
- [x] 2. Con la simmetria accesa, mostrare dove agisce il pennello sul lato specchiato (0.35.0)
- [x] 3. Pannello Object: forme come icone, ancorate alla mano destra con Add e Subtract (0.36.0)
- [x] 4. Comando Translate: spostare, ruotare e scalare l'oggetto selezionato, con assi bloccabili (0.38.0)
- [ ] 6. Togliere dai pennelli il Grab (non ha senso in VR) e metterci il Deform. **In pausa: stai studiando quali pennelli standard di Blender servono in VR** (il Grab e' nei preferiti di `sculptpage.py`). Non tocco i pennelli finche' non torni con l'elenco
- [x] 5. ~~Mirror a livello di collection~~ **Annullata da te (2026-12-05 16:53): dimenticata**

## Richieste del 2026-12-05 (17:31)
- [x] Navigazione solo con il Grab: analogici liberi, grip nel vuoto sposta la scena, la rotazione del controller destro la gira attorno all'oggetto selezionato o all'origine (0.39.0)

## Richieste del 2026-12-05 (17:50 e 17:55): origini, relazioni, centro della scena
- [x] La sessione parte sempre davanti all'origine del mondo, scala 1:1 (0.40.0); distanza e altezza regolabili in Settings > Start view; "Go to the world origin" e click dello stick tornano li'
- [x] Origini: Transform > Origin (l'origine alla mano) e Object > Origin (To Geometry, To World Origin) (0.40.0)
- [x] Genitori scritti prima dei figli nelle pose (0.40.0; difetto provato in Blender vero)
- [ ] Relazioni fra oggetti: mostrare genitore e figli nella lista, Parent e Unparent senza spostare. **Proposta, non fatta**
- [ ] "Aggiungi al centro" per le nuove forme. **Proposta, non fatta**

## Richieste del 2026-12-05 (18:41): Add at origin, direzione di partenza, gizmo
- [x] Pulsante "Add at world origin" nella scheda Add Mesh (0.41.0)
- [x] All'avvio la vista guarda il centro del mondo: direzione misurata e corretta, annullata se peggiora (0.41.0; il segno non e' provato nel visore)
- [x] Click dello stick destro = gizmo di trasformazione stile Blender al centro dell'oggetto: frecce, anelli, cubetti, cubetto centrale (0.41.0)
- [ ] Gizmo con gli assi dell'oggetto (Local) e scatto a passi: **non fatti**, aspetto che tu provi il gizmo

## Da discutere (19:31)
- [x] Pannellino ancorato alla mano che mostra cosa fanno i tasti (0.44.0, scelto: solo il pannellino)
- [ ] Tasti che fanno cose diverse per modalita' (Object/Sculpt/Edit): non fatto, deciso di non farlo ora
## Richiesta del 2026-12-05 (20:27)
- [x] Ogni pennello come Deform: sfera davanti al controller, l'intersezione con l'oggetto dice la grandezza dell'effetto, linea di intersezione sempre visibile, distanza nelle Settings (0.45.0; il tocco vero di Blender non e' provato)

## Richiesta del 2026-12-16 (23:49)
- [x] "Ok, vai, la risoluzione e' una impostazione fissata": l'oggetto come volume di distanze, dietro un interruttore sperimentale nelle Settings (spento di serie, solo con Keep uniform), con la dimensione della cella fissa da 2 a 30 mm (0.51.0; non provato nel visore)
- [x] Aggiunta e sottrazione lavorano sul campo dell'oggetto e al rilascio la mesh e' riscritta dalla sua superficie, senza Boolean e senza Remesh (misurato senza visore: 18-81 ms al posto di 156-935 ms; prima pressione 0,4-1,5 s)
- [x] Gli oggetti che non si possono convertire (UV, colori, maschere, simmetria, scala negativa, mesh non chiusa, cella troppo fine) vanno come nella 0.50.0 con una nota che dice il motivo
- [ ] Non fatto: bordo morbido (restano pieghe), simmetria in tempo reale, conservare UV, colori e maschere, Pressure, Hardness

## Richiesta del 2026-12-12 (01:59)
- [x] "Funziona molto bene, cose da sistemare sono il subtract e il fatto che il cubo non segue la rotazione del controller": la 0.49.0 (aggiunta a volume) provata da te nel visore e giudicata buona
- [x] Il cubo segue la rotazione del controller durante il tratto, con impronte interpolate anche per la rotazione sul posto (0.50.0; non provato nel visore)
- [x] Subtract e Invert scavano a ogni frame: i vertici dell'oggetto vanno sulla superficie del volume di taglio, al rilascio tornano com'erano e un solo Boolean esatto fa il taglio; ripiego a pezzi se l'oggetto non si puo' scavare (0.50.0; non provato nel visore; la qualita' della vista dipende dalla densita' della mesh)
- [ ] Non fatto: simmetria in tempo reale nella vista, bordo liscio dopo lo scavo, Pressure, Hardness

## Richiesta del 2026-12-12 (01:23)
- [x] "Credo che anche il metodo che usa Substance sia diverso": cercato come lavora (campo di distanze a blocchi 8x8x8, rimesh dei soli blocchi cambiati, calcolo asincrono) e rifatto il Clay che aggiunge cosi': volume del tratto in numpy che cresce a ogni frame, superficie rifatta solo dove cambia e disegnata come materia, un solo Boolean e un solo passo di annulla al rilascio (0.49.0; non provato nel visore)
- [x] La cancellazione a volume: fatta nella 0.50.0 spostando i vertici (vedi sopra)
- [ ] Non fatto: la fusione morbida con la mesh, la simmetria in tempo reale, Pressure e Hardness

## Richiesta del 2026-12-11 (00:14)
- [x] Il Clay come quello di Substance, che aggiunge di continuo: ora applica la materia mentre tieni il grilletto, a pezzi, con un solo passo di annulla per tratto (0.48.0; non provato nel visore)
- [x] Single come in Substance e stabilizzatore sul Clay (0.48.0)
- [ ] Non fatto, da decidere: Pressure (la grandezza dal grilletto), Hardness, altre forme, Erase come strumento separato

## Richiesta del 2026-12-10 (21:39)
- [x] Il menu compare premendo un pulsante (Y sinistro tenuto; un colpo breve lo fissa aperto) e non si apre piu' guardando il polso di serie (0.47.0)
- [x] Edit Mode tolto dal menu (barra delle modalita' e elenco dei tasti); il codice e i test restano (0.47.0)
- [x] Pennelli: solo Clay Strips, Crease Sharp, Flatten/Contrast, piu' Deform (0.47.0; i pennelli di pittura e la card Color non si raggiungono piu' dal pannello)
- [x] Clay tool: la vecchia Shape rifatta, primo strumento, volume traslucido, Boolean e rimesh uniforme (Keep uniform), New Clay per partire da zero (0.47.0; non provato nel visore)
- [x] Cambio aggiungi/togli con un tasto: X sinistro tenuto = Invert (0.47.0)
- [x] Controller nella scena: cilindro schiacciato con due tasti e uno stick per mano (0.47.0; disposizione e misure sono una stima, da confrontare con i controller veri)

## Dalle tue prove del 2026-12-05 (16:35)
- [x] Alone della forza: 1 corrisponde al cerchio pieno (0.37.0)
- [x] L'anello spariva sotto la geometria mentre si scolpisce: ora con il pennello premuto si vede anche attraverso la geometria, piu' tenue (0.37.0)
- [x] Piani fissi e aloni separati: "Show mirror axes" (i tre piani sempre) e "Light up the plane of an active symmetry" (l'alone di quelle accese) (0.37.0)
- [x] Questa checklist (0.37.0)

## In attesa di te
- [x] Quali pennelli tenere: scelti il 2026-12-10 (Clay Strips, Crease Sharp, Flatten/Contrast e Deform, 0.47.0)
- [x] Prove nel visore dalla 0.33.0 alla 0.50.0 (punti AA-AR in `docs/PROVE.md`): dichiarate fatte da te il 2026-12-16 ("ho provato gia' tutto"), senza il dettaglio per punto; prima ancora, le versioni elencate in `docs/STATO.md`
- [ ] Permesso di eseguire `tools/spikes/dyntopo_probe.py` (non l'ho mai eseguito)
- [ ] Domande vecchie: icona "monitor" delle collection, Turn contro roll, Left Y (ora il menu) e Left X (ora Invert)
- [ ] Le release le fai tu

## Fatto di recente (le altre versioni sono in `docs/ROADMAP.md` e `docs/CHANGELOG.md`)
- [x] 0.48.0 Clay a deposito continuo (pezzi durante il tratto, un passo di annulla per tratto, Single, stabilizzatore)
- [x] 0.47.0 menu con Y sinistro, niente Edit Mode, quattro pennelli, Clay tool con Invert su X sinistro e New Clay, controller nella scena
- [x] 0.46.0 sfera del pennello trasparente, senza cerchi, verde o rossa secondo il segno
- [x] 0.45.0 pennelli a sfera davanti al controller, distanza unica in Settings (anche per Deform)
- [x] 0.44.0 pannellino dei tasti sul controller destro (testo contestuale, assegnazioni invariate)
- [x] 0.43.0 gizmo in assi locali che segue l'oggetto, Globale come alternativa, click dello stick a tre stati
- [x] 0.42.0 gizmo comandato puntando il controller, con priorita' sugli altri comandi del puntatore
- [x] 0.41.0 Add at world origin, vista di partenza rivolta al centro, gizmo di trasformazione sul click dello stick destro
- [x] 0.40.0 partenza davanti all'origine del mondo in scala 1:1, scheda Start view, origini degli oggetti (modo Origin, To Geometry, To World Origin)
- [x] 0.39.0 navigazione con il Grab, analogici liberi, rotazione attorno all'oggetto selezionato o all'origine
- [x] 0.38.0 Translate: sposta, ruota e scala con il grilletto, assi X/Y/Z bloccabili
- [x] 0.37.0 alone a forza piena, anello visibile mentre si scolpisce, due interruttori per i piani, checklist
- [x] 0.36.0 forme come icone, in mano, con Add e Subtract
- [x] 0.35.0 anello anche sul lato specchiato
- [x] 0.34.0 piani della simmetria
- [x] 0.33.0 anello verde/rosso con alone
- [x] 0.32.0 Dyntopo sperimentale
- [x] 0.31.0 Multires
- [x] 0.30.0 Colore
- [x] 0.29.0 Metro (righello)
- [x] 0.28.0 Salva, Salva nuova versione, Esporta STL/GLB/OBJ
- [x] 0.27.0 Deform+ (curve, presa continua, vincolo Normal)
- [x] 0.26.0 Smooth e Invert tenuti
- [x] Miglioramenti dalla ricerca sui programmi simili: fatti tutti tranne i punti 7, 9 e 10, che hai escluso il 2026-12-04
- [x] Pull request #3-#36 unite in `main` il 2026-12-05 e #37-#50 il 2026-12-16 ("puoi unire", in ordine, CI verde su ognuna)
