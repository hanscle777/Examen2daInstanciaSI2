"""
Repositorio CU43 – Gestionar reuniones y minutas de obra.
Acceso SQL parametrizado sobre obras.t_reunion_obra.
"""
from app.classes.postgres import PostgreSQL
from app.config import Config


def _iso(valor):
    return valor.isoformat() if hasattr(valor, "isoformat") else valor


_SELECT_REUNION = f"""
    SELECT r.id_reunion, r.id_empresa, r.id_obra,
           o.codigo AS obra_codigo, o.nombre AS obra_nombre,
           r.codigo, r.titulo, r.tipo_reunion, r.fecha_reunion,
           r.hora_inicio, r.ubicacion, r.participantes, r.agenda,
           r.acuerdos, r.observaciones, r.estado,
           r.id_usuario_registro,
           COALESCE(NULLIF(pr.nombre_completo, ''), ur.username) AS creador_nombre,
           r.id_usuario_cierre,
           COALESCE(NULLIF(pc.nombre_completo, ''), uc.username) AS cerrador_nombre,
           r.fecha_cierre, r.creado_en, r.actualizado_en
    FROM {Config.SCHEMA}.t_reunion_obra r
    JOIN {Config.SCHEMA}.t_obra o ON o.id_obra = r.id_obra
    LEFT JOIN {Config.SCHEMA}.t_usuario ur ON ur.id_usuario = r.id_usuario_registro
    LEFT JOIN {Config.SCHEMA}.t_persona pr ON pr.id_persona = ur.id_persona
    LEFT JOIN {Config.SCHEMA}.t_usuario uc ON uc.id_usuario = r.id_usuario_cierre
    LEFT JOIN {Config.SCHEMA}.t_persona pc ON pc.id_persona = uc.id_persona
"""


def _map_reunion(row) -> dict | None:
    if not row:
        return None
    return {
        "id_reunion": row[0],
        "id_empresa": row[1],
        "id_obra": row[2],
        "obra_codigo": row[3],
        "obra_nombre": row[4],
        "codigo": row[5],
        "titulo": row[6],
        "tipo_reunion": row[7],
        "fecha_reunion": _iso(row[8]),
        "hora_inicio": row[9],
        "ubicacion": row[10],
        "participantes": row[11],
        "agenda": row[12],
        "acuerdos": row[13],
        "observaciones": row[14],
        "estado": row[15],
        "id_usuario_registro": row[16],
        "creador_nombre": row[17],
        "id_usuario_cierre": row[18],
        "cerrador_nombre": row[19],
        "fecha_cierre": _iso(row[20]),
        "creado_en": _iso(row[21]),
        "actualizado_en": _iso(row[22]),
    }


def obtener_obra_con_empresa(id_obra: int) -> dict | None:
    db = PostgreSQL()
    db.create_connection()
    try:
        row = db.execute_query(
            f"""
            SELECT id_obra, id_empresa, codigo, nombre, estado_obra
            FROM {Config.SCHEMA}.t_obra
            WHERE id_obra = %s
            LIMIT 1;
            """,
            (id_obra,),
            fetchone=True,
        )
        if not row:
            return None
        return {
            "id_obra": row[0],
            "id_empresa": row[1],
            "codigo": row[2],
            "nombre": row[3],
            "estado_obra": row[4],
        }
    finally:
        db.close_connection()


def generar_codigo_reunion(id_obra: int) -> str:
    db = PostgreSQL()
    db.create_connection()
    try:
        obra_row = db.execute_query(
            f"SELECT codigo FROM {Config.SCHEMA}.t_obra WHERE id_obra = %s LIMIT 1;",
            (id_obra,),
            fetchone=True,
        )
        cod_obra = (obra_row[0] if obra_row and obra_row[0] else f"OBRA{id_obra}").strip().replace(" ", "-")
        count_row = db.execute_query(
            f"SELECT COUNT(*) FROM {Config.SCHEMA}.t_reunion_obra WHERE id_obra = %s;",
            (id_obra,),
            fetchone=True,
        )
        secuencia = int(count_row[0] or 0) + 1
        return f"MIN-{cod_obra}-{secuencia:03d}"[:40]
    finally:
        db.close_connection()


def crear_reunion(
    id_empresa: int,
    id_obra: int,
    codigo: str | None,
    titulo: str,
    tipo_reunion: str,
    fecha_reunion,
    hora_inicio: str | None,
    ubicacion: str | None,
    participantes: str,
    agenda: str | None,
    acuerdos: str,
    observaciones: str | None,
    estado: str,
    id_usuario_registro: int,
) -> dict:
    db = PostgreSQL()
    db.create_connection()
    try:
        row = db.execute_query(
            f"""
            INSERT INTO {Config.SCHEMA}.t_reunion_obra (
                id_empresa, id_obra, codigo, titulo, tipo_reunion,
                fecha_reunion, hora_inicio, ubicacion, participantes,
                agenda, acuerdos, observaciones, estado, id_usuario_registro
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id_reunion;
            """,
            (
                id_empresa,
                id_obra,
                codigo,
                titulo,
                tipo_reunion,
                fecha_reunion,
                hora_inicio,
                ubicacion,
                participantes,
                agenda,
                acuerdos,
                observaciones,
                estado,
                id_usuario_registro,
            ),
            fetchone=True,
            commit=True,
        )
        id_reunion = row[0]
    finally:
        db.close_connection()

    return obtener_reunion_por_id(id_reunion, id_empresa=id_empresa)


def obtener_reunion_por_id(id_reunion: int, id_empresa: int | None = None) -> dict | None:
    db = PostgreSQL()
    db.create_connection()
    try:
        row = db.execute_query(
            f"""
            {_SELECT_REUNION}
            WHERE r.id_reunion = %s
              AND (%s IS NULL OR r.id_empresa = %s)
            LIMIT 1;
            """,
            (id_reunion, id_empresa, id_empresa),
            fetchone=True,
        )
        return _map_reunion(row)
    finally:
        db.close_connection()


def listar_reuniones(
    id_empresa: int | None = None,
    id_obra: int | None = None,
    estado: str | None = None,
    tipo_reunion: str | None = None,
    fecha_desde=None,
    fecha_hasta=None,
    q: str | None = None,
) -> list[dict]:
    filtros = []
    params = []

    if id_empresa is not None:
        filtros.append("r.id_empresa = %s")
        params.append(id_empresa)
    if id_obra is not None:
        filtros.append("r.id_obra = %s")
        params.append(id_obra)
    if estado:
        filtros.append("r.estado = %s")
        params.append(estado)
    if tipo_reunion:
        filtros.append("r.tipo_reunion = %s")
        params.append(tipo_reunion)
    if fecha_desde is not None:
        filtros.append("r.fecha_reunion >= %s")
        params.append(fecha_desde)
    if fecha_hasta is not None:
        filtros.append("r.fecha_reunion <= %s")
        params.append(fecha_hasta)
    if q:
        like = f"%{q}%"
        filtros.append(
            "(r.titulo ILIKE %s OR r.participantes ILIKE %s OR r.acuerdos ILIKE %s OR COALESCE(r.codigo, '') ILIKE %s)"
        )
        params.extend([like, like, like, like])

    where_sql = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    db = PostgreSQL()
    db.create_connection()
    try:
        rows = db.execute_query(
            f"""
            {_SELECT_REUNION}
            {where_sql}
            ORDER BY r.fecha_reunion DESC, r.id_reunion DESC;
            """,
            tuple(params),
            fetchall=True,
        ) or []
        return [_map_reunion(r) for r in rows]
    finally:
        db.close_connection()


def actualizar_reunion(
    id_reunion: int,
    titulo: str,
    tipo_reunion: str,
    fecha_reunion,
    hora_inicio: str | None,
    ubicacion: str | None,
    participantes: str,
    agenda: str | None,
    acuerdos: str,
    observaciones: str | None,
) -> None:
    db = PostgreSQL()
    db.create_connection()
    try:
        db.execute_query(
            f"""
            UPDATE {Config.SCHEMA}.t_reunion_obra
            SET titulo = %s,
                tipo_reunion = %s,
                fecha_reunion = %s,
                hora_inicio = %s,
                ubicacion = %s,
                participantes = %s,
                agenda = %s,
                acuerdos = %s,
                observaciones = %s,
                actualizado_en = CURRENT_TIMESTAMP
            WHERE id_reunion = %s;
            """,
            (
                titulo,
                tipo_reunion,
                fecha_reunion,
                hora_inicio,
                ubicacion,
                participantes,
                agenda,
                acuerdos,
                observaciones,
                id_reunion,
            ),
            commit=True,
        )
    finally:
        db.close_connection()


def cambiar_estado_reunion(
    id_reunion: int,
    nuevo_estado: str,
    acuerdos: str | None = None,
    observaciones: str | None = None,
    id_usuario_cierre: int | None = None,
) -> None:
    db = PostgreSQL()
    db.create_connection()
    try:
        if nuevo_estado == "CERRADA":
            db.execute_query(
                f"""
                UPDATE {Config.SCHEMA}.t_reunion_obra
                SET estado = %s,
                    acuerdos = COALESCE(%s, acuerdos),
                    observaciones = COALESCE(%s, observaciones),
                    id_usuario_cierre = %s,
                    fecha_cierre = CURRENT_TIMESTAMP,
                    actualizado_en = CURRENT_TIMESTAMP
                WHERE id_reunion = %s;
                """,
                (nuevo_estado, acuerdos, observaciones, id_usuario_cierre, id_reunion),
                commit=True,
            )
        else:
            db.execute_query(
                f"""
                UPDATE {Config.SCHEMA}.t_reunion_obra
                SET estado = %s,
                    observaciones = COALESCE(%s, observaciones),
                    actualizado_en = CURRENT_TIMESTAMP
                WHERE id_reunion = %s;
                """,
                (nuevo_estado, observaciones, id_reunion),
                commit=True,
            )
    finally:
        db.close_connection()
