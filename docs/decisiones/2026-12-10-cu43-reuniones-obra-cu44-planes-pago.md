# Planificación y Decisión de Arquitectura: CU43 (Reuniones de Obra) y CU44 (Planes de Cuotas y Cobros de Unidades)

**Fecha:** 2026-12-10
**Estado:** Implementado y validado (migraciones SQL preparadas para aplicación controlada).

---

## 1. Solicitud, Alcance y Prerrequisitos

### 1.1 Solicitud
Planificar detalladamente (alcance, prerrequisitos, modelo de datos, reglas de negocio, seguridad multi-tenant y contratos) e implementar dos nuevos casos de uso en **OBRATEC**:

1. **CU43 — Gestionar reuniones y minutas de obra** (complejidad sencilla / 1 tabla).
2. **CU44 — Gestionar planes de cuotas y cobros de unidades inmobiliarias** (complejidad media / 2 tablas maestro-detalle con cálculos `Decimal` y máquina de estados).

### 1.2 Alcance funcional acordado

#### CU43 — Gestionar reuniones y minutas de obra
- Registro de comités y reuniones técnicas vinculadas a una obra (`obras.t_obra`): código correlativo opcional/autogenerado, título, tipo (`COMITE_OBRA`, `TECNICA`, `SEGURIDAD`, `COORDINACION`, `CIERRE`), fecha, hora de inicio opcional, ubicación, participantes, agenda, acuerdos/compromisos y observaciones.
- Consulta y filtrado por obra, estado, tipo de reunión, rango de fechas y texto libre.
- Edición de minutas mientras se encuentren en estado `PROGRAMADA` o `ABIERTA`.
- Máquina de estados explícita:
  - `PROGRAMADA -> ABIERTA | CERRADA | CANCELADA`
  - `ABIERTA -> CERRADA | CANCELADA`
  - `CERRADA` y `CANCELADA` son estados finales inmutables. Pasar a `CERRADA` exige acuerdos registrados y persiste usuario y marca temporal de cierre.

#### CU44 — Gestionar planes de cuotas y cobros de unidades inmobiliarias
- Registro de un plan de financiamiento comercial entre una unidad (`obras.t_unidad_construccion`) y un cliente CRM (`obras.t_crm_cliente`) de la misma empresa: moneda (`BOB` o `USD`), `monto_total`, `cuota_inicial` (`>= 0` y `< monto_total`), `monto_financiado = monto_total - cuota_inicial`, `numero_cuotas` (`1..360`), `frecuencia` (`MENSUAL`, `QUINCENAL`, `TRIMESTRAL`) y `fecha_inicio` de la primera cuota.
- Generación determinista y transaccional del cronograma de cuotas en `obras.t_cuota_unidad` usando `Decimal(15, 2)` con ajuste exacto de centavos en la última cuota ($\sum \text{cuota}_i = \text{monto\_financiado}$).
- Unicidad operativa: solo puede existir **un plan activo o completado por unidad** (índice único parcial `WHERE estado IN ('ACTIVO', 'COMPLETADO')`).
- Registro transaccional de cobros totales o parciales por cuota (`monto_abono <= saldo_cuota`), persistiendo método de pago (`TRANSFERENCIA`, `EFECTIVO`, `CHEQUE`, `TARJETA`, `DEPOSITO`, `QR`), referencia/comprobante, observación, fecha de pago y usuario cobrador.
- Cierre automático del plan (`ACTIVO -> COMPLETADO`) cuando el 100 % de sus cuotas alcanza estado `PAGADA`.
- Detección derivada en lectura de cuotas en mora (`estado_efectivo = 'VENCIDA'` cuando el plan está `ACTIVO`, la cuota está `PENDIENTE` o `PARCIAL` y `fecha_vencimiento < hoy` en zona `America/La_Paz`), sin mutar filas fuera de transacciones de negocio.
- Anulación controlada (`ACTIVO -> ANULADO`): permitida únicamente cuando el plan no registra cobros aplicados (`total_cobrado_cuotas == 0`), exigiendo motivo de anulación y liberando la unidad para un nuevo plan.
- Consulta diferenciada por actor:
  - Roles de gestión/comerciales consultan planes, cronogramas y KPIs agregados por moneda (`BOB`/`USD`) sin mezclar divisas.
  - Rol `CLIENTE` consulta en modo de solo lectura exclusivamente sus propios planes y estado de cuenta (`id_cliente` resuelto desde el JWT mediante `crm_repos.obtener_id_cliente_por_usuario_empresa`).

### 1.3 Exclusiones explícitas (No-alcance)
- **No** se modifica `pago_routes.py` (CU37 pagos SaaS con Stripe Test), que es exclusivo para suscripciones de empresas constructoras.
- **No** se alteran contratos existentes de `comercializacion_routes.py` (CU31), `crm_routes.py` (CU21/CU30), `garantia_posventa_routes.py` (CU42) ni el cálculo existente del reporte `saldo_comercial` (CU27).
- **No** se ejecutan migraciones SQL automáticamente contra una base remota o productiva desconocida; los scripts quedan preparados e idempotentes en `backend/database/` para revisión y aplicación controlada.
- **Alcance de clientes UI:** Backend FastAPI + Frontend Web Angular (`AdminLayoutComponent`). Flutter móvil no sufre cambios ni rupturas de contratos existentes.

### 1.4 Prerrequisitos técnicos y de negocio
1. **Esquema base existente (`obras`):** Tablas `t_empresa`, `t_usuario`, `t_persona`, `t_rol`, `t_obra`, `t_estructura_obra`, `t_unidad_construccion`, `t_crm_cliente` y `t_crm_cliente_unidad`.
2. **Para CU43:** Existencia de al menos una obra registrada en la empresa del usuario autenticado.
3. **Para CU44:** Existencia de una unidad inmobiliaria perteneciente a una obra de la empresa y un cliente registrado en CRM (`t_crm_cliente`) de la misma empresa.
4. **Política comercial de suscripción (`suscripcion_policy.py` / `planes_catalog.py`):** Las nuevas rutas de escritura deben mapearse a módulos existentes configurables por plan (`reuniones-obra -> obras`, `planes-pago -> crm`) para respetar la barrera de modo solo lectura en suscripciones vencidas y permisos por plan.

---

## 2. Contexto Actual y Archivos Revisados

- [`docs/ARQUITECTURA_Y_PATRONES.md`](../ARQUITECTURA_Y_PATRONES.md)
- [`docs/ARQUITECTURA_BASE_DATOS.md`](../ARQUITECTURA_BASE_DATOS.md) y [`docs/BASE_DATOS_INVENTARIO.md`](../BASE_DATOS_INVENTARIO.md)
- Backend:
  - `backend/app/__init__.py`
  - `backend/app/classes/postgres.py`
  - `backend/app/utils/security.py`
  - `backend/app/services/planes_catalog.py` y `backend/app/services/suscripcion_policy.py`
  - `backend/app/repos/crm_repos.py`, `backend/app/repos/garantia_posventa_repos.py`, `backend/app/services/garantia_posventa_services.py`
- Frontend Angular:
  - `frontend/src/app/app.routes.ts`
  - `frontend/src/app/layouts/admin-layout/navegacion.ts`, `admin-layout.ts`, `admin-layout.spec.ts`
  - `frontend/src/app/services/auth.ts`, `contexto-operativo.ts`, `proyectos.ts`, `comercializacion.service.ts`, `posventa.service.ts`
  - `frontend/src/app/pages/posventa/*`

---

## 3. Patrones, Capas, Aislamiento Multi-Tenant y Permisos

### 3.1 Capas y patrones preservados
Se respeta estrictamente la arquitectura de tres capas:
`Angular (Pages + Services) -> FastAPI Routes -> Services (reglas, Decimal, RBAC, tenant, bitácora) -> Repos (SQL parametrizado psycopg2) -> PostgreSQL (obras)`

- **Service Layer:** Toda validación de negocio, máquina de estados, resolución de tenant y aritmética `Decimal` vive en `reunion_obra_services.py` y `plan_pago_services.py`.
- **Repository funcional:** SQL explícito parametrizado en `reunion_obra_repos.py` y `plan_pago_repos.py`. En CU44 las operaciones compuestas (creación de cabecera + *N* cuotas, registro de cobro + eventual cierre del plan, anulación de cabecera + cuotas) se ejecutan en **una única conexión y transacción** (`FOR UPDATE` en cobros/anulaciones y `commit` explícito al finalizar, con `rollback` automático en `close_connection()` ante cualquier excepción).

### 3.2 Matriz de autorización y aislamiento multi-tenant

| Módulo / Acción | `ADMINISTRADOR` (global) | `ADMINISTRADOR_EMPRESA` / `JEFE DE OBRA` / permisos equivalentes | `SUPERVISOR_OBRA` | `CLIENTE` | Trabajadores sin permiso |
| --- | --- | --- | --- | --- | --- |
| **CU43** Listar / Ver minuta | Global (filtrable por `id_empresa` / `id_obra`) | Solo obras de su `id_empresa` (JWT) | Solo obras de su `id_empresa` (JWT) | Denegado (`403`) | Denegado (`403`) |
| **CU43** Crear / Editar / Cambiar estado | Permitido (toma `id_empresa` real de la obra) | Solo obras de su `id_empresa` (JWT) | Solo obras de su `id_empresa` (JWT) | Denegado (`403`) | Denegado (`403`) |
| **CU44** Listar / Ver plan y resumen | Global (filtrable por `id_empresa`) | Solo planes de su `id_empresa` (JWT) | Solo lectura si posee permiso de obras/clientes en su `id_empresa` | **Solo sus propios planes** (`id_cliente` del JWT en su `id_empresa`) | Denegado (`403`) |
| **CU44** Crear plan / Registrar cobro / Anular | Permitido (valida misma empresa entre unidad y cliente) | Solo recursos de su `id_empresa` (JWT), validando unidad y cliente del mismo tenant | Denegado (`403`) salvo permiso comercial/costos explícito | Denegado (`403`) | Denegado (`403`) |

**Invariantes de seguridad aplicadas:**
1. La empresa seleccionada en la interfaz nunca sustituye `token['id_empresa']` para usuarios no globales.
2. En CU44, incluso cuando opera `ADMINISTRADOR` global, se valida que `unidad.id_empresa == cliente.id_empresa`, impidiendo asociaciones cruzadas entre tenants.
3. En `planes_catalog.py`, `modulo_ruta()` incorpora `'reuniones-obra': 'obras'` y `'planes-pago': 'crm'`.

---

## 4. Contratos HTTP y Modelo Persistente

### 4.1 Migraciones SQL preparadas (aditivas e idempotentes)
- `backend/database/20261210_cu43_reuniones_obra.sql`:
  - `obras.t_reunion_obra` con `CHECK` de tipos, estados, campos obligatorios no vacíos e índices por `(id_empresa, id_obra, fecha_reunion DESC)` y `(id_empresa, estado)`.
- `backend/database/20261210_cu44_planes_pago_unidades.sql`:
  - `obras.t_plan_pago_unidad` con `CHECK` monetarios (`monto_total > 0`, `cuota_inicial >= 0`, `cuota_inicial < monto_total`, `monto_financiado = monto_total - cuota_inicial`, `numero_cuotas BETWEEN 1 AND 360`), `CHECK` de moneda/frecuencia/estado e índice único parcial `uq_plan_pago_unidad_activo` sobre `(id_unidad) WHERE estado IN ('ACTIVO', 'COMPLETADO')`.
  - `obras.t_cuota_unidad` con `FK ON DELETE CASCADE` al plan, `UNIQUE (id_plan_pago, numero_cuota)` y `CHECK (monto_pagado >= 0 AND monto_pagado <= monto_programado)`.

### 4.2 Endpoints Backend
- **CU43 (`/api/reuniones-obra`):**
  - `GET /api/reuniones-obra/catalogos`
  - `GET /api/reuniones-obra`
  - `GET /api/reuniones-obra/{id_reunion}`
  - `POST /api/reuniones-obra`
  - `PUT /api/reuniones-obra/{id_reunion}`
  - `PATCH /api/reuniones-obra/{id_reunion}/estado`
- **CU44 (`/api/planes-pago`):**
  - `GET /api/planes-pago/catalogos`
  - `GET /api/planes-pago/resumen`
  - `GET /api/planes-pago`
  - `GET /api/planes-pago/{id_plan}`
  - `POST /api/planes-pago`
  - `POST /api/planes-pago/{id_plan}/cuotas/{id_cuota}/cobros`
  - `PATCH /api/planes-pago/{id_plan}/anular`

---

## 5. Plan de Validación

1. **Pruebas unitarias aisladas en Backend (`pytest`, sin escribir en base productiva):**
   - `backend/tests/test_cu43_reuniones_obra.py`: creación, autogeneración de código, aislamiento cross-tenant, rechazo a rol `CLIENTE`, edición bloqueada tras cierre, máquina de estados y exigencia de acuerdos al cerrar.
   - `backend/tests/test_cu44_planes_pago.py`: generación exacta de cuotas con `Decimal` (incluyendo divisiones inexactas como `1000.00 / 3` ajustadas a `333.33 + 333.33 + 333.34`), frecuencias mensual/quincenal/trimestral, rechazo de doble plan activo por unidad, rechazo de cruce de empresa unidad/cliente, cobros parciales y totales, cierre automático del plan al completar cuotas, estado derivado `VENCIDA`, bloqueo de anulación con cobros previos y aislamiento estricto para rol `CLIENTE`.
   - Regresión sobre `tests/test_security_rules.py` y `tests/test_cu42_garantias_posventa.py`.
2. **Pruebas y compilación en Frontend Angular:**
   - Specs unitarios de los nuevos componentes/servicios y verificación de `admin-layout.spec.ts` + `npm run build`.
3. **Actualización documental final:**
   - Completar la sección de resultados reales en este documento y registrar la actualización en `docs/ARQUITECTURA_Y_PATRONES.md`.

---

## 6. Implementación Final y Validación Realizada

### 6.1 Artefactos creados y actualizados
- **Migraciones SQL preparadas (no ejecutadas automáticamente):**
  - `backend/database/20261210_cu43_reuniones_obra.sql`
  - `backend/database/20261210_cu44_planes_pago_unidades.sql`
- **Backend FastAPI (tres capas + política de planes):**
  - `backend/app/repos/reunion_obra_repos.py`
  - `backend/app/services/reunion_obra_services.py`
  - `backend/app/routes/reunion_obra_routes.py`
  - `backend/app/repos/plan_pago_repos.py`
  - `backend/app/services/plan_pago_services.py`
  - `backend/app/routes/plan_pago_routes.py`
  - `backend/app/services/planes_catalog.py` (`reuniones-obra -> obras`, `planes-pago -> crm`)
  - `backend/app/__init__.py` (registro de ambos routers)
- **Frontend Angular:**
  - `frontend/src/app/services/reuniones-obra.service.ts`
  - `frontend/src/app/services/planes-pago.service.ts`
  - `frontend/src/app/pages/reuniones-obra/` (`reuniones-obra.ts`, `.html`, `.css`, `.spec.ts`)
  - `frontend/src/app/pages/planes-pago/` (`planes-pago.ts`, `.html`, `.css`, `.spec.ts`)
  - `frontend/src/app/components/ui/status-badge.ts` (estados semánticos aditivos: `PAGADA`, `PARCIAL`, `PROGRAMADA`, `VENCIDA`, `ANULADO`, `ANULADA`, `CANCELADA`)
  - `frontend/src/app/app.routes.ts`, `frontend/src/app/layouts/admin-layout/navegacion.ts`, `frontend/tsconfig.cu43-cu44.spec.json`, `frontend/package.json`

### 6.2 Resultados reales de validación
- **Backend (`pytest` aislado sin tocar base productiva):**
  - `pytest backend/tests/test_cu43_reuniones_obra.py backend/tests/test_cu44_planes_pago.py backend/tests/test_cu42_garantias_posventa.py backend/tests/test_security_rules.py -v` -> **16 passed** (`5` de CU43, `6` de CU44, `2` de CU42, `3` de seguridad multi-tenant).
  - Verificación de `create_app().openapi()['paths']`: los 10 endpoints de `/api/reuniones-obra` y `/api/planes-pago` quedaron registrados y serializables sin errores.
- **Frontend Angular (Vitest + compilación de producción):**
  - `npm run test:cu43-cu44` -> **2 archivos / 4 pruebas pasadas, 0 advertencias**.
  - `npm run test:posventa` -> **1 archivo / 3 pruebas pasadas** (sin regresión).
  - `npm run build` -> **compilación completa exitosa** (`dist/frontend`), generando los chunks lazy para `reuniones-obra` y `planes-pago`.

### 6.3 Requisitos para activación en entorno con base de datos real
- Revisar y aplicar de manera controlada sobre el esquema `obras`:
  1. `backend/database/20261210_cu43_reuniones_obra.sql`
  2. `backend/database/20261210_cu44_planes_pago_unidades.sql`
- Flutter móvil no fue modificado y conserva 100 % de compatibilidad con los contratos existentes.

### 6.4 Corrección posterior de integración

- La consulta de cartera intentaba leer `t_unidad_construccion.nombre`, columna que
  no existe en el esquema real. La lectura usa `codigo` como identificador visible
  de la unidad y conserva `unidad_nombre` como alias opcional para compatibilidad
  con el contrato frontend.
- La corrección fue reproducida contra la base Render y validada con las rutas
  `/api/planes-pago/catalogos`, `/api/planes-pago/resumen` y `/api/planes-pago`.

### 6.5 Selector de clientes vinculados

- El formulario de creación consulta únicamente clientes `CLIENTE` con estado
  `ACTIVO` de la empresa seleccionada.
- El campo ya no acepta IDs manuales; presenta nombres, CI y ID interno como
  referencia visible.
- Si no existen clientes activos, el selector permanece deshabilitado con un
  mensaje explícito.
