# Diagramas ICONIX/UML 2.5.1 — CU43 (Reuniones de Obra) y CU44 (Planes de Cuotas y Cobros)

**Fecha:** 2026-12-10
**Estado:** Generación y validación estructural completadas; revisión visual/semántica humana pendiente.
**Skills aplicadas:** `iconix-robustness-analysis`, `uml-class-analysis-2-5`, `uml-sequence-2-5`, `uml-communication-2-5` (kit `.agents/skills/uml-iconix-reusable-kit-v1`).

---

## 1. Solicitud y alcance

Generar, para los dos CU incorporados más recientemente, el juego completo de diagramas que exige el kit (un diagrama por CU y por tipo, con salidas `.puml` y `.drawio` editables):

1. **CU43 — Gestionar reuniones y minutas de obra.**
   - Operaciones: catálogos, listar/filtrar, ver detalle, crear, editar minuta y cambiar estado (abrir, cerrar, cancelar).
   - Máquina de estados: `PROGRAMADA → ABIERTA | CERRADA | CANCELADA`; `ABIERTA → CERRADA | CANCELADA`; `CERRADA`/`CANCELADA` finales.
   - Cierre exige acuerdos y persiste usuario/cierre.
2. **CU44 — Gestionar planes de cuotas y cobros de unidades.**
   - Operaciones: catálogos, resumen de cartera, listar/filtrar, ver cronograma, crear plan, registrar cobro (total/parcial) y anular plan.
   - Reglas: aritmética `Decimal(15,2)`, ajuste de centavos en la última cuota, un plan `ACTIVO|COMPLETADO` por unidad, cobro ≤ saldo, cierre automático al 100 %, anulación solo sin cobros, mora derivada `VENCIDA`.

Ambos CU están implementados en tres capas; los diagramas describen la implementación actual y completan operaciones funcionales con supuestos documentados fuera del lienzo.

## 2. Prerrequisitos verificados

- Esquemas base existentes: `obras.t_empresa`, `t_usuario`, `t_persona`, `t_obra`, `t_estructura_obra`, `t_unidad_construccion`, `t_crm_cliente`.
- CU43: `obras.t_reunion_obra` (`20261210_cu43_reuniones_obra.sql`).
- CU44: `obras.t_plan_pago_unidad` y `obras.t_cuota_unidad` (`20261210_cu44_planes_pago_unidades.sql`), con índice único parcial de plan activo y `ON DELETE CASCADE` de cuotas.
- Permisos JWT: empresa autorizada; `CLIENTE` denegado en CU43 y solo lectura de sus planes en CU44.
- Las migraciones están **preparadas**, no se ejecutan en esta tarea. Los diagramas no acreditan instalación en base.

## 3. Arquitectura aprobada (base de aprobación previa aplicable)

La arquitectura del proyecto está fijada en `AGENTS.md` y `docs/ARQUITECTURA_Y_PATRONES.md`: `Angular (páginas + servicios) → FastAPI routes → services → repos → PostgreSQL`, con aislamiento multi-tenant por JWT. Por ser una decisión de proyecto vigente, se usa como arquitectura aprobada para los cuatro tipos de diagrama, sin volver a preguntar.

Mapeo de roles en los diagramas:
- **Actor:** usuario de negocio (Jefe/Supervisor/Administrador de Empresa; Cliente en CU44).
- **Boundary:** acciones de la página Angular (`reuniones-obra.ts`, `planes-pago.ts`).
- **Control:** servicio backend (`reunion_obra_services.py`, `plan_pago_services.py`).
- **Entity:** modelo de dominio respaldado por tablas y funciones de repositorio.

## 4. Inventario de objetos (resumen)

### CU43
- Actores: Jefe/Supervisor de Obra, Administrador de Empresa.
- Boundaries: bandeja de reuniones, formulario de reunión, detalle de minuta.
- Controls: consulta de reuniones, gestión de reuniones.
- Entities: `ReunionObra`, `Obra`, `Usuario`, `Bitacora`.
- Funciones repos verificadas: `obtener_obra_con_empresa`, `generar_codigo_reunion`, `crear_reunion`, `obtener_reunion_por_id`, `listar_reuniones`, `actualizar_reunion`, `cambiar_estado_reunion`.

### CU44
- Actores: Administrador de Empresa/Jefe de Obra, Cliente (solo lectura propia).
- Boundaries: panel de planes/cartera, formulario de plan, cronograma de cuotas.
- Controls: consulta de planes, gestión de planes.
- Entities: `PlanPagoUnidad`, `CuotaUnidad`, `UnidadConstruccion`, `ClienteCRM`, `Usuario`, `Bitacora`.
- Funciones repos verificadas: `obtener_unidad_con_empresa`, `obtener_cliente_con_empresa`, `existe_plan_activo_unidad`, `generar_codigo_plan`, `crear_plan_con_cuotas`, `obtener_plan_por_id`, `listar_planes`, `registrar_cobro_cuota_transaccional`, `anular_plan_transaccional`.
- Funciones de dominio: `generar_cronograma_cuotas`, `_enriquecer_plan` (estado derivado `VENCIDA`), `_resolver_cliente_autenticado`.

## 5. Supuestos y decisiones (fuera del lienzo)

| Elemento | Clasificación | Justificación |
|---|---|---|
| `validar_usuario_cierre()` / `validar_usuario_cobro()` | PROPUESTO | El servicio toma `nro_usuario` del JWT sin función de repositorio explícita; se modela como responsabilidad del control. |
| Boundary names (`BandejaReuniones`, etc.) | INFERIDO | Se derivan de las acciones reales de las páginas Angular, no de clases formales. |
| `ClienteCRM` como entidad en CU44 | CONFIRMADO | `t_crm_cliente` + `crm_repos.obtener_id_cliente_por_usuario_empresa`. |
| Estado `VENCIDA` en cuotas | CONFIRMADO (derivado) | No se persiste; `_enriquecer_plan` lo calcula en lectura. |
| Adornos BCE (barras de boundary/entity, flecha de control) | INFERIDO | En draw.io se representan con estereotipos y elipses; se declara divergencia visual frente al símbolo ICONIX estricto. |

## 6. Entregables y ubicación

Por cada CU, en `docs/diagramas/<cu>/`:
- `robustez.puml` + `robustez.drawio`
- `analisis_clases.puml` + `analisis_clases.drawio`
- `secuencia.puml` + `secuencia.drawio`
- `comunicacion.puml` + `comunicacion.drawio`
- `matriz.csv`, `messages.csv`, `decisiones_y_supuestos.md`, `validacion.md`

Generador reproducible: `scripts/generate_diagrams_cu43_cu44.py`.

## 7. Validación ejecutada

1. `validate_drawio.py` en los 8 `.drawio`: PASS (estructura y referencias).
2. `check_box_collisions.py` en los 8 `.drawio`: 0 solapamientos de geometrías.
3. Render `.puml` → SVG con `plantuml.jar` (Java 21): exit 0 en los 8 archivos.
4. `matriz.csv` y `messages.csv` derivados de la misma matriz del generador
   (CU43: 60 filas / 18 mensajes; CU44: 83 filas / 24 mensajes).

Pendiente y declarado en cada `validacion.md`: revisión visual en diagrams.net,
revisión semántica humana y ejecución de migraciones/base de datos.
