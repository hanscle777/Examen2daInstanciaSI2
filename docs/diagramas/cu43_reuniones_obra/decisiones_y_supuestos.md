# CU43 — Gestionar reuniones y minutas de obra

## Alcance modelado
Un solo diagrama por tipo, cubriendo todas las operaciones del CU: catálogos,
listar/filtrar, ver detalle, registrar reunión, editar minuta y cambiar estado
(abrir, cerrar, cancelar). No se divide por operación ni por CRUD.

## Arquitectura de referencia (aprobación previa aplicable)
`Angular (páginas + servicios) → FastAPI routes → services → repos → PostgreSQL`,
multi-tenant por JWT, según `AGENTS.md` y `docs/ARQUITECTURA_Y_PATRONES.md`.
No se vuelve a preguntar por ser decisión vigente del proyecto.

| Rol UML | Correspondencia |
|---|---|
| Actor | Jefe de Obra / Supervisor (Administrador de Empresa como contexto de autorización) |
| Boundary | `pages/reuniones-obra/reuniones-obra.ts` y su plantilla |
| Control | `services/reunion_obra_services.py` (split consulta / gestión) |
| Entity | `t_reunion_obra`, `t_obra`, `t_usuario`, `t_bitacora` |

## Inventario y trazabilidad
- Repos verificados: `obtener_obra_con_empresa`, `generar_codigo_reunion`,
  `crear_reunion`, `obtener_reunion_por_id`, `listar_reuniones`,
  `actualizar_reunion`, `cambiar_estado_reunion`, `registrar_bitacora`.
- Estados: `PROGRAMADA → ABIERTA | CERRADA | CANCELADA`;
  `ABIERTA → CERRADA | CANCELADA`. Cierre exige acuerdos.
- `CLIENTE` denegado en el CU.

## Supuestos y decisiones (fuera del lienzo)
| Elemento | Clasificación | Justificación |
|---|---|---|
| `validar_usuario_cierre()` | PROPUESTO | El servicio obtiene el usuario del JWT; no existe función de repositorio explícita. |
| `esEditable()` / `permiteTransicion()` | INFERIDO | Operaciones conceptuales derivadas de las reglas de estado del servicio. |
| Boundaries (`BandejaReuniones`, etc.) | INFERIDO | Derivados de las acciones reales de la página Angular. |
| Adornos BCE en draw.io (barras de boundary/entity, flecha de control) | INFERIDO | Se usan elipses con color/estereotipo, alineadas con el ejemplo aprobado del kit; divergencia declarada en `validacion.md`. |
| Migración `20261210_cu43_reuniones_obra.sql` | PREPARADA | El diagrama no acredita que esté aplicada en la base. |

## Archivos
`robustez.puml/.drawio`, `analisis_clases.puml/.drawio`, `secuencia.puml/.drawio`,
`comunicacion.puml/.drawio`, `matriz.csv`, `messages.csv`, este documento y
`validacion.md`. Generados por `scripts/generate_diagrams_cu43_cu44.py`.
