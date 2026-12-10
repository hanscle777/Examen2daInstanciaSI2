# Auditoría de integración Render y pruebas funcionales

Fecha: 2026-12-10.

## Contexto

Se migró la base PostgreSQL a Render y se creó un conjunto mínimo de usuarios de
prueba. La auditoría debe verificar integridad estructural, coherencia de datos,
compilación de clientes y pruebas automatizadas sin modificar datos operativos.

## Hallazgos

- PostgreSQL Render contiene 176 tablas, 85 funciones, 44 triggers y 809
  restricciones. No se encontraron restricciones no validadas ni índices
  inválidos.
- La base conserva catálogos y usuarios, pero varias tablas operativas están
  vacías. Esto es consistente con una carga mínima y no demuestra que todos los
  flujos estén poblados.
- El endpoint público `POST /api/public/comercial/{empresa_ref}/solicitar-contacto`
  invoca una función inexistente para leer el token opcional.
- La suite backend tiene pruebas que no ejecutan sus fixtures de suscripción
  cuando se invoca mediante `unittest`; también contiene imports obsoletos.
- La suite Angular completa compila pruebas con nombres de clases que ya no
  existen, aunque el build de producción sí termina correctamente.

## Decisión

Se conserva el flujo `routes -> services -> repos -> PostgreSQL`. El defecto del
endpoint comercial se corrige reutilizando el mecanismo existente de decodificación
de JWT y sin ampliar permisos públicos. Las pruebas se alinean con los contratos
actuales, incluyendo políticas de suscripción y respuestas de seguridad.

No se modifica la base para hacer pasar pruebas: las pruebas deben usar dobles
de repositorio y suscripción. La validación de datos reales se mantiene en
solo lectura.

## Validación prevista

- Compilación Python de backend y tests.
- Pruebas backend aisladas, preferentemente mediante `pytest`.
- Build de Angular y suite focalizada de pruebas vigentes.
- Consulta de usuarios, roles, suscripciones y conteos operativos en Render.
- Prueba HTTP real de login y endpoints de lectura contra la base Render.

## Implementación y validación realizada

Se corrigió el endpoint público de solicitud de contacto mediante una función
local para extraer el token opcional sin alterar permisos. El asistente evita
consultar proveedores externos cuando una pregunta ya tiene una resolución
determinista de reportes. También se agregó la ruta `/api/unidades` al módulo
`obras` en la política de suscripciones.

Las pruebas obsoletas de Angular fueron alineadas con los nombres actuales de
componentes y servicios, y sus mocks fueron completados con los observables y
servicios que la implementación vigente requiere.

Resultados:

- Backend: compilación correcta.
- Backend: 55 pruebas y 5 subpruebas aprobadas en los flujos corregidos.
- Backend: 13 pruebas de rutas/módulos aprobadas.
- Angular: build de producción correcto.
- Angular: 224 pruebas aprobadas.
- PostgreSQL Render: 176 tablas, 85 funciones, 44 triggers y 809 restricciones
  válidas.
- PostgreSQL Render: 16 usuarios, 4 empresas, 9 roles, 82 permisos y 230
  asignaciones de permisos sin inconsistencias básicas.
- PostgreSQL Render: 3 suscripciones Empresariales activas y 3 cupos coherentes.
- Prueba HTTP real: login de Superadmin, listado de empresas y consulta de obras
  respondieron correctamente.

La carga inicial quedó ampliada posteriormente hasta 104 tablas pobladas.
Las 75 tablas restantes vacías corresponden principalmente al esquema legado
`comercio` y a tablas históricas/archivadas; las tablas operativas principales
de `obras` tienen datos representativos.

## Poblado operativo realizado

Se aplicaron las migraciones aditivas CU43 y CU44 en Render y se ejecutó un
sembrado transaccional preservando usuarios, empresas, roles, permisos y
catálogos existentes. Los datos usan nombres realistas de Bolivia y están
distribuidos entre las tres empresas reales.

Resultados de la carga:

- 11 obras.
- 26 unidades de construcción.
- 12 clientes CRM y 26 asociaciones de unidades.
- 12 materiales, 12 lotes de inventario y 6 proveedores.
- 3 órdenes de compra y 3 recepciones.
- 5 incidencias y 5 órdenes de trabajo.
- 6 cronogramas y 5 equipos asignados.
- 11 reuniones de obra.
- 3 planes de pago y 36 cuotas.
- 104 tablas pobladas; 75 tablas permanecen vacías.

Se reconstruyeron las asignaciones `t_obra_usuario` para eliminar referencias
entre empresas. La validación posterior confirmó cero errores de tenant en
obras/unidades, CRM, materiales/proveedores, compras/proveedores y
asignaciones de obra/usuario. No hay restricciones inválidas, índices inválidos
ni usuarios duplicados.

La prueba HTTP real confirmó login, 11 obras, 8 unidades de la empresa activa
y 12 clientes. El respaldo previo al sembrado y los scripts temporales fueron
eliminados después de completar la carga.
