# Cosa provare (0.11.0, include 0.10.0, 0.9.1 e 0.9.0)

Prima: salva il file. Per ogni punto: numero e "ok" oppure cosa hai visto. Prima i punti B (bordo del pennello) e S (sezione a parte del pannello), nuovi della 0.11.0, poi i punti P (pannello fissato al controller, 0.10.0), poi quelli ancora aperti delle versioni precedenti.

B1. In scultura punta la mesh con il controller destro senza premere il grilletto: compare sulla superficie una linea bianca (il bordo di una sfera che taglia la mesh)? Segue la punta mentre muovi la mano, anche su superfici curve e spigolose? Si legge sia sulle zone chiare sia su quelle scure? Lo spessore va bene o e' troppo sottile o troppo spesso?
B2. Cambia il raggio con lo stick destro (su e giu'): la linea si allarga e si stringe subito? Corrisponde all'area che il pennello deforma (deformazione dentro la linea, niente fuori)? Prova Draw, Clay Strips, Smooth, Grab, Snake Hook e Inflate: la linea ha senso per tutti o per qualcuno l'area vera e' molto diversa?
B3. Premi il grilletto e fai un tratto: la linea diventa rossa? Mentre scolpisci resta visibile anche se la superficie si deforma (e' disegnata sulla mesh com'era a inizio tratto)? A fine tratto si riallinea alla mesh nuova? Vedi uno scatto a fine tratto? Dimmi quanti vertici ha la mesh (Statistics di Blender).
B4. Con la simmetria X attiva la linea compare solo dal lato che punti, non da quello specchiato: ti basta o la vuoi anche specchiata?
B5. Con il raggio piu' grande dell'oggetto, e con la punta fuori dall'oggetto, non compare niente: ti va bene o vuoi un segnale?
B6. Con una maschera sulla mesh, maschera e linea si leggono insieme? Con Line Project, Line Trim e Line Mask la linea gialla della lama e il lato rosso si vedono come prima?
B7. Mesh molto densa (centinaia di migliaia di vertici): gli fps in basso nel pannello sono come prima? Cambiano quando punti l'oggetto rispetto a quando punti nel vuoto?
B8. Rispetto al cerchio di prima, l'effetto del pennello si capisce meglio o peggio? Se non basta, dimmi cosa vorresti (per esempio schiarire la superficie dentro la linea).

S1. L'intestazione ha a sinistra Object, Sculpt, Edit e, a destra, in un blocco scuro a parte, immagine, chiave inglese e ingranaggio, poi la X? Le tre icone si riconoscono e si puntano comodamente (sono quadrati di 2,4 cm)?
S2. Premi l'ingranaggio: la pagina Settings prende tutto il posto (senza strumenti a sinistra e schede a destra) e l'icona resta evidenziata? Premila di nuovo: torni alla pagina di lavoro di prima, con lo stesso strumento e la stessa scheda? Lo stesso con Images e con Modifiers.
S3. Con una di queste pagine aperta premi Object, Sculpt o Edit: torni al lavoro? (Premendo la modalita' gia' attiva torni solo alla pagina di lavoro.)
S4. In Settings assegna a un tasto un'azione che cambia modalita' (per esempio X sinistro = Edit Mode) e usalo: la pagina Settings resta aperta?
S5. In Edit Mode vertici, spigoli e facce stanno nella riga sotto l'intestazione e funzionano come prima?
S6. In scultura le schede Brushes e Mask stanno a destra; in Object ed Edit Mode non ci sono schede. Ti manca qualcosa?
S7. La disposizione ti convince adesso? Se no, cosa cambieresti (per esempio le tre icone in una barra in basso o in un altro punto)? La posizione del pannello e' ancora quella della 0.10.0 (attaccato al controller): se dopo i punti P non ti convince, dimmi come la vorresti (piu' vicina, piu' bassa, piu' piccola...).

Pannello fissato al controller (0.10.0, ancora da provare):

P1. Tieni il controller sinistro come lo tieni di solito e apri il pannello (Y sinistro o pallina). Compare attaccato al controller, a una distanza comoda (circa 55 cm, non troppo vicino al viso)? Lo vedi tutto senza muovere troppo la testa?
P2. Muovi e ruota il controller sinistro: il pannello lo segue come se fosse attaccato, senza oscillare o spostarsi per conto suo? Muovi la testa: il pannello resta fermo rispetto alla mano?
P3. Puntare i pulsanti con la mano destra: e' piu' facile o piu' difficile di prima? I pulsanti restano evidenziati senza saltare da uno all'altro quando le mani tremano? La vibrazione e' una sola per pulsante?
P4. Gira il controller in modo da guardarlo da dietro: compare una piastra scura senza contenuto? Mentre e' cosi' il grilletto destro scolpisce (non preme niente)? Girandolo di nuovo verso di te il pannello torna?
P5. Pallina: con il pannello chiuso, punta la mano sinistra e premi il grilletto: si apre? A pannello aperto davanti a te la pallina non compare piu': per chiuderlo trovi comoda la X in alto a destra, oppure Y sinistro? Se vuoi ancora chiuderlo puntando la mano, dimmelo.
P6. Settings > "Panel position": punta il titolo, poi prova - e + di Depth, Height, Side, Tilt e Size. Il pannello si muove subito nel verso che ti aspetti (Depth + lo allontana da te, Height + lo alza, Side + lo sposta a destra, Tilt + inclina l'alto lontano da te, Size + lo ingrandisce)? Trovi una posizione che preferisci? Quali valori usi alla fine? (li leggo anche dalla registrazione)
P7. "Reset position" riporta i valori iniziali? Dopo aver chiuso e riaperto Blender e la sessione VR i tuoi valori ci sono ancora?
P8. Lavora un po' con il pannello aperto mentre scolpisci: ti disturba nella vista? Lo porti fuori dalla vista con la mano sinistra o preferiresti che sparisse da solo mentre scolpisci (dimmi quale)?
P9. Cambia scheda e modalita' (Brushes, Mask, Images, Settings): l'intestazione (modalita' e X) resta ferma rispetto al controller anche se la lunghezza del pannello cambia?

Precedenti, ancora da provare:

1. (sostituito da P1-P2)
2. La mano sinistra non ha piu' il raggio. Il suo grilletto non fa nulla. Il grip sinistro prende e muove ancora oggetti e mondo, e il ridimensionamento a due mani funziona?
3. Schede a destra: le icone si riconoscono? Puntandole compare il nome? Brushes e Mask in alto; Images, Modifiers, Settings piu' in basso.
4. Remesh: scegli un "Voxel" e premi "Remesh". Funziona? A lo annulla? Con un voxel molto piccolo compare il messaggio "Voxel too small" invece di bloccarsi?
5. Scheda Mask: Mask Brush e Line Mask; poi Clear, Invert, Fill, Smooth, Sharpen, Grow, Shrink, Contrast + e -: la maschera cambia e si vede nel visore? A annulla una alla volta?
6. Extract e Slice con una maschera: creano il nuovo pezzo? (Come in Blender, dopo ti trovi in modalita' oggetto con il pezzo nuovo selezionato.)
7. Fluidita': scolpisci su una mesh densa con e senza il pannello aperto e con una maschera presente. Va meglio di prima? Quanti fps vedi in basso nel pannello?
8. Durante una pennellata con la maschera presente: la maschera nel visore si aggiorna alla fine del tratto (prima si aggiornava durante): ti va bene cosi'?
9. Molti oggetti (una scena con 500 o piu'): gli fps con la mano vicino agli oggetti sono piu' alti di prima? Selezionare, prendere e muovere si comportano come prima (stesso oggetto evidenziato e preso)? Nascondi un oggetto con l'occhio: per un attimo (mezzo secondo) lo puoi ancora puntare, e poi no: ti va bene?
10. Edit Mode: fai Move, Extrude o Inset piu' volte e premi A (annulla) e B (ripeti): punti, spigoli e facce seguono subito la mesh? Niente scatti ogni due secondi?
11. Immagini su OneDrive: in una cartella OneDrive con un file "solo online" (icona nuvola, non scaricato) toccalo: compare "Online only (OneDrive)" e Blender non si blocca? Dopo averlo scaricato sul PC (tasto destro > "Mantieni sempre su questo dispositivo") si aggiunge alla scena?
12. Annulla: dopo molte azioni di fila (anche tratti di scultura), A annulla una azione alla volta e B la ripete, fino in fondo, senza pressioni a vuoto?
