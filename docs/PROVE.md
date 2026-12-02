# Cosa provare (0.6.0)

Prima: salva il file. Per ogni punto: funziona / non funziona / cosa hai visto. Alla fine dimmi di leggere la registrazione.

## Pannello
1. Apri il menu sul polso: somiglia all'interfaccia di Blender? Si legge? Intestazione con Object/Sculpt/Edit, strumenti a sinistra, schede, barra di stato in basso.
2. Punta uno strumento della barra a sinistra: compare il nome accanto? Le icone si riconoscono?
3. In scultura: i pennelli funzionano come prima (preferiti, "All Brushes" con le schede, raggio, forza, direzione, X/Y/Z)? Le icone hanno lo sfondo giusto (non bianco)?

## Modalita' oggetto e modificatori
4. Object > Add Mesh: il cubo (e le altre primitive) compare davanti a te? A lo toglie?
5. Modifiers > Add Modifier > Subdivision: l'oggetto si arrotonda? Apri il modificatore con il triangolo e muovi "Levels". A rimette il valore di prima?
6. Mirror: cambia gli assi. Bevel: Width e Segments. Occhio, su/giu', applica, elimina: fanno quello che ti aspetti?
7. Remesh su un oggetto da scolpire: il "Voxel size" iniziale e' ragionevole per la grandezza dell'oggetto?

## Edit Mode
8. Edit dall'intestazione: vedi nel visore vertici e spigoli neri, selezionati arancioni? A ti riporta in modalita' oggetto?
9. Vertici/spigoli/facce (tre icone in alto a destra): puntando la mesh, l'elemento sotto il raggio si illumina di bianco?
10. Select: grilletto su un elemento lo seleziona, nel vuoto deseleziona. "Extend" ne aggiunge altri. All/None/Invert.
11. Move: grilletto su una faccia e muovi la mano, la faccia segue? Rilasci: A lo annulla in un passo?
12. Extrude Region su una faccia: esce una nuova parte mentre tiri? Inset e Bevel: il valore cambia allontanando la mano? Bevel con "Segments" piu' alto.
13. Scheda Mesh: Subdivide, Fill, Merge, Delete, Flip Normals... funzionano e A li annulla uno alla volta?
14. Grip in Edit Mode: prendi e ruoti l'oggetto intero (come in scultura)?
15. Fluidita': fps con il pannello aperto e in Edit Mode su una mesh di qualche migliaio di vertici.
