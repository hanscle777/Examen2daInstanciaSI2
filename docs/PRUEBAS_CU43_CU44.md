# Plan de pruebas — CU43 y CU44

## 2.3.1. Plan de pruebas (criterios de aceptación) — CU43

### CP01. Gestionar reuniones y minutas de obra

**Caso de uso asociado:** CU43 — Gestionar reuniones y minutas de obra.

**Descripción:** Verificar que un usuario autorizado pueda registrar, consultar, filtrar, editar y cerrar reuniones y minutas vinculadas a una obra de su empresa, aplicando correctamente el catálogo de tipos y estados, la máquina de estados y el aislamiento multi-tenant.

**Prerrequisito:**
- Usuario autenticado con rol `ADMINISTRADOR`, `ADMINISTRADOR_EMPRESA`, `JEFE DE OBRA` o `SUPERVISOR_OBRA`.
- Al menos una obra activa perteneciente a la empresa autorizada del JWT.
- Usuarios de prueba con roles `ADMINISTRADOR_EMPRESA`, `SUPERVISOR_OBRA`, `CLIENTE` y un rol operativo sin permisos de obra.
- Migración `backend/database/20261210_cu43_reuniones_obra.sql` aplicada en PostgreSQL (tabla `obras.t_reunion_obra`).

**Pasos:**
1. Iniciar sesión con un usuario autorizado (`ADMINISTRADOR_EMPRESA` o `JEFE DE OBRA`) de la empresa.
2. Ingresar al módulo **Reuniones de obra** por `/reuniones-obra` o desde el detalle de la obra en `/proyectos/{id}/reuniones`.
3. Pulsar **Nueva reunión**, seleccionar la obra, completar título, tipo de reunión (`COMITE_OBRA`, `TECNICA`, `SEGURIDAD`, `COORDINACION` o `CIERRE`), fecha, hora de inicio, ubicación, participantes, agenda y acuerdos; dejar vacío el código y guardar.
4. Verificar que la reunión aparezca en el listado con estado `PROGRAMADA`, código autogenerado con el patrón `MIN-<código_obra>-<secuencia>` y los datos ingresados.
5. Aplicar los filtros de obra, estado, tipo, rango de fechas y texto libre, de forma individual y combinada.
6. Abrir la reunión, editar título, participantes, agenda y acuerdos mientras esté en `PROGRAMADA` o `ABIERTA`.
7. Cambiar el estado de `PROGRAMADA` a `ABIERTA`, editar nuevamente, registrar los acuerdos y cerrar la reunión (`CERRADA`).
8. Verificar que el cierre persista el usuario y la fecha de cierre, e intentar editar o reabrir la reunión cerrada.
9. Intentar una transición no permitida (por ejemplo `ABIERTA -> PROGRAMADA`) y cancelar otra reunión desde `PROGRAMADA`.
10. Intentar acceder, crear o modificar reuniones con un usuario `CLIENTE`, con un rol sin permisos de obra o sobre una obra de otra empresa.

**Resultado esperado:** El sistema permite registrar, consultar, filtrar, editar y cerrar reuniones de obra respetando el catálogo de tipos y la máquina de estados (`PROGRAMADA -> ABIERTA | CERRADA | CANCELADA`, `ABIERTA -> CERRADA | CANCELADA`, estados finales inmutables). El código se autogenera de forma correlativa por obra, el cierre exige acuerdos y guarda usuario/fecha de cierre, y cualquier acceso o modificación no autorizada o entre empresas distintas es rechazado.

**Criterios de aceptación:**
- Solo los roles autorizados (`ADMINISTRADOR`, `ADMINISTRADOR_EMPRESA`, `JEFE DE OBRA` y `SUPERVISOR_OBRA`) o roles con permiso `Visualizar_obras` pueden consultar; la escritura exige rol de gestión o permisos `Modificar_obras`/`Registrar_obras`.
- Los usuarios sin permiso y el rol `CLIENTE` reciben rechazo de acceso (`403`) y no visualizan el módulo.
- El sistema valida la empresa autorizada del JWT e impide consultar, crear o modificar reuniones de otra empresa u obra ajena (`403` en escritura, `404` en consulta puntual).
- Se validan los campos obligatorios (título, participantes y acuerdos no vacíos), formatos de fecha `YYYY-MM-DD` y hora `HH:MM`, límites de longitud y valores de catálogo.
- La reunión se almacena en `obras.t_reunion_obra` con `id_empresa` tomado de la obra y queda registrada en bitácora.
- La edición solo se permite en `PROGRAMADA` o `ABIERTA`; editar o reabrir una reunión `CERRADA` o `CANCELADA` devuelve `409`.
- No se puede cerrar una reunión sin acuerdos registrados y el cierre persiste usuario y fecha de cierre.
- Las transiciones de estado inválidas se rechazan con `409`.
- La funcionalidad opera de forma consistente en la aplicación web Angular.

---

## 2.3.2. Plan de pruebas (criterios de aceptación) — CU44

### CP01. Gestionar planes de cuotas y cobros de unidades inmobiliarias

**Caso de uso asociado:** CU44 — Gestionar planes de cuotas y cobros de unidades inmobiliarias.

**Descripción:** Verificar que un usuario autorizado pueda crear un plan de financiamiento para una unidad y un cliente CRM de la misma empresa, generar el cronograma exacto de cuotas con aritmética decimal, registrar cobros parciales y totales, controlar la mora, cerrar o anular el plan y consultar su estado de cuenta respetando el aislamiento por rol y empresa.

**Prerrequisito:**
- Usuario autenticado con rol `ADMINISTRADOR`, `ADMINISTRADOR_EMPRESA` o `JEFE DE OBRA`, o con permisos comerciales de escritura.
- Una unidad inmobiliaria y un cliente CRM activos pertenecientes a la misma empresa autorizada.
- La unidad no debe tener un plan `ACTIVO` ni `COMPLETADO`.
- Migración `backend/database/20261210_cu44_planes_pago_unidades.sql` aplicada en PostgreSQL (tablas `obras.t_plan_pago_unidad` y `obras.t_cuota_unidad`).

**Pasos:**
1. Iniciar sesión con un usuario autorizado de la empresa.
2. Ingresar a **Planes de cuotas y cobros** por `/planes-pago`.
3. Abrir **Nuevo plan**, seleccionar la unidad y el cliente CRM de la misma empresa, elegir moneda (`BOB` o `USD`), monto total, cuota inicial, número de cuotas, frecuencia y fecha del primer vencimiento; guardar.
4. Verificar la creación del plan en estado `ACTIVO`, su código autogenerado y que `monto_financiado = monto_total - cuota_inicial`.
5. Revisar el cronograma generado y comprobar que la suma de las cuotas sea exactamente igual al monto financiado (por ejemplo, `1000.00` en 3 cuotas: `333.33`, `333.33` y `333.34`).
6. Registrar un abono parcial sobre una cuota, verificar el estado `PARCIAL` y el saldo restante; intentar un abono superior al saldo.
7. Completar el pago de las cuotas y verificar el paso automático del plan a `COMPLETADO` al saldarse el 100 %.
8. Verificar que una cuota pendiente con fecha vencida se muestre como `VENCIDA` y afecte el monto en mora sin modificar el estado almacenado.
9. Anular un plan sin cobros aplicados, comprobando el motivo, el estado `ANULADO` y la liberación de la unidad; intentar anular un plan con pagos y un plan ya anulado.
10. Intentar crear un segundo plan vigente sobre la misma unidad, usar montos o catálogos inválidos y asociar unidad y cliente de empresas distintas.
11. Iniciar sesión como `CLIENTE` y verificar que solo consulte sus propios planes y que no pueda crear, cobrar ni anular; intentar acceder a planes o empresas ajenas con los demás roles.

**Resultado esperado:** El sistema crea el plan y su cronograma de forma transaccional y exacta con `Decimal(15, 2)`, permite cobros parciales y totales, cierra automáticamente el plan al saldar todas las cuotas y calcula la mora solo en lectura. La anulación se permite únicamente sin cobros aplicados y libera la unidad. El rol `CLIENTE` accede en modo de solo lectura a sus propios planes y cualquier operación no autorizada o entre empresas distintas es rechazada.

**Criterios de aceptación:**
- Solo los roles o permisos autorizados pueden crear planes, registrar cobros y anular; el rol `CLIENTE` es estrictamente de solo lectura y limitado a su propio `id_cliente` resuelto desde el JWT.
- Los usuarios sin permiso reciben rechazo (`403`) y el acceso a planes de otro cliente o de otra empresa no revela información (`404` en consulta, `403` en escritura).
- Se valida que la unidad y el cliente existan y pertenezcan a la misma empresa, incluso cuando opera el `ADMINISTRADOR` global.
- Se valida el catálogo de moneda (`BOB`/`USD`), frecuencia (`MENSUAL`/`QUINCENAL`/`TRIMESTRAL`), métodos de pago y estados; así como `monto_total > 0`, `cuota_inicial >= 0`, `cuota_inicial < monto_total` y `numero_cuotas` entre 1 y 360.
- Solo puede existir un plan `ACTIVO` o `COMPLETADO` por unidad; un segundo plan vigente se rechaza con `409`.
- El cronograma garantiza que la suma de cuotas sea igual al monto financiado mediante el ajuste de centavos en la última cuota, con vencimientos correctos según la frecuencia.
- Los cobros no pueden superar el saldo de la cuota (`400`) ni registrarse sobre cuotas cerradas o planes no activos (`409`).
- Al pagarse el 100 % de las cuotas, el plan cambia automáticamente a `COMPLETADO` con saldo pendiente `0.00`.
- La mora (`VENCIDA`) es un estado derivado en lectura con zona `America/La_Paz` y no altera las filas de la base.
- La anulación exige motivo y solo procede sin cobros aplicados; deja el plan `ANULADO`, sus cuotas `ANULADA` y la unidad disponible para un nuevo plan.
- El resumen de cartera separa los montos por moneda (`BOB`/`USD`) y excluye los planes anulados de los agregados.
- Las operaciones exitosas quedan registradas en bitácora con el módulo correspondiente.
- La funcionalidad opera de forma consistente en la aplicación web Angular; Flutter móvil conserva la compatibilidad de los contratos existentes.
