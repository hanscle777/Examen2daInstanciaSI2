# CU44 — Gestionar planes de cuotas y cobros de unidades inmobiliarias

## Alcance modelado
Un solo diagrama por tipo, cubriendo catálogos, resumen de cartera,
listar/filtrar, ver cronograma, crear plan, registrar cobro (total/parcial) y
anular plan. Se incluye la consulta del cliente sobre sus propios planes.

## Arquitectura de referencia (aprobación previa aplicable)
`Angular (páginas + servicios) → FastAPI routes → services → repos → PostgreSQL`,
multi-tenant por JWT, según `AGENTS.md` y `docs/ARQUITECTURA_Y_PATRONES.md`.

| Rol UML | Correspondencia |
|---|---|
| Actor | Administrador / Jefe de Obra (gestión); Cliente (solo lectura propia) |
| Boundary | `pages/planes-pago/planes-pago.ts` y su plantilla |
| Control | `services/plan_pago_services.py` (split consulta / gestión) |
| Entity | `t_plan_pago_unidad`, `t_cuota_unidad`, `t_unidad_construccion`, `t_crm_cliente`, `t_usuario`, `t_bitacora` |

## Reglas de dominio modeladas
- Aritmética `Decimal(15,2)` con ajuste de centavos en la última cuota.
- Un plan `ACTIVO|COMPLETADO` por unidad (índice único parcial).
- Cobro ≤ saldo; cierre automático al 100 %.
- Anulación solo si no existen cobros; cuotas con `ON DELETE CASCADE`.
- `VENCIDA` es estado derivado en lectura (`_enriquecer_plan`), no persistido.
- `CLIENTE` solo lectura de sus planes (`obtener_id_cliente_por_usuario_empresa`).

## Supuestos y decisiones (fuera del lienzo)
| Elemento | Clasificación | Justificación |
|---|---|---|
| `validar_usuario_cobro()` | PROPUESTO | El servicio toma el usuario del JWT; no hay función de repositorio explícita. |
| `ClienteCRM` como entidad | CONFIRMADO | `t_crm_cliente` + `crm_repos.obtener_id_cliente_por_usuario_empresa`. |
| `saldoPendiente()` / `estaEnMora()` / `saldo()` / `estadoEfectivo()` | INFERIDO | Operaciones conceptuales coherentes con las reglas del servicio. |
| Adornos BCE en draw.io | INFERIDO | Elipses con color/estereotipo según el ejemplo aprobado del kit; divergencia declarada en `validacion.md`. |
| Migración `20261210_cu44_planes_pago_unidades.sql` | PREPARADA | El diagrama no acredita que esté aplicada en la base. |

## Archivos
`robustez.puml/.drawio`, `analisis_clases.puml/.drawio`, `secuencia.puml/.drawio`,
`comunicacion.puml/.drawio`, `matriz.csv`, `messages.csv`, este documento y
`validacion.md`. Generados por `scripts/generate_diagrams_cu43_cu44.py`.
