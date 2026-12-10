# Decisión: Diagramas de código PlantUML de casos de uso inmobiliarios

**Fecha:** 2026-11-24

## Contexto

Se solicitan diagramas de código UML 2.5.1 para cinco casos de uso:

1. Gestionar garantías y servicio posventa.
2. Consultar proyectos y unidades como cliente.
3. Gestionar comercialización de unidades inmobiliarias.
4. Gestionar inspecciones y control de calidad.
5. Gestionar operación offline y sincronización.

Los dos primeros módulos tienen implementaciones parciales o completas en el repositorio. Los de inspecciones y calidad existen mediante incidencias y órdenes de trabajo, pero no como un módulo de inspección formal separado. El flujo offline no tiene implementación confirmada en el backend principal revisado.

## Arquitectura utilizada

Se conserva el patrón real del proyecto:

```text
Angular / Flutter -> routes -> services -> repos -> PostgreSQL
```

- Los routers reciben DTO, autorizan y traducen errores HTTP.
- Los servicios contienen reglas de negocio, RBAC, pertenencia al tenant y transiciones.
- Los repositorios contienen acceso SQL y persisten entidades.
- PostgreSQL se representa como un participante de infraestructura.
- El aislamiento de empresa se obtiene del JWT y se valida contra el recurso, no solo desde filtros de interfaz.

## Alcance de los diagramas

Los diagramas son UML de clases de diseño/concepto. Los módulos previstos se modelan completos para representar la solución objetivo:

- Las inspecciones reutilizan la infraestructura real de incidencias, unidades, obras, evidencias y usuarios.
- La operación offline incorpora almacenamiento SQLite local en Flutter, cola local, UUID, sincronización por lotes, recibos e idempotencia.
- Los proyectos y unidades como cliente reutilizan las rutas reales de obras/unidades, el portal comercial CU34 y la comercialización CU31.

## Etiquetas de estado

Las notas de los diagramas distinguen:

- `IMPLEMENTADO`: clase presente en el código actual.
- `PROPUESTO`: clase que completa el diseño solicitado y todavía no tiene implementación confirmada.

Los nombres respetan `snake_case` en repositorios cuando corresponden a funciones existentes y usan nombres de clase `PascalCase` para las clases previstas.
