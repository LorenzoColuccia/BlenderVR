# Checklist

Aggiornata il 2026-12-05 (0.37.0). `[x]` = fatto e provato con i test; `[ ]` = da fare o in attesa. "Nel visore" lo scrivo solo quando lo hai provato tu: l'elenco delle prove per versione e' in `docs/PROVE.md` e in `docs/STATO.md` (Non ancora provato).

## Richieste del 2026-12-05 (le sette)
- [x] 7. Anello del pennello verde se aggiunge e rosso se toglie, con un alone al centro che segue la forza (0.33.0; dalla 0.37.0 forza 1 = cerchio pieno)
- [x] 1. Assi e piani della simmetria dell'oggetto in Settings, nei colori di Blender (0.34.0; dalla 0.37.0 due interruttori: assi e alone)
- [x] 2. Con la simmetria accesa, mostrare dove agisce il pennello sul lato specchiato (0.35.0)
- [x] 3. Pannello Object: forme come icone, ancorate alla mano destra con Add e Subtract (0.36.0)
- [ ] 4. Comando Translate: spostare, ruotare e scalare l'oggetto selezionato (prossima, 0.38.0)
- [ ] 6. Togliere "move" dai pennelli e metterci il Deform. **Aspetta la tua conferma.** Lettura proposta: il "Move" dell'Edit Mode (sposta i punti in modo rigido) diventa un Deform (spostamento morbido con le curve del Deform)
- [ ] 5. Mirror a livello di collection (tutti gli oggetti aggiunti alla collection sono specchiati). **Aspetta la tua conferma.** Lettura proposta: un modificatore Mirror su ogni oggetto della collection, assi scelti per collection, non distruttivo (alternativa: copie vere specchiate)

## Dalle tue prove del 2026-12-05 (16:35)
- [x] Alone della forza: 1 corrisponde al cerchio pieno (0.37.0)
- [x] L'anello spariva sotto la geometria mentre si scolpisce: ora con il pennello premuto si vede anche attraverso la geometria, piu' tenue (0.37.0)
- [x] Piani fissi e aloni separati: "Show mirror axes" (i tre piani sempre) e "Light up the plane of an active symmetry" (l'alone di quelle accese) (0.37.0)
- [x] Questa checklist (0.37.0)

## In attesa di te
- [ ] Rispondere sui punti 6 e 5 (letture sopra)
- [ ] Prove nel visore dalla 0.33.0 alla 0.37.0 (punti AA-AE in `docs/PROVE.md`); prima ancora, le versioni elencate in `docs/STATO.md`
- [ ] Permesso di eseguire `tools/spikes/dyntopo_probe.py` (non l'ho mai eseguito)
- [ ] Domande vecchie: icona "monitor" delle collection, Turn contro roll, Left Y di serie (Pin panel)
- [ ] Le release le fai tu

## Fatto di recente (le altre versioni sono in `docs/ROADMAP.md` e `docs/CHANGELOG.md`)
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
- [x] Pull request #3-#36 unite in `main` il 2026-12-05
