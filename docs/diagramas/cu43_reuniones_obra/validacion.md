# CU43 — Validación de diagramas

Fecha: 2026-12-10. Fuente: `scripts/generate_diagrams_cu43_cu44.py`.

## Archivos generados
| Tipo | Vertices/bloques | Enlaces/mensajes |
|---|---|---|
| robustez.drawio | 10 | 19 |
| analisis_clases.drawio | 10 (9 clases + 1 actor) | 12 |
| secuencia.drawio | 83 | 39 |
| comunicacion.drawio | 10 | 18 |

`matriz.csv`: 60 filas (robustez 19 + clases 12 + secuencia 29).
`messages.csv`: 18 mensajes de comunicación.

## Comprobaciones ejecutadas
7. `robustez.drawio`: regenerado con símbolos BCE UML editables
   (`umlActor`, `umlBoundary`, `umlControl`, `umlEntity`) y nombres separados.
   El validador encontró **21 vértices editables y 19 enlaces válidos**;
   `check_box_collisions.py` reportó **0 solapamientos**.
8. `robustez_encoded.txt`: generado como `mxGraphModel` URL-encoded para pegado
   o importación directa en diagrams.net.
1. `validate_drawio.py` sobre los cuatro `.drawio`: **PASS** en
   estructura XML y referencias fuente/destino; sin ids duplicados.
2. `check_box_collisions.py` sobre los cuatro `.drawio`:
   **0 solapamientos** de bounding boxes (el script no evalúa etiquetas ni render).
3. Render `.puml` → SVG con `plantuml.jar` (Java 21): **exit 0** en los cuatro
   archivos (robustez, análisis de clases, secuencia, comunicación).
4. Equivalencia `.puml` ↔ `.drawio`: mismos participantes, operaciones y mensajes
   generados desde la misma matriz de datos del script.

## Diferencias declaradas (puml ↔ drawio / convención)
- **Símbolos BCE:** PlantUML usa `boundary/control/entity` nativos; draw.io usa
  elipses coloreadas con estereotipo, siguiendo el ejemplo aprobado del kit
  (`assets/demo/robustez.drawio`). No se dibujan las barras/flecha ICONIX estrictas.
- **Actor en clases:** draw.io usa figura de actor (stickman); PlantUML lo
  representa como clase `«actor»` por limitación del lenguaje en diagramas de clase.
- **Numeración:** mensajes con numeración secuencial simple (1..29 / 1..18), no
  jerárquica anidada.
- **Activaciones:** las líneas de vida y mensajes son editables; no se añadieron
  barras de activación en la secuencia.
- **Robustez:** enlaces sin mensajes de respuesta ni controles hijos de validación,
  conforme a la regla del skill.

## No realizado (no se declara como validado)
- Revisión visual dentro de app.diagrams.net (no se abrió el editor).
- Revisión semántica humana final del CU.
- Ejecución de migraciones o escritura en base de datos.
