"""
Servicio CU44 – Gestionar planes de cuotas y cobros de unidades inmobiliarias.

Reglas de negocio:
- Aritmética financiera estricta con Decimal(15, 2); prohibido float en cálculos.
- Generador determinista de N cuotas: ajuste exacto de centavos en la última cuota
  para garantizar sum(cuotas) == monto_financiado.
- Un solo plan ACTIVO o COMPLETADO por unidad inmobiliaria.
- Validación multi-tenant estricta: unidad y cliente CRM deben pertenecer a la misma
  empresa autorizada por el JWT (incluso para ADMINISTRADOR global).
- Cierre automático del plan a COMPLETADO al saldar el 100 % de las cuotas.
- Anulación permitida únicamente si total_cobrado_cuotas == 0.00.
- Rol CLIENTE solo puede consultar sus propios planes (solo lectura).
"""
import calendar
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_DOWN, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from app.repos import bitacora_repos, crm_repos, plan_pago_repos as repo
from app.utils.security import es_admin_sistema, obtener_permisos_rol

MONEDAS_PERMITIDAS = ("BOB", "USD")
FRECUENCIAS_PERMITIDAS = ("MENSUAL", "QUINCENAL", "TRIMESTRAL")
ESTADOS_PLAN = ("ACTIVO", "COMPLETADO", "ANULADO")
ESTADOS_CUOTA = ("PENDIENTE", "PARCIAL", "PAGADA", "ANULADA")
METODOS_PAGO = ("TRANSFERENCIA", "EFECTIVO", "CHEQUE", "TARJETA", "DEPOSITO", "QR")

ROLES_GESTION_PLANES = {
    "ADMINISTRADOR",
    "ADMINISTRADOR_EMPRESA",
    "JEFE DE OBRA",
    "JEFE_DE_OBRA",
}

PERMISOS_LECTURA_PLANES = {
    "Visualizar_clientes",
    "Gestionar_comercializacion",
    "Visualizar_control_costos",
    "Visualizar_obras",
}

PERMISOS_ESCRITURA_PLANES = {
    "Modificar_clientes",
    "Registrar_clientes",
    "Gestionar_comercializacion",
    "Registrar_costos_ejecutados",
}

TWO_PLACES = Decimal("0.01")


class PlanPagoError(ValueError):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def hoy_bolivia() -> date:
    return datetime.now(ZoneInfo("America/La_Paz")).date()


def _rol(token: dict) -> str:
    return str(token.get("nombre_rol") or "").strip().upper()


def _entero_positivo(valor, etiqueta: str) -> int:
    try:
        parsed = int(valor)
    except (TypeError, ValueError):
        raise PlanPagoError(f"{etiqueta} debe ser un entero positivo.")
    if parsed <= 0:
        raise PlanPagoError(f"{etiqueta} debe ser un entero positivo.")
    return parsed


def _parse_decimal(valor, etiqueta: str, permitir_cero: bool = False) -> Decimal:
    if valor is None or str(valor).strip() == "":
        raise PlanPagoError(f"{etiqueta} es obligatorio/a.")
    try:
        dec = Decimal(str(valor).strip()).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        raise PlanPagoError(f"{etiqueta} debe ser un monto numérico válido.")
    if permitir_cero:
        if dec < Decimal("0.00"):
            raise PlanPagoError(f"{etiqueta} no puede ser negativo/a.")
    else:
        if dec <= Decimal("0.00"):
            raise PlanPagoError(f"{etiqueta} debe ser mayor a cero.")
    if dec >= Decimal("10000000000000.00"):
        raise PlanPagoError(f"{etiqueta} excede el límite numérico permitido.")
    return dec


def _texto(valor, etiqueta: str, obligatorio: bool = True, max_len: int | None = None) -> str:
    val = str(valor if valor is not None else "").strip()
    if obligatorio and not val:
        raise PlanPagoError(f"{etiqueta} es obligatorio/a.")
    if max_len and len(val) > max_len:
        raise PlanPagoError(f"{etiqueta} no puede superar {max_len} caracteres.")
    return val


def _parse_date(valor, etiqueta: str, obligatorio: bool = True) -> date | None:
    if valor is None or str(valor).strip() == "":
        if obligatorio:
            raise PlanPagoError(f"{etiqueta} es obligatoria.")
        return None
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return valor
    try:
        return datetime.strptime(str(valor).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        raise PlanPagoError(f"{etiqueta} debe tener formato YYYY-MM-DD.")


def _exigir_lectura_interna(token: dict) -> None:
    rol = _rol(token)
    if es_admin_sistema(token) or rol in ROLES_GESTION_PLANES:
        return
    permisos = obtener_permisos_rol(token.get("nombre_rol"))
    if not (PERMISOS_LECTURA_PLANES & permisos):
        raise PlanPagoError("No tiene permisos para consultar planes de cuotas y cobros.", 403)


def _exigir_escritura(token: dict) -> None:
    rol = _rol(token)
    if rol == "CLIENTE":
        raise PlanPagoError("El rol CLIENTE no puede crear ni modificar planes de pago.", 403)
    if es_admin_sistema(token) or rol in ROLES_GESTION_PLANES:
        return
    permisos = obtener_permisos_rol(token.get("nombre_rol"))
    if not (PERMISOS_ESCRITURA_PLANES & permisos):
        raise PlanPagoError("No tiene permisos para gestionar planes de cuotas y cobros.", 403)


def _resolver_empresa(token: dict, id_empresa_solicitada: int | None = None) -> int | None:
    if es_admin_sistema(token):
        if id_empresa_solicitada is not None:
            return _entero_positivo(id_empresa_solicitada, "La empresa solicitada")
        return None
    emp_token = token.get("id_empresa")
    if not emp_token:
        raise PlanPagoError("El token no identifica una empresa autorizada.", 403)
    emp = _entero_positivo(emp_token, "La empresa autenticada")
    if id_empresa_solicitada is not None and int(id_empresa_solicitada) != emp:
        raise PlanPagoError("No tiene autorización para consultar u operar sobre otra empresa.", 403)
    return emp


def _resolver_cliente_autenticado(token: dict) -> tuple[int, int]:
    id_usuario = _entero_positivo(token.get("nro_usuario"), "Usuario autenticado")
    id_empresa = _entero_positivo(token.get("id_empresa"), "Empresa autenticada")
    id_cliente = crm_repos.obtener_id_cliente_por_usuario_empresa(id_usuario, id_empresa)
    if id_cliente is None:
        raise PlanPagoError("El usuario autenticado no tiene un perfil de cliente CRM asociado.", 404)
    return int(id_cliente), id_empresa


def _log(token: dict, accion: str, descripcion: str, ip: str = "unknown") -> None:
    try:
        bitacora_repos.registrar_bitacora(
            id_usuario=token.get("nro_usuario"),
            modulo="PLANES_PAGO",
            accion=accion,
            descripcion=descripcion,
            ip=ip or "unknown",
            estado="EXITOSO",
        )
    except Exception:
        pass


def _sumar_meses(base: date, meses: int) -> date:
    total_meses = (base.year * 12 + (base.month - 1)) + meses
    anio = total_meses // 12
    mes = (total_meses % 12) + 1
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    return date(anio, mes, min(base.day, ultimo_dia))


def generar_cronograma_cuotas(
    monto_financiado: Decimal,
    numero_cuotas: int,
    frecuencia: str,
    fecha_inicio: date,
) -> list[dict]:
    """
    Genera N cuotas con precisión exacta Decimal(15, 2).
    Las primeras N-1 cuotas usan truncamiento a centavo (ROUND_DOWN) y la cuota N
    absorbe el remanente exacto para garantizar sum(cuotas) == monto_financiado.
    """
    monto_financiado = _parse_decimal(monto_financiado, "El monto financiado", permitir_cero=False)
    if not isinstance(numero_cuotas, int) or numero_cuotas < 1 or numero_cuotas > 360:
        raise PlanPagoError("El número de cuotas debe estar entre 1 y 360.")

    frecuencia_norm = str(frecuencia or "MENSUAL").strip().upper()
    if frecuencia_norm not in FRECUENCIAS_PERMITIDAS:
        raise PlanPagoError(f"Frecuencia inválida. Valores permitidos: {', '.join(FRECUENCIAS_PERMITIDAS)}.")

    cuota_base = (monto_financiado / Decimal(numero_cuotas)).quantize(TWO_PLACES, rounding=ROUND_DOWN)
    if cuota_base <= Decimal("0.00"):
        raise PlanPagoError("El monto financiado es insuficiente para dividirse en esa cantidad de cuotas.")

    cuotas = []
    acumulado = Decimal("0.00")
    for idx in range(1, numero_cuotas + 1):
        if idx < numero_cuotas:
            monto_cuota = cuota_base
            acumulado += monto_cuota
        else:
            monto_cuota = (monto_financiado - acumulado).quantize(TWO_PLACES)

        if frecuencia_norm == "QUINCENAL":
            vencimiento = fecha_inicio + timedelta(days=15 * (idx - 1))
        elif frecuencia_norm == "MENSUAL":
            vencimiento = _sumar_meses(fecha_inicio, idx - 1)
        else:
            vencimiento = _sumar_meses(fecha_inicio, 3 * (idx - 1))

        cuotas.append(
            {
                "numero_cuota": idx,
                "fecha_vencimiento": vencimiento,
                "monto_programado": monto_cuota,
            }
        )
    return cuotas


def _enriquecer_plan(plan_raw: dict, fecha_corte: date, incluir_cuotas: bool = True) -> dict:
    plan = dict(plan_raw)
    monto_total = Decimal(str(plan["monto_total"])).quantize(TWO_PLACES)
    cuota_inicial = Decimal(str(plan["cuota_inicial"])).quantize(TWO_PLACES)
    monto_financiado = Decimal(str(plan["monto_financiado"])).quantize(TWO_PLACES)
    estado_plan = plan["estado"]

    total_cobrado_cuotas = Decimal("0.00")
    monto_en_mora = Decimal("0.00")
    cuotas_pagadas = 0
    cuotas_vencidas = 0
    cuotas_serializadas = []

    for c_raw in plan.get("cuotas") or []:
        c = dict(c_raw)
        prog = Decimal(str(c["monto_programado"])).quantize(TWO_PLACES)
        pag = Decimal(str(c["monto_pagado"])).quantize(TWO_PLACES)
        saldo = (prog - pag).quantize(TWO_PLACES)
        venc_date = _parse_date(c["fecha_vencimiento"], "Vencimiento", obligatorio=True)

        en_mora = (
            estado_plan == "ACTIVO"
            and c["estado"] in ("PENDIENTE", "PARCIAL")
            and venc_date < fecha_corte
        )
        estado_efectivo = "VENCIDA" if en_mora else c["estado"]

        total_cobrado_cuotas += pag
        if c["estado"] == "PAGADA":
            cuotas_pagadas += 1
        if en_mora:
            cuotas_vencidas += 1
            monto_en_mora += saldo

        c["monto_programado"] = float(prog)
        c["monto_pagado"] = float(pag)
        c["saldo_cuota"] = float(saldo)
        c["en_mora"] = en_mora
        c["estado_efectivo"] = estado_efectivo
        cuotas_serializadas.append(c)

    saldo_pendiente = (monto_financiado - total_cobrado_cuotas).quantize(TWO_PLACES)
    if estado_plan == "ANULADO":
        saldo_pendiente = Decimal("0.00")
        monto_en_mora = Decimal("0.00")

    total_recaudado = (
        (cuota_inicial + total_cobrado_cuotas).quantize(TWO_PLACES)
        if estado_plan != "ANULADO"
        else Decimal("0.00")
    )
    porcentaje_cobro = (
        float(((total_cobrado_cuotas / monto_financiado) * Decimal("100")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP))
        if monto_financiado > Decimal("0.00")
        else 0.0
    )

    plan["monto_total"] = float(monto_total)
    plan["cuota_inicial"] = float(cuota_inicial)
    plan["monto_financiado"] = float(monto_financiado)
    plan["total_cobrado_cuotas"] = float(total_cobrado_cuotas)
    plan["total_recaudado"] = float(total_recaudado)
    plan["saldo_pendiente"] = float(saldo_pendiente)
    plan["monto_en_mora"] = float(monto_en_mora)
    plan["cuotas_pagadas"] = cuotas_pagadas
    plan["cuotas_vencidas"] = cuotas_vencidas
    plan["tiene_mora"] = cuotas_vencidas > 0
    plan["porcentaje_cobro_cuotas"] = porcentaje_cobro

    if incluir_cuotas:
        plan["cuotas"] = cuotas_serializadas
    else:
        plan.pop("cuotas", None)
    return plan


def crear_plan_pago(data: dict, token: dict, ip: str = "unknown", fecha_corte: date | None = None) -> dict:
    _exigir_escritura(token)
    if not isinstance(data, dict):
        raise PlanPagoError("El cuerpo de la solicitud es inválido.")

    id_unidad = _entero_positivo(data.get("id_unidad"), "El identificador de unidad")
    id_cliente = _entero_positivo(data.get("id_cliente"), "El identificador de cliente")

    unidad = repo.obtener_unidad_con_empresa(id_unidad)
    if not unidad:
        raise PlanPagoError("La unidad inmobiliaria indicada no existe.", 404)

    cliente = repo.obtener_cliente_con_empresa(id_cliente)
    if not cliente:
        raise PlanPagoError("El cliente CRM indicado no existe.", 404)

    emp_token = _resolver_empresa(token)
    if emp_token is not None and int(unidad["id_empresa"]) != emp_token:
        raise PlanPagoError("No puede crear planes de pago sobre unidades de otra empresa.", 403)
    if emp_token is not None and int(cliente["id_empresa"]) != emp_token:
        raise PlanPagoError("No puede asociar un cliente perteneciente a otra empresa.", 403)
    if int(unidad["id_empresa"]) != int(cliente["id_empresa"]):
        raise PlanPagoError("La unidad inmobiliaria y el cliente deben pertenecer a la misma empresa.", 400)

    if repo.existe_plan_activo_unidad(id_unidad):
        raise PlanPagoError(
            "La unidad seleccionada ya cuenta con un plan de pago activo o completado.",
            409,
        )

    moneda = str(data.get("moneda") or "BOB").strip().upper()
    if moneda not in MONEDAS_PERMITIDAS:
        raise PlanPagoError(f"Moneda inválida. Valores permitidos: {', '.join(MONEDAS_PERMITIDAS)}.")

    monto_total = _parse_decimal(data.get("monto_total"), "El monto total", permitir_cero=False)
    cuota_inicial = _parse_decimal(
        data.get("cuota_inicial") if data.get("cuota_inicial") not in (None, "") else "0",
        "La cuota inicial",
        permitir_cero=True,
    )
    if cuota_inicial >= monto_total:
        raise PlanPagoError("La cuota inicial debe ser menor al monto total para generar cuotas financiadas.")

    monto_financiado = (monto_total - cuota_inicial).quantize(TWO_PLACES)
    numero_cuotas = _entero_positivo(data.get("numero_cuotas"), "El número de cuotas")
    if numero_cuotas > 360:
        raise PlanPagoError("El número de cuotas no puede superar 360.")

    frecuencia = str(data.get("frecuencia") or "MENSUAL").strip().upper()
    if frecuencia not in FRECUENCIAS_PERMITIDAS:
        raise PlanPagoError(f"Frecuencia inválida. Valores permitidos: {', '.join(FRECUENCIAS_PERMITIDAS)}.")

    fecha_inicio = _parse_date(data.get("fecha_inicio"), "La fecha del primer vencimiento", obligatorio=True)
    observaciones = _texto(data.get("observaciones"), "Las observaciones", obligatorio=False, max_len=3000) or None
    codigo = _texto(data.get("codigo"), "El código del plan", obligatorio=False, max_len=40) or None
    if not codigo:
        codigo = repo.generar_codigo_plan(id_unidad, unidad.get("unidad_codigo"))

    cuotas = generar_cronograma_cuotas(
        monto_financiado=monto_financiado,
        numero_cuotas=numero_cuotas,
        frecuencia=frecuencia,
        fecha_inicio=fecha_inicio,
    )

    id_usuario = _entero_positivo(token.get("nro_usuario"), "Usuario autenticado")
    id_empresa_real = int(unidad["id_empresa"])

    try:
        id_plan = repo.crear_plan_con_cuotas(
            id_empresa=id_empresa_real,
            id_unidad=id_unidad,
            id_cliente=id_cliente,
            codigo=codigo,
            moneda=moneda,
            monto_total=monto_total,
            cuota_inicial=cuota_inicial,
            monto_financiado=monto_financiado,
            numero_cuotas=numero_cuotas,
            frecuencia=frecuencia,
            fecha_inicio=fecha_inicio,
            observaciones=observaciones,
            id_usuario_registro=id_usuario,
            cuotas=cuotas,
        )
    except ValueError as exc:
        if str(exc) == "DUPLICATE_ACTIVE_PLAN":
            raise PlanPagoError(
                "La unidad seleccionada ya cuenta con un plan de pago activo o completado.",
                409,
            ) from exc
        raise

    creado = repo.obtener_plan_por_id(id_plan, id_empresa=id_empresa_real)
    corte = fecha_corte or hoy_bolivia()
    _log(
        token,
        "CREAR_PLAN_PAGO",
        f"Plan #{id_plan} ({codigo}) creado para unidad {id_unidad} por {moneda} {monto_total} en {numero_cuotas} cuotas.",
        ip,
    )
    return {"success": True, "data": _enriquecer_plan(creado, corte, incluir_cuotas=True)}


def listar_planes_pago(
    token: dict,
    id_obra: int | None = None,
    id_unidad: int | None = None,
    id_cliente: int | None = None,
    estado: str | None = None,
    moneda: str | None = None,
    solo_mora: bool = False,
    id_empresa_solicitada: int | None = None,
    fecha_corte: date | None = None,
) -> dict:
    corte = fecha_corte or hoy_bolivia()

    estado_norm = None
    if estado:
        estado_norm = str(estado).strip().upper()
        if estado_norm not in ESTADOS_PLAN:
            raise PlanPagoError(f"Estado inválido. Valores permitidos: {', '.join(ESTADOS_PLAN)}.")

    moneda_norm = None
    if moneda:
        moneda_norm = str(moneda).strip().upper()
        if moneda_norm not in MONEDAS_PERMITIDAS:
            raise PlanPagoError(f"Moneda inválida. Valores permitidos: {', '.join(MONEDAS_PERMITIDAS)}.")

    if id_obra is not None:
        id_obra = _entero_positivo(id_obra, "El identificador de obra")
    if id_unidad is not None:
        id_unidad = _entero_positivo(id_unidad, "El identificador de unidad")

    if _rol(token) == "CLIENTE":
        id_cliente_propio, id_empresa = _resolver_cliente_autenticado(token)
        if id_cliente is not None and int(id_cliente) != id_cliente_propio:
            raise PlanPagoError("No tiene autorización para consultar planes de otros clientes.", 403)
        raw_list = repo.listar_planes(
            id_empresa=id_empresa,
            id_obra=id_obra,
            id_unidad=id_unidad,
            id_cliente=id_cliente_propio,
            estado=estado_norm,
            moneda=moneda_norm,
        )
    else:
        _exigir_lectura_interna(token)
        id_empresa = _resolver_empresa(token, id_empresa_solicitada)
        if id_cliente is not None:
            id_cliente = _entero_positivo(id_cliente, "El identificador de cliente")
        raw_list = repo.listar_planes(
            id_empresa=id_empresa,
            id_obra=id_obra,
            id_unidad=id_unidad,
            id_cliente=id_cliente,
            estado=estado_norm,
            moneda=moneda_norm,
        )

    enriquecidos = [_enriquecer_plan(p, corte, incluir_cuotas=False) for p in raw_list]
    if solo_mora:
        enriquecidos = [p for p in enriquecidos if p["tiene_mora"]]
    return {"success": True, "data": enriquecidos}


def obtener_plan_pago(id_plan_pago: int, token: dict, fecha_corte: date | None = None) -> dict:
    id_plan_pago = _entero_positivo(id_plan_pago, "El identificador del plan de pago")
    corte = fecha_corte or hoy_bolivia()

    if _rol(token) == "CLIENTE":
        id_cliente_propio, id_empresa = _resolver_cliente_autenticado(token)
        plan = repo.obtener_plan_por_id(id_plan_pago, id_empresa=id_empresa)
        if not plan or int(plan["id_cliente"]) != id_cliente_propio:
            raise PlanPagoError("Plan de pago no encontrado en su cuenta de cliente.", 404)
        return {"success": True, "data": _enriquecer_plan(plan, corte, incluir_cuotas=True)}

    _exigir_lectura_interna(token)
    id_empresa = _resolver_empresa(token)
    plan = repo.obtener_plan_por_id(id_plan_pago, id_empresa=id_empresa)
    if not plan:
        raise PlanPagoError("Plan de pago no encontrado en su ámbito autorizado.", 404)
    return {"success": True, "data": _enriquecer_plan(plan, corte, incluir_cuotas=True)}


def obtener_resumen_cartera(
    token: dict,
    id_obra: int | None = None,
    id_empresa_solicitada: int | None = None,
    fecha_corte: date | None = None,
) -> dict:
    corte = fecha_corte or hoy_bolivia()

    if id_obra is not None:
        id_obra = _entero_positivo(id_obra, "El identificador de obra")

    if _rol(token) == "CLIENTE":
        id_cliente_propio, id_empresa = _resolver_cliente_autenticado(token)
        raw_list = repo.listar_planes(id_empresa=id_empresa, id_obra=id_obra, id_cliente=id_cliente_propio)
    else:
        _exigir_lectura_interna(token)
        id_empresa = _resolver_empresa(token, id_empresa_solicitada)
        raw_list = repo.listar_planes(id_empresa=id_empresa, id_obra=id_obra)

    por_moneda: dict[str, dict] = {}
    planes_activos = 0
    planes_completados = 0
    planes_anulados = 0
    planes_con_mora = 0

    for p_raw in raw_list:
        estado = p_raw["estado"]
        if estado == "ACTIVO":
            planes_activos += 1
        elif estado == "COMPLETADO":
            planes_completados += 1
        elif estado == "ANULADO":
            planes_anulados += 1

        if estado == "ANULADO":
            continue

        moneda = p_raw["moneda"]
        bucket = por_moneda.setdefault(
            moneda,
            {
                "moneda": moneda,
                "cantidad_planes": 0,
                "monto_total_pactado": Decimal("0.00"),
                "total_cuotas_iniciales": Decimal("0.00"),
                "total_financiado": Decimal("0.00"),
                "total_cobrado_cuotas": Decimal("0.00"),
                "total_recaudado": Decimal("0.00"),
                "saldo_por_cobrar": Decimal("0.00"),
                "monto_en_mora": Decimal("0.00"),
                "cuotas_vencidas": 0,
            },
        )
        enriq = _enriquecer_plan(p_raw, corte, incluir_cuotas=False)
        if enriq["tiene_mora"]:
            planes_con_mora += 1

        bucket["cantidad_planes"] += 1
        bucket["monto_total_pactado"] += Decimal(str(enriq["monto_total"])).quantize(TWO_PLACES)
        bucket["total_cuotas_iniciales"] += Decimal(str(enriq["cuota_inicial"])).quantize(TWO_PLACES)
        bucket["total_financiado"] += Decimal(str(enriq["monto_financiado"])).quantize(TWO_PLACES)
        bucket["total_cobrado_cuotas"] += Decimal(str(enriq["total_cobrado_cuotas"])).quantize(TWO_PLACES)
        bucket["total_recaudado"] += Decimal(str(enriq["total_recaudado"])).quantize(TWO_PLACES)
        bucket["saldo_por_cobrar"] += Decimal(str(enriq["saldo_pendiente"])).quantize(TWO_PLACES)
        bucket["monto_en_mora"] += Decimal(str(enriq["monto_en_mora"])).quantize(TWO_PLACES)
        bucket["cuotas_vencidas"] += int(enriq["cuotas_vencidas"])

    monedas_out = []
    for m in sorted(por_moneda.keys()):
        b = por_moneda[m]
        monedas_out.append(
            {
                "moneda": b["moneda"],
                "cantidad_planes": b["cantidad_planes"],
                "monto_total_pactado": float(b["monto_total_pactado"]),
                "total_cuotas_iniciales": float(b["total_cuotas_iniciales"]),
                "total_financiado": float(b["total_financiado"]),
                "total_cobrado_cuotas": float(b["total_cobrado_cuotas"]),
                "total_recaudado": float(b["total_recaudado"]),
                "saldo_por_cobrar": float(b["saldo_por_cobrar"]),
                "monto_en_mora": float(b["monto_en_mora"]),
                "cuotas_vencidas": b["cuotas_vencidas"],
            }
        )

    return {
        "success": True,
        "data": {
            "fecha_corte": corte.isoformat(),
            "planes_activos": planes_activos,
            "planes_completados": planes_completados,
            "planes_anulados": planes_anulados,
            "planes_con_mora": planes_con_mora,
            "por_moneda": monedas_out,
        },
    }


def registrar_cobro_cuota(
    id_plan_pago: int,
    id_cuota: int,
    data: dict,
    token: dict,
    ip: str = "unknown",
    fecha_corte: date | None = None,
) -> dict:
    _exigir_escritura(token)
    if not isinstance(data, dict):
        raise PlanPagoError("El cuerpo de la solicitud es inválido.")

    id_plan_pago = _entero_positivo(id_plan_pago, "El identificador del plan de pago")
    id_cuota = _entero_positivo(id_cuota, "El identificador de la cuota")
    id_empresa = _resolver_empresa(token)

    monto_abono = _parse_decimal(data.get("monto_abono"), "El monto del abono", permitir_cero=False)
    metodo_pago = str(data.get("metodo_pago") or "TRANSFERENCIA").strip().upper()
    if metodo_pago not in METODOS_PAGO:
        raise PlanPagoError(f"Método de pago inválido. Valores permitidos: {', '.join(METODOS_PAGO)}.")

    referencia_pago = _texto(data.get("referencia_pago"), "La referencia de pago", obligatorio=False, max_len=120) or None
    observacion_pago = _texto(data.get("observacion_pago"), "La observación del cobro", obligatorio=False, max_len=2000) or None
    id_usuario = _entero_positivo(token.get("nro_usuario"), "Usuario autenticado")

    try:
        repo.registrar_cobro_cuota_transaccional(
            id_plan_pago=id_plan_pago,
            id_cuota=id_cuota,
            monto_abono=monto_abono,
            metodo_pago=metodo_pago,
            referencia_pago=referencia_pago,
            observacion_pago=observacion_pago,
            id_usuario_cobro=id_usuario,
            id_empresa=id_empresa,
        )
    except LookupError as exc:
        code = str(exc)
        if code == "PLAN_NOT_FOUND":
            raise PlanPagoError("Plan de pago no encontrado en su ámbito autorizado.", 404) from exc
        raise PlanPagoError("La cuota indicada no pertenece al plan de pago.", 404) from exc
    except ValueError as exc:
        msg = str(exc)
        if msg.startswith("PLAN_NOT_ACTIVE:"):
            est = msg.split(":", 1)[1]
            raise PlanPagoError(f"No se pueden registrar cobros en un plan en estado {est}.", 409) from exc
        if msg.startswith("CUOTA_CLOSED:"):
            est = msg.split(":", 1)[1]
            raise PlanPagoError(f"La cuota seleccionada ya se encuentra en estado {est}.", 409) from exc
        if msg.startswith("EXCEEDS_BALANCE:"):
            saldo = msg.split(":", 1)[1]
            raise PlanPagoError(
                f"El monto del abono supera el saldo pendiente de la cuota ({saldo}).",
                400,
            ) from exc
        raise

    actualizado = repo.obtener_plan_por_id(id_plan_pago, id_empresa=id_empresa)
    corte = fecha_corte or hoy_bolivia()
    _log(
        token,
        "REGISTRAR_COBRO_CUOTA",
        f"Cobro de {monto_abono} ({metodo_pago}) registrado en cuota #{id_cuota} del plan #{id_plan_pago}.",
        ip,
    )
    return {"success": True, "data": _enriquecer_plan(actualizado, corte, incluir_cuotas=True)}


def anular_plan_pago(
    id_plan_pago: int,
    data: dict,
    token: dict,
    ip: str = "unknown",
    fecha_corte: date | None = None,
) -> dict:
    _exigir_escritura(token)
    if not isinstance(data, dict):
        raise PlanPagoError("El cuerpo de la solicitud es inválido.")

    id_plan_pago = _entero_positivo(id_plan_pago, "El identificador del plan de pago")
    motivo = _texto(data.get("motivo"), "El motivo de anulación", obligatorio=True, max_len=1000)
    id_empresa = _resolver_empresa(token)

    try:
        repo.anular_plan_transaccional(
            id_plan_pago=id_plan_pago,
            motivo=motivo,
            id_empresa=id_empresa,
        )
    except LookupError as exc:
        raise PlanPagoError("Plan de pago no encontrado en su ámbito autorizado.", 404) from exc
    except ValueError as exc:
        msg = str(exc)
        if msg == "ALREADY_CANCELLED":
            raise PlanPagoError("El plan de pago ya se encuentra anulado.", 409) from exc
        if msg == "PLAN_HAS_PAYMENTS":
            raise PlanPagoError(
                "No se puede anular un plan de pago que ya registra cobros aplicados en sus cuotas.",
                409,
            ) from exc
        raise

    actualizado = repo.obtener_plan_por_id(id_plan_pago, id_empresa=id_empresa)
    corte = fecha_corte or hoy_bolivia()
    _log(token, "ANULAR_PLAN_PAGO", f"Plan de pago #{id_plan_pago} anulado. Motivo: {motivo}", ip)
    return {"success": True, "data": _enriquecer_plan(actualizado, corte, incluir_cuotas=True)}
