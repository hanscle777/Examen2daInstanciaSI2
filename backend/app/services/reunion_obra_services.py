"""
Servicio CU43 – Gestionar reuniones y minutas de obra.

Reglas de negocio:
- Aislamiento estricto por id_empresa derivado del JWT (salvo ADMINISTRADOR global).
- Denegado explícitamente a rol CLIENTE y a roles sin permisos sobre obras.
- Máquina de estados explícita:
  PROGRAMADA -> ABIERTA | CERRADA | CANCELADA
  ABIERTA    -> CERRADA | CANCELADA
  CERRADA / CANCELADA -> estados finales inmutables (no admiten edición ni reapertura).
- El cierre (CERRADA) exige acuerdos registrados y guarda id_usuario_cierre + fecha_cierre.
"""
from datetime import date, datetime
import re

from app.repos import bitacora_repos, reunion_obra_repos as repo
from app.utils.security import es_admin_sistema, obtener_permisos_rol

TIPOS_REUNION = (
    "COMITE_OBRA",
    "TECNICA",
    "SEGURIDAD",
    "COORDINACION",
    "CIERRE",
)

ESTADOS_REUNION = (
    "PROGRAMADA",
    "ABIERTA",
    "CERRADA",
    "CANCELADA",
)

ESTADOS_INICIALES_PERMITIDOS = {"PROGRAMADA", "ABIERTA"}

TRANSICIONES_REUNION = {
    "PROGRAMADA": {"ABIERTA", "CERRADA", "CANCELADA"},
    "ABIERTA": {"CERRADA", "CANCELADA"},
    "CERRADA": set(),
    "CANCELADA": set(),
}

ROLES_GESTION_REUNIONES = {
    "ADMINISTRADOR",
    "ADMINISTRADOR_EMPRESA",
    "JEFE DE OBRA",
    "JEFE_DE_OBRA",
    "SUPERVISOR",
    "SUPERVISOR_OBRA",
}

_HORA_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


class ReunionObraError(ValueError):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _rol(token: dict) -> str:
    return str(token.get("nombre_rol") or "").strip().upper()


def _exigir_lectura(token: dict) -> None:
    rol = _rol(token)
    if rol == "CLIENTE":
        raise ReunionObraError("El rol CLIENTE no tiene acceso a reuniones internas de obra.", 403)
    if es_admin_sistema(token) or rol in ROLES_GESTION_REUNIONES:
        return
    permisos = obtener_permisos_rol(token.get("nombre_rol"))
    if "Visualizar_obras" not in permisos:
        raise ReunionObraError("No tiene permisos para consultar reuniones de obra.", 403)


def _exigir_escritura(token: dict) -> None:
    rol = _rol(token)
    if rol == "CLIENTE":
        raise ReunionObraError("El rol CLIENTE no puede gestionar reuniones de obra.", 403)
    if es_admin_sistema(token) or rol in ROLES_GESTION_REUNIONES:
        return
    permisos = obtener_permisos_rol(token.get("nombre_rol"))
    if not ({"Modificar_obras", "Registrar_obras"} & permisos):
        raise ReunionObraError("No tiene permisos para gestionar reuniones de obra.", 403)


def _entero_positivo(valor, etiqueta: str) -> int:
    try:
        parsed = int(valor)
    except (TypeError, ValueError):
        raise ReunionObraError(f"{etiqueta} debe ser un entero positivo.")
    if parsed <= 0:
        raise ReunionObraError(f"{etiqueta} debe ser un entero positivo.")
    return parsed


def _resolver_empresa(token: dict, id_empresa_solicitada: int | None = None) -> int | None:
    if es_admin_sistema(token):
        if id_empresa_solicitada is not None:
            return _entero_positivo(id_empresa_solicitada, "La empresa solicitada")
        return None
    emp_token = token.get("id_empresa")
    if not emp_token:
        raise ReunionObraError("El token no identifica una empresa autorizada.", 403)
    emp = _entero_positivo(emp_token, "La empresa autenticada")
    if id_empresa_solicitada is not None and int(id_empresa_solicitada) != emp:
        raise ReunionObraError("No tiene autorización para operar sobre otra empresa.", 403)
    return emp


def _texto(valor, etiqueta: str, obligatorio: bool = True, max_len: int | None = None) -> str:
    val = str(valor if valor is not None else "").strip()
    if obligatorio and not val:
        raise ReunionObraError(f"{etiqueta} es obligatorio/a.")
    if max_len and len(val) > max_len:
        raise ReunionObraError(f"{etiqueta} no puede superar {max_len} caracteres.")
    return val


def _parse_date(valor, etiqueta: str, obligatorio: bool = True) -> date | None:
    if valor is None or str(valor).strip() == "":
        if obligatorio:
            raise ReunionObraError(f"{etiqueta} es obligatoria.")
        return None
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return valor
    try:
        return datetime.strptime(str(valor).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        raise ReunionObraError(f"{etiqueta} debe tener formato YYYY-MM-DD.")


def _parse_hora(valor) -> str | None:
    if valor is None or str(valor).strip() == "":
        return None
    hora = str(valor).strip()[:5]
    if not _HORA_RE.match(hora):
        raise ReunionObraError("La hora de inicio debe tener formato HH:MM válido (00:00 a 23:59).")
    return hora


def _log(token: dict, accion: str, descripcion: str, ip: str = "unknown") -> None:
    try:
        bitacora_repos.registrar_bitacora(
            id_usuario=token.get("nro_usuario"),
            modulo="REUNIONES_OBRA",
            accion=accion,
            descripcion=descripcion,
            ip=ip or "unknown",
            estado="EXITOSO",
        )
    except Exception:
        pass


def listar_reuniones(
    token: dict,
    id_obra: int | None = None,
    estado: str | None = None,
    tipo_reunion: str | None = None,
    fecha_desde: str | None = None,
    fecha_hasta: str | None = None,
    q: str | None = None,
    id_empresa_solicitada: int | None = None,
) -> dict:
    _exigir_lectura(token)
    id_empresa = _resolver_empresa(token, id_empresa_solicitada)

    if id_obra is not None:
        id_obra = _entero_positivo(id_obra, "El identificador de obra")
        obra = repo.obtener_obra_con_empresa(id_obra)
        if not obra:
            raise ReunionObraError("La obra indicada no existe.", 404)
        if id_empresa is not None and int(obra["id_empresa"]) != id_empresa:
            raise ReunionObraError("No tiene autorización para consultar reuniones de otra empresa.", 403)

    estado_norm = None
    if estado:
        estado_norm = str(estado).strip().upper()
        if estado_norm not in ESTADOS_REUNION:
            raise ReunionObraError(f"Estado inválido. Valores permitidos: {', '.join(ESTADOS_REUNION)}.")

    tipo_norm = None
    if tipo_reunion:
        tipo_norm = str(tipo_reunion).strip().upper()
        if tipo_norm not in TIPOS_REUNION:
            raise ReunionObraError(f"Tipo de reunión inválido. Valores permitidos: {', '.join(TIPOS_REUNION)}.")

    f_desde = _parse_date(fecha_desde, "La fecha inicial", obligatorio=False)
    f_hasta = _parse_date(fecha_hasta, "La fecha final", obligatorio=False)
    if f_desde and f_hasta and f_hasta < f_desde:
        raise ReunionObraError("La fecha final no puede ser anterior a la fecha inicial.")

    busqueda = _texto(q, "La búsqueda", obligatorio=False, max_len=120) or None

    datos = repo.listar_reuniones(
        id_empresa=id_empresa,
        id_obra=id_obra,
        estado=estado_norm,
        tipo_reunion=tipo_norm,
        fecha_desde=f_desde,
        fecha_hasta=f_hasta,
        q=busqueda,
    )
    return {"success": True, "data": datos}


def obtener_reunion(id_reunion: int, token: dict) -> dict:
    _exigir_lectura(token)
    id_reunion = _entero_positivo(id_reunion, "El identificador de reunión")
    id_empresa = _resolver_empresa(token)
    reunion = repo.obtener_reunion_por_id(id_reunion, id_empresa=id_empresa)
    if not reunion:
        raise ReunionObraError("Reunión de obra no encontrada en su ámbito autorizado.", 404)
    return {"success": True, "data": reunion}


def registrar_reunion(data: dict, token: dict, ip: str = "unknown") -> dict:
    _exigir_escritura(token)
    if not isinstance(data, dict):
        raise ReunionObraError("El cuerpo de la solicitud es inválido.")

    id_obra = _entero_positivo(data.get("id_obra"), "El identificador de obra")
    obra = repo.obtener_obra_con_empresa(id_obra)
    if not obra:
        raise ReunionObraError("La obra indicada no existe.", 404)

    emp_token = _resolver_empresa(token)
    if emp_token is not None and int(obra["id_empresa"]) != emp_token:
        raise ReunionObraError("No puede registrar reuniones en obras de otra empresa.", 403)

    id_empresa_real = int(obra["id_empresa"])
    titulo = _texto(data.get("titulo"), "El título de la reunión", max_len=200)

    tipo_reunion = str(data.get("tipo_reunion") or "COMITE_OBRA").strip().upper()
    if tipo_reunion not in TIPOS_REUNION:
        raise ReunionObraError(f"Tipo de reunión inválido. Valores permitidos: {', '.join(TIPOS_REUNION)}.")

    fecha_reunion = _parse_date(data.get("fecha_reunion"), "La fecha de la reunión", obligatorio=True)
    hora_inicio = _parse_hora(data.get("hora_inicio"))
    ubicacion = _texto(data.get("ubicacion"), "La ubicación", obligatorio=False, max_len=160) or None
    participantes = _texto(data.get("participantes"), "Los participantes", max_len=3000)
    agenda = _texto(data.get("agenda"), "La agenda", obligatorio=False, max_len=4000) or None
    acuerdos = _texto(data.get("acuerdos"), "Los acuerdos o compromisos", max_len=5000)
    observaciones = _texto(data.get("observaciones"), "Las observaciones", obligatorio=False, max_len=3000) or None

    estado = str(data.get("estado") or "PROGRAMADA").strip().upper()
    if estado not in ESTADOS_INICIALES_PERMITIDOS:
        raise ReunionObraError("El estado inicial de una reunión debe ser PROGRAMADA o ABIERTA.")

    codigo = _texto(data.get("codigo"), "El código", obligatorio=False, max_len=40) or None
    if not codigo:
        codigo = repo.generar_codigo_reunion(id_obra)

    id_usuario = _entero_positivo(token.get("nro_usuario"), "Usuario autenticado")
    creada = repo.crear_reunion(
        id_empresa=id_empresa_real,
        id_obra=id_obra,
        codigo=codigo,
        titulo=titulo,
        tipo_reunion=tipo_reunion,
        fecha_reunion=fecha_reunion,
        hora_inicio=hora_inicio,
        ubicacion=ubicacion,
        participantes=participantes,
        agenda=agenda,
        acuerdos=acuerdos,
        observaciones=observaciones,
        estado=estado,
        id_usuario_registro=id_usuario,
    )
    _log(
        token,
        "REGISTRAR_REUNION_OBRA",
        f"Reunión #{creada['id_reunion']} ({creada['codigo']}) registrada en obra {id_obra}.",
        ip,
    )
    return {"success": True, "data": creada}


def actualizar_reunion(id_reunion: int, data: dict, token: dict, ip: str = "unknown") -> dict:
    _exigir_escritura(token)
    if not isinstance(data, dict):
        raise ReunionObraError("El cuerpo de la solicitud es inválido.")

    id_reunion = _entero_positivo(id_reunion, "El identificador de reunión")
    id_empresa = _resolver_empresa(token)
    actual = repo.obtener_reunion_por_id(id_reunion, id_empresa=id_empresa)
    if not actual:
        raise ReunionObraError("Reunión de obra no encontrada en su ámbito autorizado.", 404)

    if actual["estado"] in ("CERRADA", "CANCELADA"):
        raise ReunionObraError(
            f"No se puede editar una reunión en estado {actual['estado']}.",
            409,
        )

    titulo = _texto(data.get("titulo", actual["titulo"]), "El título de la reunión", max_len=200)
    tipo_reunion = str(data.get("tipo_reunion", actual["tipo_reunion"]) or "").strip().upper()
    if tipo_reunion not in TIPOS_REUNION:
        raise ReunionObraError(f"Tipo de reunión inválido. Valores permitidos: {', '.join(TIPOS_REUNION)}.")

    fecha_reunion = _parse_date(data.get("fecha_reunion", actual["fecha_reunion"]), "La fecha de la reunión", obligatorio=True)
    hora_inicio = _parse_hora(data.get("hora_inicio", actual["hora_inicio"]))
    ubicacion = _texto(data.get("ubicacion", actual["ubicacion"]), "La ubicación", obligatorio=False, max_len=160) or None
    participantes = _texto(data.get("participantes", actual["participantes"]), "Los participantes", max_len=3000)
    agenda = _texto(data.get("agenda", actual["agenda"]), "La agenda", obligatorio=False, max_len=4000) or None
    acuerdos = _texto(data.get("acuerdos", actual["acuerdos"]), "Los acuerdos o compromisos", max_len=5000)
    observaciones = _texto(data.get("observaciones", actual["observaciones"]), "Las observaciones", obligatorio=False, max_len=3000) or None

    repo.actualizar_reunion(
        id_reunion=id_reunion,
        titulo=titulo,
        tipo_reunion=tipo_reunion,
        fecha_reunion=fecha_reunion,
        hora_inicio=hora_inicio,
        ubicacion=ubicacion,
        participantes=participantes,
        agenda=agenda,
        acuerdos=acuerdos,
        observaciones=observaciones,
    )
    actualizada = repo.obtener_reunion_por_id(id_reunion, id_empresa=id_empresa)
    _log(token, "ACTUALIZAR_REUNION_OBRA", f"Reunión #{id_reunion} actualizada.", ip)
    return {"success": True, "data": actualizada}


def cambiar_estado_reunion(id_reunion: int, data: dict, token: dict, ip: str = "unknown") -> dict:
    _exigir_escritura(token)
    if not isinstance(data, dict):
        raise ReunionObraError("El cuerpo de la solicitud es inválido.")

    id_reunion = _entero_positivo(id_reunion, "El identificador de reunión")
    id_empresa = _resolver_empresa(token)
    actual = repo.obtener_reunion_por_id(id_reunion, id_empresa=id_empresa)
    if not actual:
        raise ReunionObraError("Reunión de obra no encontrada en su ámbito autorizado.", 404)

    nuevo_estado = str(data.get("estado") or "").strip().upper()
    if nuevo_estado not in ESTADOS_REUNION:
        raise ReunionObraError(f"Estado inválido. Valores permitidos: {', '.join(ESTADOS_REUNION)}.")

    estado_actual = actual["estado"]
    if nuevo_estado == estado_actual:
        return {"success": True, "data": actual}

    permitidos = TRANSICIONES_REUNION.get(estado_actual, set())
    if nuevo_estado not in permitidos:
        raise ReunionObraError(
            f"Transición de estado no permitida: {estado_actual} -> {nuevo_estado}.",
            409,
        )

    acuerdos_actualizados = None
    if data.get("acuerdos") is not None:
        acuerdos_actualizados = _texto(data.get("acuerdos"), "Los acuerdos o compromisos", max_len=5000)

    observaciones_actualizadas = None
    if data.get("observaciones") is not None:
        observaciones_actualizadas = (
            _texto(data.get("observaciones"), "Las observaciones", obligatorio=False, max_len=3000) or None
        )

    acuerdos_efectivos = acuerdos_actualizados if acuerdos_actualizados is not None else (actual.get("acuerdos") or "").strip()
    if nuevo_estado == "CERRADA" and not acuerdos_efectivos:
        raise ReunionObraError("Para cerrar una reunión de obra deben registrarse los acuerdos y compromisos.")

    id_usuario = _entero_positivo(token.get("nro_usuario"), "Usuario autenticado")
    repo.cambiar_estado_reunion(
        id_reunion=id_reunion,
        nuevo_estado=nuevo_estado,
        acuerdos=acuerdos_actualizados,
        observaciones=observaciones_actualizadas,
        id_usuario_cierre=id_usuario if nuevo_estado == "CERRADA" else None,
    )
    actualizada = repo.obtener_reunion_por_id(id_reunion, id_empresa=id_empresa)
    _log(
        token,
        "CAMBIAR_ESTADO_REUNION_OBRA",
        f"Reunión #{id_reunion} cambió de {estado_actual} a {nuevo_estado}.",
        ip,
    )
    return {"success": True, "data": actualizada}
