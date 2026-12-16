# VR Modeler (nome provvisorio)

Extension per Blender che porta la modellazione in VR. Versione 0.1.0: solo le fondamenta, cioe' l'infrastruttura su cui costruire gli strumenti. Pensata per lo Steam Frame in streaming dal PC con SteamVR, ma usa OpenXR e dovrebbe funzionare con qualunque visore che SteamVR supporta.

## Cosa fa (0.2.0)
- Durante una sessione VR legge visore e controller con un proprio set di azioni (Valve Index, Oculus Touch, HTC Vive; i controller del Frame arrivano tramite la rimappatura di SteamVR).
- Ci si muove nella scena afferrando il mondo, si selezionano e si spostano oggetti, da vicino o a distanza.
- Riquadri e raggi colorati nel visore e nella vista 3D, vibrazione quando afferri e rilasci.
- Simulatore con mouse e tastiera, registrazione di ogni sessione e replay.
- Nella vista 3D, in alto a sinistra: fps, tempi, scala del mondo.

## Comandi nel visore
| Comando | Cosa fa |
|---|---|
| Grip vicino a un oggetto | Lo prendi in mano; se e' selezionato con altri, prendi tutta la selezione |
| Grip nel vuoto | Afferri il mondo e lo sposti (con i movimenti veloci va piu' lontano: "Grab Boost"); con la destra, girare il controller gira la scena attorno all'oggetto selezionato o all'origine (croce gialla) |
| Grip nel vuoto con due mani | Sposti e ruoti (in orizzontale) il mondo; con "Scale World" anche lo scali |
| Grip con la seconda mano mentre tieni un oggetto | Scali, ruoti e sposti l'oggetto (o la selezione presa) con due mani |
| Grilletto su un oggetto | Lo selezioni; tenendo premuto lo trascini a distanza |
| Stick su/giu' mentre trascini | Allontani o avvicini l'oggetto (stick della mano che trascina) |
| Grilletto nel vuoto | Deselezioni tutto |
| Click dello stick destro | Gizmo di trasformazione sull'oggetto selezionato (Object Mode): locale, globale, spento; lo comandi puntandolo col controller |
| Click dello stick sinistro | Torni alla vista di partenza (davanti all'origine del mondo, rivolto verso il centro, scala 1:1) |
| A / B destro | Annulla / ripeti (se tieni un oggetto, la presa si interrompe; in scultura un tratto intero) |
| Y sinistro | Menu sul polso: tenuto, c'e' finche' lo tieni; un colpo breve lo fissa aperto (0.47.0, vedi sotto) |
| X sinistro (tenuto) | Invert: Clay e pennelli tolgono invece di aggiungere e viceversa (0.47.0) |

Nel pannello: "Grab Boost" (0 = mondo sempre 1:1 con la mano), "Scale World" (scala del mondo con due mani, spenta di default).

### Scultura (0.4.0, prototipo)
Metti un oggetto in modalita' scultura (dal menu sul polso o sul PC con Ctrl+Tab), poi in VR:

| Comando | Cosa fa |
|---|---|
| Grilletto | Scolpisci con il pennello attivo dove il raggio del controller colpisce la mesh (sulla mesh vedi il bordo dell'area toccata dal pennello: bianco, rosso mentre scolpisci; niente se manchi l'oggetto) |
| Stick destro su/giu' | Raggio del pennello |
| A / B | Annulla / ripeti l'ultimo tratto intero o l'ultimo spostamento dell'oggetto; mentre tieni l'oggetto, A lo rimette dov'era |
| Grip vicino all'oggetto | Lo prendi in mano: lo sposti e lo ruoti; con il grip dell'altra mano lo scali |
| Grip lontano dall'oggetto | Afferri il mondo |

### Menu sul polso (0.5.0)
Compare quando guardi il polso sinistro con il palmo verso di te (vedi sotto). Il pannello e' attaccato al controller sinistro e lo segue come un oggetto rigido. Punta con la mano destra e premi il grilletto.
- In scultura: strumenti (Clay, Brush, Line Project, Line Trim, Line Mask, Knife, Deform), tre pennelli (Clay Strips, Crease Sharp, Flatten/Contrast, dalla 0.47.0), raggio e forza (tieni premuto il grilletto e scorri), stabilizzatore del tratto, direzione del pennello (anche tenuta con un tasto: Smooth e Invert), simmetria X/Y/Z.
- Modalita': Object e Sculpt nell'intestazione (Edit Mode non e' piu' nel menu dalla 0.47.0).
- Annulla e ripeti non sono nel menu: A e B destro.

### Pannello in stile Blender (0.6.0, disposizione sostituita dalla 0.18.0)
In alto le modalita' (Object, Sculpt, Edit); a sinistra gli strumenti della modalita' (punta un'icona per leggerne il nome); sotto l'intestazione le impostazioni dello strumento; poi la pagina della modalita': Brushes e Mask in scultura, Mesh in Edit Mode, Object in modalita' oggetto. Images, Modifiers, Look e Settings sono a parte (vedi sotto). In basso modalita', oggetto e fps. Colori presi dal tema di Blender.

- Object: aggiunge primitive davanti a te (20 cm), Shade Smooth/Flat, Duplicate, Apply Scale.
- Modifiers: occhio, triangolo per aprire i parametri, su/giu', applica, elimina; "Add Modifier" per Subdivision, Mirror, Solidify, Bevel, Array, Remesh, Decimate, Smooth, Weld, Wireframe, Displace, Triangulate.

### Pannello (0.9.0)
- Schede verticali a destra come nelle Proprieta' di Blender, solo per la modalita' di lavoro: Brushes e Mask in scultura (Object ed Edit Mode hanno una pagina sola).
- In scultura, sempre in alto: raggio, forza, stabilizzatore, Voxel e Remesh, direzione e simmetria.
- Scheda Mask: Mask Brush, Line Mask, Clear, Invert, Fill, Smooth, Sharpen, Grow, Shrink, Contrast, Extract, Slice.
- Solo la mano destra ha il raggio e usa il grilletto.

### Menu e tasti (0.8.0)
- Il menu compare tenendo premuto Y sinistro (dalla 0.47.0; prima si apriva guardando il polso, ora spento di serie: vedi "Pannello a sguardo"). Un colpo breve lo fissa aperto, un secondo lo chiude; si chiude anche con la X in alto a destra.
- Scheda Settings: ad A, B, X e al click delle levette assegni un'azione dalla lista, oppure scegli l'azione e premi il tasto che vuoi. Iniziali: A destro annulla, B destro ripeti, X sinistro Invert (tenuto) e Y sinistro il menu (dalla 0.47.0: prima A e X annullavano), click sinistro vista iniziale, click destro gizmo di trasformazione (chi aveva ancora l'assegnazione di serie sul destro la trova cambiata una volta). Dalla 0.17.0 anche Y sinistro e' nella lista (di serie "Pin panel"). Li' scegli anche il contorno degli oggetti (angoli, scatola, niente).
- Delete nella scheda Object elimina gli oggetti selezionati.

### Collection nel pannello (0.19.0)
Sul lato destro del pannello, fra Modifiers e Look, c'e' una scheda per ogni collection della scena e sotto il "+" per crearne una nuova. Toccando una scheda si apre l'elenco degli oggetti: icona del tipo, nome (lo seleziona, in Object Mode), e occhio (visibile nella vista); l'occhio in cima alla card nasconde l'intera collection.
- L'occhio nella testata della collection nasconde o mostra la collection; sulla Scene Collection nasconde i suoi oggetti, su una collection esclusa o sotto una nascosta la riporta in vista.
- "Delete this collection" la elimina: gli oggetti e le collection figlie passano a quella sopra (non si perde niente, un passo di annulla); non si puo' sulla Scene Collection.
- "Move selection here" sposta gli oggetti selezionati nella collection; "New objects here" la rende attiva, cosi' le primitive aggiunte dal pannello finiscono li'.
- Oltre 8 oggetti si sfoglia con le frecce; oltre 4 collection l'ultima scheda ("More collections") fa scorrere l'elenco. Il pannello cresce fino a circa 40 cm per far stare le schede.

### Pannello nello stile dello schizzo (0.18.0)
Il pannello ha tre schede grandi a sinistra (Object, Edit, Sculpt) e quattro a destra (Images e Modifiers in alto, Look e Settings in basso); la scheda aperta si fonde con il corpo e il bordo la segue, con il colore della modalita' (arancio Object, blu Sculpt, verde Edit). Ogni pagina e' fatta di card con il titolo: in scultura "Tool" (strumenti, raggio, forza, stabilizzatore, direzione, Mirror X/Y/Z), "Brushes" (Favorites e All Brushes, sei tessere per riga) e "Remesh" (solo nella pagina Brushes); la pagina Mask ha le sue card; Edit ha Select, Tools e Operations; Object ha Add Mesh, Transform, Origin, Object, Boolean e Array.
- E' piu' largo di prima (41 cm con le schede): Settings > Panel position > Size lo riduce. In basso restano riga di stato, fps e la X.
- Gli angoli vuoti accanto alle schede non catturano il grilletto: sculpisce e seleziona come senza pannello.
- Sostituisce la disposizione descritta nelle sezioni 0.6.0 e 0.9.0 (intestazione in alto, barra degli strumenti a sinistra, schede verticali a destra); le funzioni sono le stesse.

### Pannello a sguardo (0.17.0)
Dalla 0.47.0 questo e' spento di serie (Settings > Panel position > Gaze angle = 0: il menu si apre con Y sinistro); se rimetti un angolo funziona cosi': il pannello compare quando guardi il polso sinistro con il palmo girato verso di te e sparisce quando guardi altrove. "Guardare" e' la direzione della testa (non degli occhi): dopo circa un quarto di secondo di sguardo sul punto dove sta il pannello si apre; dopo circa mezzo secondo che guardi altrove si chiude. Resta aperto mentre punti e mentre trascini un cursore. Non si apre se il palmo e' girato via da te o se tieni stretto il grip sinistro.
- Settings > Panel position > "Gaze angle": quanto devi guardare con precisione (30 gradi di partenza, da 5 a 60; 0 = non compare da solo).
- Y sinistro e' un tasto assegnabile come gli altri (riga "Left Y" in Settings). Dalla 0.47.0 di serie fa "Menu (hold)": tenuto mostra il pannello, un colpo breve lo tiene aperto dovunque guardi (un secondo colpo lo rilascia).
- La pallina nella mano sinistra non c'e' piu'. L'ancoraggio al controller e' lo stesso di prima.

### Lente topologica: gli spigoli veri intorno al pennello (0.16.0)
In scultura, la riga "Lens" della pagina Look (Off, Small, Medium, Large) disegna intorno alla punta del pennello gli spigoli veri della mesh: i quad restano quad, senza le diagonali dei triangoli. Serve a capire dove la mesh e' fitta o rada e che voxel dare al prossimo Remesh. E' spenta di partenza e la scelta si salva.
- Grandezza: 1,5, 2,5 o 4 volte il raggio del pennello; la rete sfuma verso il bordo. Con due pennelli (uno per mano) ci sono due reti. Si vede solo nel visore, non nella vista 3D del desktop.
- Si ricostruisce quando la punta esce dall'area gia' calcolata o la mesh cambia (anche scolpendo, con fino a un quarto di secondo di ritardo). Mostra al massimo 40.000 spigoli (se sono di piu' la rete si restringe) e non si disegna sopra i 600.000 vertici; le linee spariscono quando sullo schermo sono troppo piccole per essere lette.
- Mostra la mesh di base: modificatori, multires e chiavi di forma non cambiano le linee, e con la simmetria non c'e' una seconda rete dal lato specchiato.
- Con un tasto: in Settings assegna l'azione "Topology lens" (cicla Off, Small, Medium, Large; solo in scultura).

### Pagina Look: l'aspetto della scena nel visore (0.15.0)
Nell'intestazione del pannello, fra Modifiers e Settings, la scheda "Look" (sfera lucida) cambia come la scena si vede nel visore, senza toccare la vista 3D del desktop.
- View (Wire, Solid, Material), Light (Studio, MatCap, Flat) con le frecce per scegliere la luce o il MatCap (i "clay" per primi), World light (luce ferma nel mondo o che segue la testa, solo con Studio), Color (Material, Object, Single, Vertex), Cavity, Outline, X-ray, Floor e Reset look. Quello che non vale per la vista scelta e' grigio.
- Blender copia lo shading della vista 3D da cui hai avviato la sessione all'avvio e ogni volta che lo cambi dal desktop: in quei momenti la scelta della pagina viene sostituita. Non si salva fra una sessione e l'altra: per un aspetto che parte sempre uguale impostalo nella vista 3D prima di avviare il visore.

### Stabilizzatore del tratto (0.14.0)
In scultura, con lo strumento Brush, il cursore "Stabilizer" del pannello (sotto Radius e Strength) lega la punta del pennello alla punta del controller con una corda: da 2 mm a 8 cm, spento a sinistra, spento anche di partenza.
- Finche' la mano resta dentro la corda il pennello sta fermo; quando esce lo trascina, restando a quella distanza. Il tremito piu' piccolo della corda non arriva al tratto. Una linea azzurra va dal pennello alla punta del controller mentre scolpisci.
- Il prezzo e' il ritardo: il pennello sta sempre indietro di quanto e' lunga la corda e il tratto finisce dove e' lui, non dove hai lasciato la mano.
- Vale per i pennelli che disegnano lungo il percorso; i pennelli che trascinano la superficie (Grab, Snake Hook, Thumb, Elastic Deform, Pose, Rotate, Boundary, Cloth, Nudge) seguono la mano come prima. Il valore resta salvato. In Settings c'e' l'azione "Stabilizer" per un tasto: alterna spento e ultimo valore.

### Forme: palla e cubo da piazzare o trascinare (0.13.0)
Dalla 0.47.0 Shape si chiama Clay ed e' il primo strumento (vedi sotto: il filo e' diventato un volume traslucido). In scultura la seconda icona della barra era Shape. Davanti al controller destro (a 30 cm) compare una palla (tre cerchi) o un cubo (dodici spigoli) grande come il raggio del pennello, verde se aggiungi e rossa se togli.
- Grilletto premuto e rilasciato subito: la forma resta dove si trova. Grilletto tenuto mentre muovi la mano: lascia un tubo (rotondo con la palla, quadrato con il cubo); dalla 0.48.0 il tubo si applica mentre muovi (vedi "Clay a deposito continuo") e dalla 0.49.0, per l'aggiunta, cresce a ogni frame come volume (vedi "Clay a volume").
- Stick destro su e giu': grandezza. Nel pannello: Sphere / Cube e Add / Subtract. In Settings: azioni per i tasti (Shape tool, Add / Subtract, Sphere / Cube).
- La forma si unisce alla mesh (o ne toglie il volume) con un Boolean di Blender; A e B annullano e ripetono la forma intera. Con la simmetria della mesh attiva la forma si ripete sull'altro lato. Serve una mesh chiusa: se non lo e' compare una nota e non cambia niente.
- Le facce nuove sono piu' grossolane del resto (24 lati per giro): un Remesh le uniforma.

### Puntamento, voxel e colori (0.12.0)
- In scultura il puntamento vede subito le sporgenze che fai crescere (prima serviva un Remesh): ha un proprio indice dei triangoli, aggiornato a fine tratto.
- Il cursore Voxel dice la misura in millimetri o centimetri e quante facce fara' il Remesh (es. "Voxel 5.0 mm  ~48k faces"). Punta o trascina il cursore: nella scena compare un reticolo di 5x5x5 celle grandi come i voxel, con una cella gialla, attaccato all'ultimo punto scolpito.
- I pulsanti di modalita' hanno i loro colori: Object arancione, Sculpt blu, Edit verde.

### Sezione a parte: Images, Modifiers, Look, Settings (0.11.0, Look dalla 0.15.0)
- Nell'intestazione, accanto alla X e separate da Object, Sculpt, Edit, ci sono quattro pulsanti: Images (immagine), Modifiers (chiave inglese), Look (sfera lucida), Settings (ingranaggio). Premi un'icona: la sua pagina prende tutto il posto dell'area di lavoro. Premila di nuovo, oppure premi una modalita', per tornare a lavorare.
- Edit Mode: vertici, spigoli e facce sono nella riga sotto l'intestazione, con Extend, All, None, Invert.

### Pennello sulla mesh (0.11.0)
- In scultura vedi sulla mesh il bordo dell'area che il pennello tocca (dove la sfera del pennello, davanti al controller, taglia la superficie): bianco quando e' pronto, rosso durante il tratto. Si vede solo nel visore e non segue modificatori, multires e simmetria.

### Pannello fissato al controller (0.10.0)
- Il pannello segue il controller sinistro come se fosse attaccato: tienilo con il palmo verso di te e lo vedi a circa 55 cm. Se lo giri e lo guardi da dietro vedi una piastra scura, che non si preme.
- Settings > "Panel position": Depth, Height, Side, Tilt (inclina avanti e indietro), Turn (gira a sinistra e a destra, +/-45 gradi) e Size con i tasti - e +, "Reset position" per tornare ai valori iniziali. La scelta resta salvata.

### Immagini di riferimento (0.7.0)
Pagina "Images" del menu sul polso (icona immagine nell'intestazione): luoghi in alto (Home, Desktop, Pictures, Downloads, Documents, OneDrive, dischi), freccia per salire, cartelle e anteprime delle immagini, frecce in basso per le pagine. Tocca una cartella per entrarci, un'immagine per metterla davanti a te (30 cm). "A-Z" ordina per nome, "Newest" mette prima l'ultima immagine salvata. Poi la prendi con il grip come gli altri oggetti (anche mentre scolpisci o in Edit Mode) e la scali con due mani.

### Edit Mode (0.6.0, prima versione)
| Comando | Cosa fa |
|---|---|
| Icone vertice/spigolo/faccia in alto | Cosa scegli con il raggio (l'elemento puntato diventa bianco) |
| Select + grilletto | Seleziona l'elemento (con "Extend" lo aggiunge o lo toglie); nel vuoto deseleziona |
| Move / Extrude Region + grilletto | Prendi l'elemento (o la selezione) e lo sposti con la mano; Extrude prima estrude |
| Inset Faces / Bevel + grilletto | Allontana la mano per aumentare lo spessore; Bevel usa "Segments" |
| Scheda Mesh | Subdivide, Fill, Bridge Loops, Merge, Dissolve, Delete, Duplicate, Smooth, normali, Shade |
| A / B | Annulla / ripeti un'operazione alla volta |

### Smooth e Invert tenuti con un tasto (0.26.0)
In Settings > Controller shortcuts ci sono due azioni da assegnare a un tasto, che valgono solo finche' lo tieni premuto: "Smooth (hold)" (il pennello e' Smooth, al rilascio torna quello di prima; se c'e' un tratto in corso cambia al tratto dopo) e "Invert (hold)" (ogni colpo e' invertito, come con Ctrl in Blender: Draw scava, Inflate sgonfia; l'anello del pennello scambia verde e rosso, o diventa azzurro se il pennello non aggiunge ne' toglie). Di serie non hanno nessun tasto. "Brush direction" resta l'azione che alterna e lascia il cambiamento.

### Deform: curva, presa continua e vincolo Normal (0.27.0)
Nella pagina Deform c'e' una riga di opzioni nuova. "Falloff" cambia la curva con cui la geometria segue la mano: Smooth (di serie), Linear, Sharp (punta stretta), Round e Flat (tutto uguale con il bordo netto). "Continuous" e' la presa continua come lo Snake Hook: la sfera raccoglie la geometria che incontra mentre la sposti e la rotazione conta dall'ultimo spostamento. "Normal" vincola il movimento alla normale della superficie sotto la sfera quando premi (tira fuori o spingi dentro) e spegne la rotazione; se la direzione non e' chiara la presa e' libera e il pannello lo dice. Le opzioni valgono con maschera, vertici nascosti e simmetria. Su oggetti molto densi la presa continua costa di piu' (riscrive tutta la mesh a ogni passo).

### Salva, nuova versione ed Esporta (STL, GLB, OBJ) (0.28.0)
Nella pagina Settings, in cima, c'e' la scheda File: il nome del file aperto ("Not saved yet" se e' nuovo, con un asterisco se ci sono modifiche non salvate), **Save** (come Ctrl+S; un file nuovo va in Documenti\VR Modeler\model.blend), **Save new version** (una copia numerata `model_001.blend`, `model_002.blend`... e da li' lavori sulla nuova) e **Export selected** in **STL** (in millimetri, per gli slicer), **GLB** (in metri) e **OBJ**. L'esportazione scrive accanto al file .blend, prende gli oggetti selezionati (o quello attivo) e non sovrascrive mai: se il nome c'e' gia' aggiunge `_001`, `_002`. Save e Save new version si possono anche assegnare a un tasto in Settings > Controller shortcuts.

### Metro (righello fra due punti) (0.29.0)
Nella pagina Sculpt scegli lo strumento Metro (icona del righello): sulla superficie dell'oggetto, dove punta la mano destra, compare una piccola croce azzurra (grigia a 30 cm dalla mano se il raggio non colpisce niente). Tieni premuto il grilletto su un punto, trascina e rilascia sull'altro: resta un righello con una croce a ogni estremita' e a meta' strada un'etichetta con la distanza in linea retta ("12.3 cm", in metri da 100 cm in su); mentre trascini il numero cambia. Restano visibili fino a 8 righelli in Sculpt Mode (anche con altri strumenti); la pagina del Metro ha "Last", "Remove last" e "Clear all". I righelli non sono nel file e non si annullano: servono a guardare, non cambiano la scena. Un tocco involontario (meno di 2 mm) non lascia niente.

### Colore (pittura) (0.30.0)
Scegli un pennello Paint (per esempio Paint Soft) nella pagina Brushes: compare la scheda Color con il campione del colore attuale, i cursori Hue/Sat/Val, una tavolozza di 12 colori, **Fill all** (riempie tutta la mesh con quel colore, rispettando maschera e vertici nascosti, un solo passo di annulla) e **Show colors** (mostra nel visore i colori dei vertici invece del materiale; e' lo stesso interruttore di Look > Color). Il colore e' quello del pennello di Blender. In Settings > Controller shortcuts puoi dare a un pulsante l'azione **Pick color** (contagocce): punta il modello con la mano destra e prende il colore del punto colpito.

### Multires (livelli di dettaglio) (0.31.0)
Nella pagina Brushes, sotto Remesh, la scheda Multires: **Subdivide** (liscia) e **Keep shape** (la superficie resta dov'e') aggiungono un livello di dettaglio; con dei livelli ci sono **Sculpt n/N** e **View n/N** con - e + (Sculpt = quello che scolpisci, View = quello che vedi fuori da Sculpt Mode; abbassare non cancella il dettaglio). Il limite e' 2 milioni di facce. In Settings > Controller shortcuts puoi assegnare **Multires level +** e **Multires level -** per cambiare il livello Sculpt mentre scolpisci. Con un Multires sull'oggetto Shape, Knife, Bool +/-, Deform e Remesh dicono "Not with Multires levels".

### Dyntopo (topologia dinamica, sperimentale) (0.32.0)
Nella pagina Brushes, sotto Remesh, la scheda **Dyntopo (experimental)**: l'interruttore Dynamic topology e due metodi, **Constant** (lunghezza dei bordi in mm o cm) e **Brush** (percentuale del raggio del pennello). Dove scolpisci Blender aggiunge triangoli se la mesh si stira. Con Dyntopo acceso Deform, Knife, Shape, Bool, Remesh, Fill all, Pick color e Subdivide dicono "Turn off Dyntopo first"; con un Multires o con chiavi di forma non si accende. Sperimentale: non provato nel visore.

### Anello del pennello verde o rosso, con l'alone della forza (0.33.0)
L'anello del pennello sulla mesh e' **verde** se il pennello aggiunge materiale e **rosso** se ne toglie (Draw, Clay, Clay Strips, Blob, Layer, Crease, Inflate/Deflate); Invert li scambia. Gli altri pennelli (Smooth, Grab, Pinch...) hanno l'anello bianco. Al centro un alone morbido che si accende con la forza del pennello. Non provato nel visore.

### Piani della simmetria (0.34.0)
In Settings > Display l'interruttore **Mirror planes (X red, Y green, Z blue)** mostra, sull'origine dell'oggetto in Sculpt Mode o in Edit Mode, i tre piani e i tre assi della simmetria nei colori degli assi del tema di Blender; con la simmetria accesa su un asse il suo piano e' piu' evidente. Non provato nel visore.

### Il pennello sul lato specchiato (0.35.0)
Con la simmetria accesa (X, Y, Z dal pannello) l'anello del pennello compare anche sul lato specchiato: una copia piu' tenue, dello stesso colore e raggio, per ogni combinazione di assi accesi. Al massimo 8 anelli, e le copie solo sotto 300.000 vertici. Non serve l'interruttore dei piani. Non provato nel visore.

### Le forme in mano: Add e Subtract (0.36.0)
Nel pannello Object le forme sono icone. Premuta una forma resta ancorata alla mano destra come fantasma semitrasparente (verde = Add, rosso = Subtract), con il riquadro Add / Subtract nel pannello: il grilletto la aggiunge dove sta il fantasma, oppure la sottrae (Boolean Difference) agli oggetti che interseca, al massimo 8. Lo stick destro ne cambia la dimensione. Non provato nel visore.

### Anello e piani della simmetria (correzioni) (0.37.0)
Anello e piani della simmetria: l'alone al centro dell'anello e' largo quanto la forza (forza 1 = cerchio pieno); mentre scolpisci con il grilletto premuto l'anello si vede anche attraverso la geometria che cresce (solo la linea, piu' tenue). In Settings > Display ci sono due interruttori per i piani della simmetria: "Show mirror axes" (i tre piani, sempre) e "Light up the plane of an active symmetry" (l'alone di quelli accesi). Non provato nel visore.

### Translate (sposta, ruota, scala) (0.38.0)
Translate: nella pagina Object la scheda Transform ha Move, Rotate e Scale (icone di Blender) e un asse Free/X/Y/Z; con il grilletto destro l'oggetto selezionato (o un gruppo, attorno al suo centro) segue la mano, ruota come la mano o si ingrandisce se l'allontani. Un solo passo di annullamento per trascinata. Non provato nel visore.

### Navigazione con il Grab, analogici liberi (0.39.0)
Navigazione con il Grab: gli analogici non muovono piu' la scena. Il grip nel vuoto afferra la scena; con la destra la rotazione del controller (attorno alla verticale) la gira attorno all'oggetto selezionato o all'origine del mondo, come se tenessi l'oggetto in mano (controller antiorario visto dall'alto = camera oraria). Una croce gialla segna il centro. Non provato nel visore.

### Partenza dall'origine del mondo e origini degli oggetti (0.40.0)
La sessione parte sempre davanti all'origine del mondo in scala 1:1 (occhi a 80 cm dall'origine e 50 cm sopra: Settings > Start view regola i due numeri e "Go to the world origin" ci riporta, come il click dello stick). Nella pagina Object il modo Origin del Transform mette l'origine degli oggetti selezionati dove tieni la mano (grilletto), e la scheda Origin ha To Geometry (centro del riquadro) e To World Origin (sposta la selezione come gruppo sull'origine del mondo). Non provato nel visore.

### Add at world origin, partenza rivolta al centro, gizmo di trasformazione (0.41.0)
Add Mesh ha un pulsante **Add at world origin** (la forma scelta in 0, 0, 0). La sessione, oltre a partire davanti all'origine, gira la vista verso il centro del mondo misurando dove guardi (e la annulla se peggiora). Il **click dello stick destro** mostra il gizmo di trasformazione al centro dell'oggetto selezionato: frecce (sposta), anelli (ruota), cubetti (scala, quello centrale scala tutto), nei colori degli assi di Blender; l'interruttore e' anche nella scheda Transform. Non provato nel visore.

### Gizmo di trasformazione comandato puntando il controller (0.42.0)
Il gizmo di trasformazione si comanda **puntando il controller** alle sue parti (frecce, anelli, cubetti) da qualsiasi distanza; finche' e' acceso ha la priorita' sugli altri comandi del puntatore (con il raggio sul pannello vince il pannello). Non provato nel visore.

### Gizmo locale che segue l'oggetto (0.43.0)
Il gizmo di trasformazione usa gli **assi dell'oggetto** (Local) e **segue l'oggetto** mentre lo sposti, lo ruoti o lo scali. Il click dello stick destro gira fra **locale, globale e spento**; nella scheda Transform c'e' la riga Gizmo con Local e Global. Non provato nel visore.

### Pannellino dei tasti sulla mano (0.44.0)
Girando il controller destro verso il viso compare un **pannellino** con cosa fa ogni tasto adesso (stato del gizmo, blocco del pannello, "-" dove un tasto non serve nel modo corrente). Settings > Display: **Button hints at the right controller**. Non provato nel visore.

### Pennelli a sfera, distanza in Settings (0.45.0)
In scultura ogni pennello e' una **sfera davanti al controller destro**, a una distanza che scegli in **Settings > Brushes > Sphere distance** (10-80 cm, di serie 30; la stessa vale per Deform). L'effetto e' dato da dove la sfera taglia l'oggetto: sfiorarlo fa un'impronta piccola, avere il centro sulla superficie la fa grande quanto il raggio, e la linea di intersezione sulla mesh e' sempre visibile. In aria vedi la sfera, molto trasparente, verde se il pennello aggiunge e rossa se toglie. Non provato nel visore: il tocco vero di Blender non l'ho potuto vedere senza finestra.

### Sfera del pennello discreta (0.46.0)
La sfera del pennello e' molto trasparente, senza cerchi intorno, **verde** se il pennello aggiunge, **rossa** se toglie (quasi bianca per i pennelli senza segno) e non cambia colore premendo il grilletto; la linea di intersezione resta sull'oggetto. Non provato nel visore.

### Clay, menu a pulsante e controller nella scena (0.47.0)
- **Menu**: tieni premuto **Y sinistro** e il menu c'e' finche' lo tieni; un colpo breve lo fissa aperto, un secondo lo chiude. Guardare il polso non lo apre piu' di serie. Non c'e' piu' Edit Mode nel menu.
- **Pennelli**: Clay Strips, Crease Sharp, Flatten/Contrast, piu' lo strumento Deform.
- **Clay**: lo strumento principale (la vecchia Shape, per prima nella barra). Palla o cubo davanti al controller, volume traslucido verde (aggiunge) o rosso (toglie); si unisce con il Boolean (dalla 0.48.0 di continuo durante il tratto; dalla 0.49.0 l'aggiunta cresce come volume e il Boolean e' uno solo, al rilascio) e, con **Keep uniform** acceso (di serie), la mesh viene rifatta a maglie uniformi alla fine. **X sinistro tenuto** inverte aggiungi/togli (anche per i pennelli). Da zero: pagina Object, Add Mesh, **New Clay**.
- **Controller nella scena**: un cilindro schiacciato per mano, con due tasti e uno stick che si abbassano e diventano arancioni quando li premi o li muovi. Misure e disposizione sono una stima, non provate nel visore.

### Clay a deposito continuo (0.48.0)
Il Clay aggiunge di continuo mentre tieni premuto il grilletto: la prima impronta e' vera alla pressione e ogni 0,1 s circa (di piu' se la mesh e' pesante) il pezzo di tratto nuovo si unisce alla mesh. Il tubo traslucido davanti alla mano e' solo la parte non ancora applicata. Un tratto e' un solo passo di annulla (A destro); **Keep uniform** rifa la mesh una volta alla fine; **Single** (card Clay) mette una sola impronta per pressione; lo stabilizzatore delle Settings vale anche per il Clay. X sinistro tenuto toglie di continuo lungo il tratto. Non provato nel visore.

### Clay a volume (0.49.0)
Il Clay che aggiunge cresce a ogni frame mentre tieni premuto il grilletto, come in Substance: il tratto e' un volume di distanze (blocchi da 8 voxel) di cui si rifa la superficie solo dove cambia e che viene disegnato come materia piena; al rilascio diventa un solo Boolean con la mesh e un solo passo di annulla. Provato dall'utente nel visore per l'aggiunta ("funziona molto bene", 2026-12-12). Dalla 0.50.0 anche la cancellazione scava a ogni frame (vedi sotto); Single e il ripiego restano a pezzi.

### Cubo che ruota e cancellazione che scava (0.50.0)
Il cubo segue la rotazione del controller durante il tratto (a ogni frame la posa della mano entra nel volume, con impronte interpolate anche per la rotazione sul posto). Subtract e Invert scavano a ogni frame: mentre tieni premuto i vertici dell'oggetto che entrano nel volume di taglio vanno sulla sua superficie, e al rilascio tornano com'erano e un solo Boolean esatto fa il taglio (un solo passo di annulla). Se l'oggetto non si puo' scavare cosi' (mesh non chiusa, shape key, ecc.) resta il vecchio tratto a pezzi; Single e' invariato. La qualita' della vista dipende dalla densita' della mesh. Non provato nel visore.

### Oggetto come volume (sperimentale) (0.51.0)
Con l'interruttore **Object volume (experimental)** nelle Settings (spento di serie, cella fissa da 2 a 30 mm, solo con Keep uniform) l'oggetto diventa un campo di distanze tenuto in memoria fra un tratto e l'altro: Clay che aggiunge e Subtract scavano il campo e al rilascio la mesh e' riscritta dalla sua superficie, senza Boolean e senza Remesh a voxel (misurato senza visore: 18-81 ms al posto di 156-935 ms). Il campo si costruisce alla prima pressione (0,4-1,5 s). Gli oggetti con UV, colori, maschere, simmetria, scala negativa o mesh non chiusa sono rifiutati con una nota e vanno come nella 0.50.0. Bordo morbido e simmetria dal vivo non ci sono ancora. Non provato nel visore.

### Booleane (Bool +, Bool -, Intersect)
Nella pagina Object, card Boolean: seleziona un oggetto e premi Bool + per unirlo a un altro, Bool - per scavarvi l'altro, Intersect per tenere solo la parte in comune. L'altro oggetto e' un secondo oggetto selezionato oppure il piu' vicino (che si tocca o sta entro 10 cm); dopo l'operazione sparisce. L'oggetto selezionato tiene nome, collection e modificatori. Bool - e Intersect vogliono che si tocchino. Richiede mesh chiuse, senza shape key e non condivise. In Settings si possono assegnare Bool + e Bool - a un tasto dei controller. Un solo passo di annulla.

### Deform (sfera ancorata alla mano)
Nella pagina Sculpt scegli lo strumento Deform: davanti alla mano destra compare una sfera (azzurra se dentro c'e' geometria, grigia se e' vuota, verde mentre la tieni). Avvicinala alla parte da muovere, tieni premuto il grilletto e muovi la mano: la geometria dentro la sfera la segue in tutte le direzioni, piena al centro e sempre meno verso il bordo; rilascia per finire. Cursori: Radius (grandezza, anche con lo stick destro su/giu) e Strength (0,05-1,00); la distanza della sfera e' quella dei pennelli, in Settings > Brushes (10-80 cm, di serie 30). Rispetta maschera, vertici nascosti e simmetria. Un passo di annulla per presa. Segue anche la rotazione della mano (la geometria ruota intorno al centro della sfera; l'interruttore Rotation la spegne), fino a mezzo giro dal grilletto. Un solo oggetto con mesh senza shape key, sulla mesh di base (i modificatori non contano); non e' il pennello Grab di Blender (che muove solo nel piano della vista).

### Array (lineare e circolare)
Nella pagina Object, card Array: con un oggetto selezionato premi Linear per le copie in fila (cursori Count e Spacing, tasti X Y Z e Flip) o Circular per le copie su un anello o un arco (Count, Angle da 15 a 360 gradi, Radius in cm, asse e Flip; il centro dell'anello sta a distanza Radius dall'origine dell'oggetto, a sinistra per l'asse Z). I cursori cambiano le copie mentre trascini; Apply le rende geometria vera, Remove toglie l'array. E' un modificatore Array di Blender ("VRM Array", visibile anche nella pagina Modifiers); l'anello usa un Empty nascosto. Con scala non uniforme l'anello si deforma: usa prima Apply Scale. Un passo di annulla per pulsante e per trascinamento.

### Coltello (Knife)
In scultura Knife e' lo strumento prima di Deform. Tieni premuto il grilletto e disegna una curva in aria (a 30 cm dalla mano): la curva e' bianca e da lei parte un fascio luminoso azzurro perpendicolare al suo piano, in avanti e indietro. Rilascia e l'oggetto si divide in due pezzi chiusi lungo il fascio: l'originale resta in Sculpt Mode, il nuovo pezzo e' selezionato. Con una curva chiusa (torni vicino all'inizio) si ritaglia la parte dentro come pezzo a parte e nell'oggetto resta un foro. Richiede una mesh chiusa, senza shape key e non condivisa. Un solo passo di annulla.

### Strumenti a lama (Line Project, Line Trim, Line Mask)
Il raggio del controller e' la lama: il piano passa per il raggio e per il "su" del controller. Il piano si vede come una lastra traslucida con il bordo sfumato (arancione pronta, rossa armata): il piano di taglio e' infinito e non ha un bordo. Sull'oggetto vedi una banda gialla con un alone dove la lama lo attraversa (arancione acceso con il grilletto premuto) e la parte da un lato del piano appena rossa. Tieni premuto il grilletto (la lama si accende), rilascia per applicare. Il lato che cambia e' quello a destra del controller (la parte appena rossa): ruota il polso per scegliere l'altro lato. Line Project appiattisce su quel piano, Line Trim taglia via, Line Mask maschera.

La maschera si vede anche nel visore (parti mascherate piu' scure).

Colori: giallo l'oggetto puntato, arancione i selezionati, verde quelli in mano, raggio viola quando tieni il mondo.

## Installazione
Lo ZIP si scarica dalla pagina Releases del repository (https://github.com/LorenzoColuccia/BlenderVR/releases); le versioni in prova sono allegate ai controlli delle pull request.

1. Blender 5.2 LTS o successivo (il manifest richiede la 5.2.0; provato in background su 5.2.5 e, nella sessione VR, su 5.2.0).
2. Modifica > Preferenze > Get Extensions > menu in alto a destra > Install from Disk... > `vrmodeler-0.16.0.zip`.
3. Nella vista 3D premi N: scheda "VR Modeler".

Non serve l'add-on "VR Scene Inspection". Se e' attivo, durante la sessione vale il set di azioni di VR Modeler.

## Uso in VR (PC + Steam Frame)
1. In SteamVR: Impostazioni > OpenXR > imposta SteamVR come runtime OpenXR predefinito.
2. Frame collegato al PC (chiavetta), SteamVR aperto.
3. Scheda "VR Modeler" > Start VR Session.

## Simulatore
Scheda "VR Modeler" > Simulate Controllers, poi con il mouse sopra la vista 3D:
- mouse: punta il controller; rotella: avvicina o allontana la mano; Ctrl+rotella: zoom della vista
- tasto sinistro: grilletto (seleziona, tenendo premuto trascina); tasto destro: grip (presa da vicino)
- Ctrl+Z / Ctrl+Shift+Z: annulla / ripeti (come sempre in Blender); S: click dello stick; M: tasto B (sulla mano sinistra, di serie il menu: tenuto lo mostra, un colpo breve lo fissa); Tab: cambia mano; Esc: chiude il simulatore
- Nel simulatore non ci si muove nella scena: la navigazione funziona solo in VR.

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
