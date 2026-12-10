-- =============================================================================
-- MIGRACIÓN CU44: Gestionar planes de cuotas y cobros de unidades inmobiliarias
-- Estado: PREPARADA PARA REVISIÓN (NO ejecutar automáticamente sin autorización)
-- =============================================================================
-- Migración aditiva y aislada: no modifica pagos SaaS (CU37), comercialización (CU31)
-- ni CRM (CU21/CU30). Reutiliza t_empresa, t_unidad_construccion, t_crm_cliente y t_usuario.
-- =============================================================================

CREATE TABLE IF NOT EXISTS obras.t_plan_pago_unidad (
    id_plan_pago SERIAL PRIMARY KEY,
    id_empresa INTEGER NOT NULL REFERENCES obras.t_empresa(id_empresa) ON DELETE RESTRICT,
    id_unidad INTEGER NOT NULL REFERENCES obras.t_unidad_construccion(id_unidad) ON DELETE RESTRICT,
    id_cliente INTEGER NOT NULL REFERENCES obras.t_crm_cliente(id_cliente) ON DELETE RESTRICT,
    codigo VARCHAR(40) NULL,
    moneda VARCHAR(10) NOT NULL DEFAULT 'BOB'
        CHECK (moneda IN ('BOB', 'USD')),
    monto_total NUMERIC(15, 2) NOT NULL
        CHECK (monto_total > 0),
    cuota_inicial NUMERIC(15, 2) NOT NULL DEFAULT 0
        CHECK (cuota_inicial >= 0 AND cuota_inicial < monto_total),
    monto_financiado NUMERIC(15, 2) NOT NULL
        CHECK (monto_financiado > 0 AND monto_financiado = monto_total - cuota_inicial),
    numero_cuotas INTEGER NOT NULL
        CHECK (numero_cuotas BETWEEN 1 AND 360),
    frecuencia VARCHAR(20) NOT NULL DEFAULT 'MENSUAL'
        CHECK (frecuencia IN ('MENSUAL', 'QUINCENAL', 'TRIMESTRAL')),
    fecha_inicio DATE NOT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'ACTIVO'
        CHECK (estado IN ('ACTIVO', 'COMPLETADO', 'ANULADO')),
    observaciones TEXT NULL,
    motivo_anulacion TEXT NULL,
    id_usuario_registro INTEGER NOT NULL REFERENCES obras.t_usuario(id_usuario) ON DELETE RESTRICT,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Impide dos planes de pago vigentes o completados simultáneos sobre la misma unidad
CREATE UNIQUE INDEX IF NOT EXISTS uq_plan_pago_unidad_activo
    ON obras.t_plan_pago_unidad (id_unidad)
    WHERE estado IN ('ACTIVO', 'COMPLETADO');

CREATE INDEX IF NOT EXISTS idx_plan_pago_empresa_estado
    ON obras.t_plan_pago_unidad (id_empresa, estado, creado_en DESC);

CREATE INDEX IF NOT EXISTS idx_plan_pago_cliente
    ON obras.t_plan_pago_unidad (id_cliente, creado_en DESC);

CREATE TABLE IF NOT EXISTS obras.t_cuota_unidad (
    id_cuota SERIAL PRIMARY KEY,
    id_plan_pago INTEGER NOT NULL REFERENCES obras.t_plan_pago_unidad(id_plan_pago) ON DELETE CASCADE,
    numero_cuota INTEGER NOT NULL
        CHECK (numero_cuota >= 1),
    fecha_vencimiento DATE NOT NULL,
    monto_programado NUMERIC(15, 2) NOT NULL
        CHECK (monto_programado > 0),
    monto_pagado NUMERIC(15, 2) NOT NULL DEFAULT 0
        CHECK (monto_pagado >= 0 AND monto_pagado <= monto_programado),
    estado VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE'
        CHECK (estado IN ('PENDIENTE', 'PARCIAL', 'PAGADA', 'ANULADA')),
    fecha_ultimo_pago TIMESTAMPTZ NULL,
    metodo_pago VARCHAR(30) NULL
        CHECK (metodo_pago IS NULL OR metodo_pago IN ('TRANSFERENCIA', 'EFECTIVO', 'CHEQUE', 'TARJETA', 'DEPOSITO', 'QR')),
    referencia_pago VARCHAR(120) NULL,
    observacion_pago TEXT NULL,
    id_usuario_cobro INTEGER NULL REFERENCES obras.t_usuario(id_usuario) ON DELETE SET NULL,
    CONSTRAINT uq_cuota_plan_numero UNIQUE (id_plan_pago, numero_cuota)
);

CREATE INDEX IF NOT EXISTS idx_cuota_plan_orden
    ON obras.t_cuota_unidad (id_plan_pago, numero_cuota ASC);

CREATE INDEX IF NOT EXISTS idx_cuota_estado_vencimiento
    ON obras.t_cuota_unidad (estado, fecha_vencimiento);
