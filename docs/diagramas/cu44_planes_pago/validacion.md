# CU44 — Validación de diagramas

Fecha: 2026-12-10. Fuente: `scripts/generate_diagrams_cu43_cu44.py`.

## Archivos generados
| Tipo | Vertices/bloques | Enlaces/mensajes |
|---|---|---|
| robustez.drawio | 13 | 24 |
| analisis_clases.drawio | 13 (11 clases + 2 actores) | 16 |
| secuencia.drawio | 119 | 56 |
| comunicacion.drawio | 13 | 24 |

`matriz.csv`: 83 filas (robustez 24 + clases 16 + secuencia 43).
`messages.csv`: 24 mensajes de comunicación.

## Comprobaciones ejecutadas
7. `robustez.drawio`: regenerado con símbolos BCE UML editables
   (`umlActor`, `umlBoundary`, `umlControl`, `umlEntity`) y nombres separados.
   El validador encontró **27 vértices editables y 24 enlaces válidos**;
   se corrigió la separación de las etiquetas `Usuario` y `Bitacora`.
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
  elipses coloreadas con estereotipo, siguiendo el ejemplo aprobado del kit.
- **Actores en clases:** draw.io usa stickman; PlantUML los representa como clases
  `«actor»` (`Administrador/Jefe de Obra` → panel; `Cliente` → cronograma).
- **Numeración:** mensajes con numeración secuencial simple (1..43 / 1..24), no
  jerárquica anidada.
- **Activaciones:** líneas de vida y mensajes editables; sin barras de activación.
- **Robustez:** sin mensajes de respuesta ni controles hijos de validación.

## No realizado (no se declara como validado)
- Revisión visual dentro de app.diagrams.net (no se abrió el editor).
- Revisión semántica humana final del CU.
- Ejecución de migraciones o escritura en base de datos.
