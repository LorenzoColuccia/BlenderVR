# Esperimenti

## E1. Scultura con i pennelli di Blender (2026-12-01)
Sonda: `tools/spikes/sculpt_probe.py`, eseguita con il permesso dell'utente nel suo Blender 5.2.0 (Windows), in una scena temporanea poi cancellata. Pennello "Draw" dell'utente, raggio in unita' di scena (0,3 m di diametro), falloff a sfera, punti 3D passati a `sculpt.brush_stroke` (exec), senza visore.

| Vertici | Tratto di 20 punti | Un tratto per frame (min / mediana / max) | Pennello numpy per tocco |
|---|---|---|---|
| 10.242 | 1,85 ms | 0,25 / 0,30 / 0,39 ms | 0,95 ms |
| 40.962 | 1,89 ms | 0,26 / 0,34 / 0,51 ms | 3,9 ms |
| 163.842 | 2,47 ms | 0,29 / 0,37 / 2,01 ms | 15,7 ms |

- I pennelli di Blender funzionano con posizioni 3D e il loro costo per frame non cresce con la mesh (struttura a nodi di Blender). Il pennello numpy cresce in modo lineare: a 160.000 vertici supera il tempo di un frame.
- Vertici spostati: 329, 1.289 e 5.165 per il tratto lungo, simili per i tratti per frame: il pennello lavora davvero.
- Nessun crash; vista, pennello e scena dell'utente rimessi com'erano.

Dal sorgente di Blender (`paint_stroke.cc`, `sculpt.cc`, `sculpt_undo.cc`, `undo_system.cc`):
- Durante il tratto la scultura usa la posizione 3D passata; solo l'inizio del tratto controlla con il mouse 2D della vista che si sia sopra la mesh. In VR la vista del PC dovra' guardare il punto del pennello (vista allineata al controller o che segue il visore).
- Ogni chiamata a `brush_stroke` e' un tratto completo e quindi un passo di annulla. Un tratto per frame fa 70-140 passi al secondo: riempie la cronologia (32 passi di default) e Ctrl+Z annulla un tocco alla volta. Raggruppare i passi non funziona: un passo di scultura non finito viene cancellato dal successivo, e il raggruppamento per nome sostituisce il passo precedente.

Conclusione: strada 2 (pennelli di Blender) scelta per prestazioni e qualita'. Problema aperto: l'annulla. Strade possibili, da provare:
1. Spaziatura dei tocchi (un tocco ogni tanti millimetri di movimento) + passi di annulla aumentati durante la sessione VR + "annulla l'ultimo tratto VR" su A, che ripete l'annulla per il numero di tocchi del tratto (dal gestore eventi XR, mai da un timer).
2. Annulla proprio: posizioni dei vertici salvate a inizio tratto (numpy) e rimesse su A. Piu' controllabile, ma separato dalla cronologia di Blender.
3. Patch in C++ a Blender per tenere aperto un tratto tra un frame e l'altro (la soluzione pulita, eventualmente da proporre agli sviluppatori di Blender).
