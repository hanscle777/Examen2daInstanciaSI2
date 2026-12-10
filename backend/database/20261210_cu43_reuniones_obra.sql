-- =============================================================================
-- MIGRACIÓN CU43: Gestionar reuniones y minutas de obra
-- Estado: PREPARADA PARA REVISIÓN (NO ejecutar automáticamente sin autorización)
-- =============================================================================
-- Migración aditiva y aislada sobre el esquema obras.
-- Reutiliza obras.t_empresa, obras.t_obra y obras.t_usuario.
-- =============================================================================

CREATE TABLE IF NOT EXISTS obras.t_reunion_obra (
    id_reunion SERIAL PRIMARY KEY,
    id_empresa INTEGER NOT NULL REFERENCES obras.t_empresa(id_empresa) ON DELETE RESTRICT,
    id_obra INTEGER NOT NULL REFERENCES obras.t_obra(id_obra) ON DELETE CASCADE,
    codigo VARCHAR(40) NULL,
    titulo VARCHAR(200) NOT NULL,
    tipo_reunion VARCHAR(40) NOT NULL DEFAULT 'COMITE_OBRA'
        CHECK (tipo_reunion IN ('COMITE_OBRA', 'TECNICA', 'SEGURIDAD', 'COORDINACION', 'CIERRE')),
    fecha_reunion DATE NOT NULL,
    hora_inicio VARCHAR(10) NULL,
    ubicacion VARCHAR(160) NULL,
    participantes TEXT NOT NULL,
    agenda TEXT NULL,
    acuerdos TEXT NOT NULL,
    observaciones TEXT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'PROGRAMADA'
        CHECK (estado IN ('PROGRAMADA', 'ABIERTA', 'CERRADA', 'CANCELADA')),
    id_usuario_registro INTEGER NOT NULL REFERENCES obras.t_usuario(id_usuario) ON DELETE RESTRICT,
    id_usuario_cierre INTEGER NULL REFERENCES obras.t_usuario(id_usuario) ON DELETE SET NULL,
    fecha_cierre TIMESTAMPTZ NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_reunion_obra_titulo_no_vacio CHECK (btrim(titulo) <> ''),
    CONSTRAINT chk_reunion_obra_participantes_no_vacio CHECK (btrim(participantes) <> ''),
    CONSTRAINT chk_reunion_obra_acuerdos_no_vacio CHECK (btrim(acuerdos) <> '')
);

CREATE INDEX IF NOT EXISTS idx_reunion_obra_empresa_obra
    ON obras.t_reunion_obra (id_empresa, id_obra, fecha_reunion DESC, id_reunion DESC);

CREATE INDEX IF NOT EXISTS idx_reunion_obra_empresa_estado
    ON obras.t_reunion_obra (id_empresa, estado, fecha_reunion DESC);
