"""
Repositorio CU44 – Gestionar planes de cuotas y cobros de unidades inmobiliarias.
Acceso SQL parametrizado y operaciones transaccionales sobre
obras.t_plan_pago_unidad y obras.t_cuota_unidad.
"""
from decimal import Decimal
import psycopg2

from app.classes.postgres import PostgreSQL
from app.config import Config


def _iso(valor):
    return valor.isoformat() if hasattr(valor, "isoformat") else valor


def _dec(valor) -> Decimal:
    if valor is None:
        return Decimal("0.00")
    if isinstance(valor, Decimal):
        return valor.quantize(Decimal("0.01"))
    return Decimal(str(valor)).quantize(Decimal("0.01"))


_SELECT_PLAN = f"""
    SELECT p.id_plan_pago, p.id_empresa, p.id_unidad,
           u.codigo AS unidad_codigo, COALESCE(NULLIF(u.tipo_unidad, ''), u.codigo) AS unidad_nombre,
           e.id_obra, o.codigo AS obra_codigo, o.nombre AS obra_nombre,
           p.id_cliente,
           per.nombre_completo AS cliente_nombre, per.ci AS cliente_ci, c.email AS cliente_email,
           p.codigo, p.moneda, p.monto_total, p.cuota_inicial, p.monto_financiado,
           p.numero_cuotas, p.frecuencia, p.fecha_inicio, p.estado,
           p.observaciones, p.motivo_anulacion,
           p.id_usuario_registro,
           COALESCE(NULLIF(pu.nombre_completo, ''), ur.username) AS creador_nombre,
           p.creado_en, p.actualizado_en
    FROM {Config.SCHEMA}.t_plan_pago_unidad p
    JOIN {Config.SCHEMA}.t_unidad_construccion u ON u.id_unidad = p.id_unidad
    JOIN {Config.SCHEMA}.t_estructura_obra e ON e.id_estructura = u.id_estructura
    JOIN {Config.SCHEMA}.t_obra o ON o.id_obra = e.id_obra
    JOIN {Config.SCHEMA}.t_crm_cliente c ON c.id_cliente = p.id_cliente
    JOIN {Config.SCHEMA}.t_persona per ON per.id_persona = c.id_persona
    LEFT JOIN {Config.SCHEMA}.t_usuario ur ON ur.id_usuario = p.id_usuario_registro
    LEFT JOIN {Config.SCHEMA}.t_persona pu ON pu.id_persona = ur.id_persona
"""


def _map_plan(row) -> dict | None:
    if not row:
        return None
    return {
        "id_plan_pago": row[0],
        "id_empresa": row[1],
        "id_unidad": row[2],
        "unidad_codigo": row[3],
        "unidad_nombre": row[4],
        "id_obra": row[5],
        "obra_codigo": row[6],
        "obra_nombre": row[7],
        "id_cliente": row[8],
        "cliente_nombre": row[9],
        "cliente_ci": row[10],
        "cliente_email": row[11],
        "codigo": row[12],
        "moneda": row[13],
        "monto_total": _dec(row[14]),
        "cuota_inicial": _dec(row[15]),
        "monto_financiado": _dec(row[16]),
        "numero_cuotas": int(row[17]),
        "frecuencia": row[18],
        "fecha_inicio": _iso(row[19]),
        "estado": row[20],
        "observaciones": row[21],
        "motivo_anulacion": row[22],
        "id_usuario_registro": row[23],
        "creador_nombre": row[24],
        "creado_en": _iso(row[25]),
        "actualizado_en": _iso(row[26]),
        "cuotas": [],
    }


def _map_cuota(row) -> dict:
    return {
        "id_cuota": row[0],
        "id_plan_pago": row[1],
        "numero_cuota": int(row[2]),
        "fecha_vencimiento": _iso(row[3]),
        "monto_programado": _dec(row[4]),
        "monto_pagado": _dec(row[5]),
        "estado": row[6],
        "fecha_ultimo_pago": _iso(row[7]),
        "metodo_pago": row[8],
        "referencia_pago": row[9],
        "observacion_pago": row[10],
        "id_usuario_cobro": row[11],
        "cobrador_nombre": row[12],
    }


def obtener_unidad_con_empresa(id_unidad: int) -> dict | None:
    db = PostgreSQL()
    db.create_connection()
    try:
        row = db.execute_query(
            f"""
            SELECT u.id_unidad, u.codigo, COALESCE(NULLIF(u.tipo_unidad, ''), u.codigo), e.id_obra, o.codigo, o.nombre, o.id_empresa
            FROM {Config.SCHEMA}.t_unidad_construccion u
            JOIN {Config.SCHEMA}.t_estructura_obra e ON e.id_estructura = u.id_estructura
            JOIN {Config.SCHEMA}.t_obra o ON o.id_obra = e.id_obra
            WHERE u.id_unidad = %s
            LIMIT 1;
            """,
            (id_unidad,),
            fetchone=True,
        )
        if not row:
            return None
        return {
            "id_unidad": row[0],
            "unidad_codigo": row[1],
            "unidad_nombre": row[2],
            "id_obra": row[3],
            "obra_codigo": row[4],
            "obra_nombre": row[5],
            "id_empresa": row[6],
        }
    finally:
        db.close_connection()


def obtener_cliente_con_empresa(id_cliente: int) -> dict | None:
    db = PostgreSQL()
    db.create_connection()
    try:
        row = db.execute_query(
            f"""
            SELECT c.id_cliente, c.id_empresa, p.nombre_completo, p.ci, c.email, c.tipo_cliente, c.estado
            FROM {Config.SCHEMA}.t_crm_cliente c
            JOIN {Config.SCHEMA}.t_persona p ON p.id_persona = c.id_persona
            WHERE c.id_cliente = %s
            LIMIT 1;
            """,
            (id_cliente,),
            fetchone=True,
        )
        if not row:
            return None
        return {
            "id_cliente": row[0],
            "id_empresa": row[1],
            "nombre_completo": row[2],
            "ci": row[3],
            "email": row[4],
            "tipo_cliente": row[5],
            "estado": row[6],
        }
    finally:
        db.close_connection()


def existe_plan_activo_unidad(id_unidad: int) -> bool:
    db = PostgreSQL()
    db.create_connection()
    try:
        row = db.execute_query(
            f"""
            SELECT 1
            FROM {Config.SCHEMA}.t_plan_pago_unidad
            WHERE id_unidad = %s
              AND estado IN ('ACTIVO', 'COMPLETADO')
            LIMIT 1;
            """,
            (id_unidad,),
            fetchone=True,
        )
        return bool(row)
    finally:
        db.close_connection()


def generar_codigo_plan(id_unidad: int, unidad_codigo: str | None = None) -> str:
    db = PostgreSQL()
    db.create_connection()
    try:
        count_row = db.execute_query(
            f"SELECT COUNT(*) FROM {Config.SCHEMA}.t_plan_pago_unidad WHERE id_unidad = %s;",
            (id_unidad,),
            fetchone=True,
        )
        secuencia = int(count_row[0] or 0) + 1
        ref = (unidad_codigo or f"U{id_unidad}").strip().replace(" ", "-")
        return f"PP-{ref}-{secuencia:02d}"[:40]
    finally:
        db.close_connection()


def crear_plan_con_cuotas(
    id_empresa: int,
    id_unidad: int,
    id_cliente: int,
    codigo: str | None,
    moneda: str,
    monto_total: Decimal,
    cuota_inicial: Decimal,
    monto_financiado: Decimal,
    numero_cuotas: int,
    frecuencia: str,
    fecha_inicio,
    observaciones: str | None,
    id_usuario_registro: int,
    cuotas: list[dict],
) -> int:
    db = PostgreSQL()
    db.create_connection()
    committed = False
    try:
        db.cur.execute(
            f"""
            INSERT INTO {Config.SCHEMA}.t_plan_pago_unidad (
                id_empresa, id_unidad, id_cliente, codigo, moneda,
                monto_total, cuota_inicial, monto_financiado,
                numero_cuotas, frecuencia, fecha_inicio,
                estado, observaciones, id_usuario_registro
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'ACTIVO', %s, %s)
            RETURNING id_plan_pago;
            """,
            (
                id_empresa,
                id_unidad,
                id_cliente,
                codigo,
                moneda,
                monto_total,
                cuota_inicial,
                monto_financiado,
                numero_cuotas,
                frecuencia,
                fecha_inicio,
                observaciones,
                id_usuario_registro,
            ),
        )
        id_plan_pago = db.cur.fetchone()[0]

        for c in cuotas:
            db.cur.execute(
                f"""
                INSERT INTO {Config.SCHEMA}.t_cuota_unidad (
                    id_plan_pago, numero_cuota, fecha_vencimiento,
                    monto_programado, monto_pagado, estado
                )
                VALUES (%s, %s, %s, %s, 0, 'PENDIENTE');
                """,
                (
                    id_plan_pago,
                    c["numero_cuota"],
                    c["fecha_vencimiento"],
                    c["monto_programado"],
                ),
            )

        committed = True
        return id_plan_pago
    except psycopg2.errors.UniqueViolation as exc:
        raise ValueError("DUPLICATE_ACTIVE_PLAN") from exc
    finally:
        db.close_connection(commit=committed)


def _cargar_cuotas_para_planes(db: PostgreSQL, ids_planes: list[int]) -> dict[int, list[dict]]:
    if not ids_planes:
        return {}
    placeholders = ", ".join(["%s"] * len(ids_planes))
    rows = db.execute_query(
        f"""
        SELECT q.id_cuota, q.id_plan_pago, q.numero_cuota, q.fecha_vencimiento,
               q.monto_programado, q.monto_pagado, q.estado,
               q.fecha_ultimo_pago, q.metodo_pago, q.referencia_pago,
               q.observacion_pago, q.id_usuario_cobro,
               COALESCE(NULLIF(pc.nombre_completo, ''), uc.username) AS cobrador_nombre
        FROM {Config.SCHEMA}.t_cuota_unidad q
        LEFT JOIN {Config.SCHEMA}.t_usuario uc ON uc.id_usuario = q.id_usuario_cobro
        LEFT JOIN {Config.SCHEMA}.t_persona pc ON pc.id_persona = uc.id_persona
        WHERE q.id_plan_pago IN ({placeholders})
        ORDER BY q.id_plan_pago ASC, q.numero_cuota ASC;
        """,
        tuple(ids_planes),
        fetchall=True,
    ) or []
    grouped: dict[int, list[dict]] = {}
    for r in rows:
        item = _map_cuota(r)
        grouped.setdefault(item["id_plan_pago"], []).append(item)
    return grouped


def obtener_plan_por_id(id_plan_pago: int, id_empresa: int | None = None) -> dict | None:
    db = PostgreSQL()
    db.create_connection()
    try:
        row = db.execute_query(
            f"""
            {_SELECT_PLAN}
            WHERE p.id_plan_pago = %s
              AND (%s IS NULL OR p.id_empresa = %s)
            LIMIT 1;
            """,
            (id_plan_pago, id_empresa, id_empresa),
            fetchone=True,
        )
        plan = _map_plan(row)
        if not plan:
            return None
        cuotas_map = _cargar_cuotas_para_planes(db, [id_plan_pago])
        plan["cuotas"] = cuotas_map.get(id_plan_pago, [])
        return plan
    finally:
        db.close_connection()


def listar_planes(
    id_empresa: int | None = None,
    id_obra: int | None = None,
    id_unidad: int | None = None,
    id_cliente: int | None = None,
    estado: str | None = None,
    moneda: str | None = None,
) -> list[dict]:
    filtros = []
    params = []

    if id_empresa is not None:
        filtros.append("p.id_empresa = %s")
        params.append(id_empresa)
    if id_obra is not None:
        filtros.append("e.id_obra = %s")
        params.append(id_obra)
    if id_unidad is not None:
        filtros.append("p.id_unidad = %s")
        params.append(id_unidad)
    if id_cliente is not None:
        filtros.append("p.id_cliente = %s")
        params.append(id_cliente)
    if estado:
        filtros.append("p.estado = %s")
        params.append(estado)
    if moneda:
        filtros.append("p.moneda = %s")
        params.append(moneda)

    where_sql = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    db = PostgreSQL()
    db.create_connection()
    try:
        rows = db.execute_query(
            f"""
            {_SELECT_PLAN}
            {where_sql}
            ORDER BY p.creado_en DESC, p.id_plan_pago DESC;
            """,
            tuple(params),
            fetchall=True,
        ) or []
        planes = [_map_plan(r) for r in rows]
        ids = [p["id_plan_pago"] for p in planes]
        cuotas_map = _cargar_cuotas_para_planes(db, ids)
        for p in planes:
            p["cuotas"] = cuotas_map.get(p["id_plan_pago"], [])
        return planes
    finally:
        db.close_connection()


def registrar_cobro_cuota_transaccional(
    id_plan_pago: int,
    id_cuota: int,
    monto_abono: Decimal,
    metodo_pago: str,
    referencia_pago: str | None,
    observacion_pago: str | None,
    id_usuario_cobro: int,
    id_empresa: int | None = None,
) -> None:
    db = PostgreSQL()
    db.create_connection()
    committed = False
    try:
        db.cur.execute(
            f"""
            SELECT id_plan_pago, id_empresa, estado
            FROM {Config.SCHEMA}.t_plan_pago_unidad
            WHERE id_plan_pago = %s
            FOR UPDATE;
            """,
            (id_plan_pago,),
        )
        plan_row = db.cur.fetchone()
        if not plan_row:
            raise LookupError("PLAN_NOT_FOUND")
        if id_empresa is not None and int(plan_row[1]) != int(id_empresa):
            raise LookupError("PLAN_NOT_FOUND")
        if plan_row[2] != "ACTIVO":
            raise ValueError(f"PLAN_NOT_ACTIVE:{plan_row[2]}")

        db.cur.execute(
            f"""
            SELECT id_cuota, monto_programado, monto_pagado, estado
            FROM {Config.SCHEMA}.t_cuota_unidad
            WHERE id_cuota = %s AND id_plan_pago = %s
            FOR UPDATE;
            """,
            (id_cuota, id_plan_pago),
        )
        cuota_row = db.cur.fetchone()
        if not cuota_row:
            raise LookupError("CUOTA_NOT_FOUND")

        monto_prog = _dec(cuota_row[1])
        monto_pag = _dec(cuota_row[2])
        estado_cuota = cuota_row[3]

        if estado_cuota in ("PAGADA", "ANULADA"):
            raise ValueError(f"CUOTA_CLOSED:{estado_cuota}")

        saldo = (monto_prog - monto_pag).quantize(Decimal("0.01"))
        if monto_abono > saldo:
            raise ValueError(f"EXCEEDS_BALANCE:{saldo}")

        nuevo_pagado = (monto_pag + monto_abono).quantize(Decimal("0.01"))
        nuevo_estado_cuota = "PAGADA" if nuevo_pagado == monto_prog else "PARCIAL"

        db.cur.execute(
            f"""
            UPDATE {Config.SCHEMA}.t_cuota_unidad
            SET monto_pagado = %s,
                estado = %s,
                fecha_ultimo_pago = CURRENT_TIMESTAMP,
                metodo_pago = %s,
                referencia_pago = %s,
                observacion_pago = %s,
                id_usuario_cobro = %s
            WHERE id_cuota = %s;
            """,
            (
                nuevo_pagado,
                nuevo_estado_cuota,
                metodo_pago,
                referencia_pago,
                observacion_pago,
                id_usuario_cobro,
                id_cuota,
            ),
        )

        db.cur.execute(
            f"""
            SELECT COUNT(*)
            FROM {Config.SCHEMA}.t_cuota_unidad
            WHERE id_plan_pago = %s AND estado <> 'PAGADA';
            """,
            (id_plan_pago,),
        )
        restantes = int(db.cur.fetchone()[0] or 0)
        nuevo_estado_plan = "COMPLETADO" if restantes == 0 else "ACTIVO"

        db.cur.execute(
            f"""
            UPDATE {Config.SCHEMA}.t_plan_pago_unidad
            SET estado = %s,
                actualizado_en = CURRENT_TIMESTAMP
            WHERE id_plan_pago = %s;
            """,
            (nuevo_estado_plan, id_plan_pago),
        )
        committed = True
    finally:
        db.close_connection(commit=committed)


def anular_plan_transaccional(
    id_plan_pago: int,
    motivo: str,
    id_empresa: int | None = None,
) -> None:
    db = PostgreSQL()
    db.create_connection()
    committed = False
    try:
        db.cur.execute(
            f"""
            SELECT id_plan_pago, id_empresa, estado
            FROM {Config.SCHEMA}.t_plan_pago_unidad
            WHERE id_plan_pago = %s
            FOR UPDATE;
            """,
            (id_plan_pago,),
        )
        plan_row = db.cur.fetchone()
        if not plan_row:
            raise LookupError("PLAN_NOT_FOUND")
        if id_empresa is not None and int(plan_row[1]) != int(id_empresa):
            raise LookupError("PLAN_NOT_FOUND")
        if plan_row[2] == "ANULADO":
            raise ValueError("ALREADY_CANCELLED")

        db.cur.execute(
            f"""
            SELECT COALESCE(SUM(monto_pagado), 0)
            FROM {Config.SCHEMA}.t_cuota_unidad
            WHERE id_plan_pago = %s;
            """,
            (id_plan_pago,),
        )
        total_pagado = _dec(db.cur.fetchone()[0])
        if total_pagado > Decimal("0.00"):
            raise ValueError("PLAN_HAS_PAYMENTS")

        db.cur.execute(
            f"""
            UPDATE {Config.SCHEMA}.t_plan_pago_unidad
            SET estado = 'ANULADO',
                motivo_anulacion = %s,
                actualizado_en = CURRENT_TIMESTAMP
            WHERE id_plan_pago = %s;
            """,
            (motivo, id_plan_pago),
        )
        db.cur.execute(
            f"""
            UPDATE {Config.SCHEMA}.t_cuota_unidad
            SET estado = 'ANULADA'
            WHERE id_plan_pago = %s;
            """,
            (id_plan_pago,),
        )
        committed = True
    finally:
        db.close_connection(commit=committed)
