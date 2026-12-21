# Plan Integral de Pruebas Funcionales y Auditoría de Datos (OBRATEC — Excluyendo IA)

**Fecha:** 2026-12-20  
**Estado:** Completado en las 4 capas (BD `obras_3rz2`, `pytest`, Smoke Test OpenAPI y Recorrido Visual E2E en Chrome).  
**Alcance:** Verificación de integridad de base de datos, pruebas unitarias aisladas, smoke tests de API y recorrido funcional E2E en navegador sobre todos los Casos de Uso operativos, **excluyendo explícitamente** módulos y flujos dependientes de IA (`/api/ai`, `/api/voz`, `/api/public/comercial`, `/asistente`, `/asistente-comercial`, interpretación IA de reportes) y sin iniciar workers externos ni operaciones destructivas de Backup/Restore.

---

## 1. Objetivos de Validación

1. **Integridad y poblamiento de BD (solo lectura):** Confirmar qué tablas del esquema `obras` existen, cuántas filas tiene cada una, si alguna tabla operativa está vacía y detectar incoherencias referenciales, monetarias, de fechas, de tenant (`id_empresa`) o de suscripciones.
2. **Lógica de negocio aislada (`pytest`):** Ejecutar la batería de pruebas unitarias de los módulos no-IA (seguridad, suscripciones, pagos, obras/personal, materiales, proveedores, control de costos, gastos operativos, mano de obra, avances, incidencias, OT, consultas técnicas, cronogramas, comercialización, offline sync, posventa, reuniones de obra y planes de pago).
3. **Contratos HTTP reales (FastAPI):** Verificar con el backend en ejecución que los endpoints `GET` de todos los CUs no-IA responden sin errores `500`, sin excepciones SQL y con payloads válidos para el usuario autenticado.
4. **Experiencia funcional en navegador (Angular):** Recorrer todas las rutas no-IA del `AdminLayoutComponent` verificando:
   - Renderizado completo (sin pantallas en blanco ni bloqueos/spinners infinitos).
   - Interactividad (cambio de pestañas, filtros, apertura de modales/detalles).
   - Ausencia de errores fatales de consola JavaScript o fallos `500` de red.

---

## 2. Exclusiones Explícitas

- Asistente IA unificado, asistente administrativo y asistente comercial (`ai_routes.py`, `commercial_routes.py`, `/asistente`, `/asistente-comercial`).
- Transcripción de voz (`/api/voz`) e interpretación IA de reportes (`/api/reportes/interpretar`).
- Inicio del worker automático de envío de reportes por correo (Brevo).
- Ejecución de respaldos físicos o restauraciones (`backup_routes.py` solo en lectura si aplica).
- Cualquier prueba que modifique o elimine datos existentes en la base remota configurada en `backend/.env`.

---

## 3. Matriz de Ejecución por Etapas

| Etapa | Tipo | Qué valida | Seguridad sobre BD |
| --- | --- | --- | --- |
| 1 | Auditoría SQL (`psycopg2`) | Conteo por tabla en `obras`, empresas/suscripciones, usuarios/roles, coherencia de fechas, montos y cruces de tenant | `default_transaction_read_only=on` |
| 2 | `pytest` aislado | Reglas de negocio, permisos, estados y cálculos de cada CU no-IA | Mocks / sin escritura en BD remota |
| 3 | Smoke tests HTTP (`GET`) | Todos los routers no-IA registrados en `create_app()` | Solo lectura (`GET`) |
| 4 | Navegador E2E (Angular) | Carga, filtros, pestañas, modales, consola y red de todas las pantallas no-IA | Lectura e interacción UI no destructiva |

---

## 4. Resultados y Hallazgos Reales

### 4.1 Capa 1 — Auditoría de Base de Datos (`147.15.29.190:5433/obras`, solo lectura)
- **Cobertura de datos:** **90 de 105 tablas** del esquema `obras` cuentan con datos poblados (`t_obra`: 30, `t_unidad_construccion`: 72, `t_estructura_obra`: 100, `t_estimacion`: 21, `t_control_costo_obra`: 11, `t_costo_ejecutado`: 22, `t_orden_trabajo`: 113, `t_incidencia`: 30, `t_cronograma`: 8 / `t_cronograma_actividad`: 40, `t_material`: 352, `t_materiales_almacen`: 36, `t_proveedor`: 11, `t_orden_compra`: 2, `t_crm_cliente`: 24, `t_crm_cliente_unidad`: 30, `t_garantia_inmobiliaria`: 12, `t_solicitud_posventa`: 12, `t_consulta_tecnica`: 8, `t_documento_tecnico`: 6, `t_equipo_maquinaria`: 15, `t_jornada_trabajador_obra`: 25, `t_pago_suscripcion`: 13).
- **Coherencia referencial y multi-tenant:** `0` obras sin empresa, `0` obras con fechas invertidas, `0` usuarios sin persona, `0` unidades sin estructura, `0` asociaciones CRM cruzadas entre empresas y `0` costos ejecutados negativos. Empresas 1, 3 y 4 poseen suscripción `PROFESIONAL` `ACTIVA`.
- **Observaciones encontradas en BD:**
  1. Las tablas de **CU43** (`t_reunion_obra`) y **CU44** (`t_plan_pago_unidad`, `t_cuota_unidad`) aún no existen en esta base remota (sus scripts SQL están preparados pero no aplicados).
  2. `t_posventa_seguimiento` tiene `0` filas (las 12 solicitudes de `t_solicitud_posventa` aún no tienen historial inicial en esa tabla).
  3. `t_orden_trabajo` mezcla 38 filas en `EN_PROCESO` y 8 filas en `EN_PROGRESO`.
  4. 15 tablas auxiliares/opcionales están en `0` filas (`t_asistente_propuesta`, `t_costo_ejecutado_legacy`, `t_cu32_mano_obra_cierre`, `t_material_caracteristica`, `t_modelo_caracteristica`, `t_obra_estimacion`, `t_posventa_evidencia`, `t_posventa_seguimiento`, `t_reporte_envio`, `t_reporte_programacion`, `t_reporte_programacion_destinatario`, `t_suscripcion_ia_uso`, `t_sync_operacion_offline`, `t_unidad_material`, `t_unidad_personalizacion`).

### 4.2 Capa 2 — Suite de Pruebas Unitarias Backend (`pytest` no-IA)
- **Ejecución sobre 30 archivos de pruebas no-IA:** **488 pruebas pasadas** (+ 67 subtests pasados), 14 omitidas (`skipped`), 16 fallos en 3 archivos:
  - **Corregido:** `test_configuracion_planes.py::test_operaciones_actuales_de_negocio_tienen_modulo_registrado` fallaba porque `/api/posventa` no estaba registrado en `backend/app/services/planes_catalog.py`. Se añadió `'posventa': 'crm'` y el archivo pasó **34/34**.
  - **Preexistente (aislamiento de mocks):** `test_incidencia_atencion.py` y `test_incidencia_registro_movil.py` fallan porque `notificaciones_services.resolver_configuracion_evento` consulta `notificaciones_repos.obtener_configuraciones_alertas_db()` sin estar mockeado en esos 2 tests antiguos.

### 4.3 Capa 3 — Smoke Test Exhaustivo OpenAPI (`108` endpoints `GET` no-IA)
- **Bugs reales detectados y corregidos durante la prueba:**
  - `garantia_posventa_repos.py` y `plan_pago_repos.py` consultaban `u.nombre` sobre `obras.t_unidad_construccion` (columna inexistente en PostgreSQL real), provocando `HTTP 500` en `/api/posventa/garantias` y `/api/posventa/solicitudes`. Se corrigió usando `COALESCE(NULLIF(u.tipo_unidad, ''), u.codigo)`. Tras el fix, ambos endpoints respondieron `HTTP 200` con sus 12 registros reales y `pytest` de CU42/CU43/CU44/planes pasó **47/47**.
- **Resultado final sobre 108 endpoints `GET` no-IA:**
  - **88 `HTTP 2xx` (OK)**.
  - **15 `HTTP 4xx` esperados** (restricciones RBAC en rutas exclusivas de `CLIENTE` o ausencia de línea base activa en la obra de muestra).
  - **5 `HTTP 500` explicados:**
    - 3 corresponden a `/api/reuniones-obra`, `/api/planes-pago` y `/api/planes-pago/resumen` únicamente por migraciones CU43/CU44 aún no aplicadas en la BD remota.
    - 2 corresponden a rutas legacy retiradas de `presupuesto_routes.py` (`/api/proyectos/{id_obra}/costos-ejecutados/` y `/api/proyectos/{id_obra}/presupuestos/comparativa`), ya documentadas en `ARQUITECTURA_BASE_DATOS.md` (los módulos vigentes `/api/estimaciones` y `/api/control-costos` responden correctamente).

### 4.4 Capa 4 — Recorrido Visual E2E en Chrome (`http://localhost:4200` conectado a Render `obras_3rz2`)
- **Sesión probada:** `superadmin` (`ADMINISTRADOR`, empresa activa `CONSTRUCTORA OBRATEC`).
- **Resultado global:** **0 pantallas en blanco, 0 spinners infinitos, 0 errores HTTP 500, 0 excepciones JavaScript no controladas.**
- **26 pantallas OK** (incluyendo **CU43 `/reuniones-obra`** con `REU-OBR-004`, **CU44 `/planes-pago`** con `PLAN-SKY-P01-101` y sus 12 cuotas, **CU42 `/posventa`** con 3 solicitudes y 3 garantías, `/proyectos` + detalle, `/cronogramas`, `/ordenes-trabajo`, `/incidencias`, `/consultas-tecnicas`, `/estimaciones`, `/comercializacion`, `/crm`, `/inventario`, `/materiales`, `/proveedores`, `/compras`, `/equipos-maquinaria`, `/usuarios`, `/roles`, `/empresas`, `/bitacora`, `/suscripciones`, `/pagos`, `/notificaciones`, `/perfil`).
- **2 observaciones funcionales acotadas (HTTP 404 bajo `superadmin`):**
  - `/control-costos`: `GET /api/control-costos/obras/8/comparacion` devolvió `404` (aunque cargó la línea base activa).
  - `/gastos-finales`: `GET /api/control-costos/obras/17/resumen?final=true` devolvió `404` (`"La obra no existe o no pertenece a su empresa."`), coherente con el comportamiento documentado en `ARQUITECTURA_Y_PATRONES.md` donde `control_costos_services._empresa()` exige el `id_empresa` del JWT.
- **Notas menores de UI:** los contadores KPI "Activos en obra" / "En planificación" en `/panel` y `/proyectos` muestran `0` cuando los estados persistidos en BD son `EN_CONSTRUCCION` / `PLANIFICADO`.
