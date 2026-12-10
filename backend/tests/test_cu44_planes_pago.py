"""
Pruebas unitarias CU44 – Gestionar planes de cuotas y cobros de unidades inmobiliarias.
Aisladas sin conexión a base de datos productiva.
"""
from datetime import date
from decimal import Decimal
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services import plan_pago_services as service
from app.services.planes_catalog import modulo_ruta

SUPER_ADMIN = {"nro_usuario": 1, "nombre_rol": "ADMINISTRADOR", "id_empresa": 1}
ADMIN_EMP_3 = {"nro_usuario": 10, "nombre_rol": "ADMINISTRADOR_EMPRESA", "id_empresa": 3}
ADMIN_EMP_4 = {"nro_usuario": 20, "nombre_rol": "ADMINISTRADOR_EMPRESA", "id_empresa": 4}
CLIENTE_501_E3 = {"nro_usuario": 30, "nombre_rol": "CLIENTE", "id_empresa": 3}
CLIENTE_502_E3 = {"nro_usuario": 31, "nombre_rol": "CLIENTE", "id_empresa": 3}
OBRERO_E3 = {"nro_usuario": 40, "nombre_rol": "ALBAÑIL", "id_empresa": 3}


class FakePlanPagoRepo:
    def __init__(self):
        self.unidades = {
            101: {
                "id_unidad": 101,
                "unidad_codigo": "DPTO-101",
                "unidad_nombre": "Departamento 101",
                "id_obra": 10,
                "obra_codigo": "SCZ-01",
                "obra_nombre": "Torre Equipetrol",
                "id_empresa": 3,
            },
            102: {
                "id_unidad": 102,
                "unidad_codigo": "DPTO-102",
                "unidad_nombre": "Departamento 102",
                "id_obra": 10,
                "obra_codigo": "SCZ-01",
                "obra_nombre": "Torre Equipetrol",
                "id_empresa": 3,
            },
            202: {
                "id_unidad": 202,
                "unidad_codigo": "DPTO-202",
                "unidad_nombre": "Departamento 202",
                "id_obra": 20,
                "obra_codigo": "LPZ-02",
                "obra_nombre": "Edificio Sopocachi",
                "id_empresa": 4,
            },
        }
        self.clientes = {
            501: {
                "id_cliente": 501,
                "id_empresa": 3,
                "nombre_completo": "María Fernández",
                "ci": "4589123",
                "email": "maria@correo.bo",
                "tipo_cliente": "CLIENTE",
                "estado": "GANADO",
            },
            502: {
                "id_cliente": 502,
                "id_empresa": 3,
                "nombre_completo": "Jorge Salazar",
                "ci": "6123987",
                "email": "jorge@correo.bo",
                "tipo_cliente": "CLIENTE",
                "estado": "GANADO",
            },
            601: {
                "id_cliente": 601,
                "id_empresa": 4,
                "nombre_completo": "Cliente Otra Empresa",
                "ci": "7788990",
                "email": "otro@correo.bo",
                "tipo_cliente": "CLIENTE",
                "estado": "GANADO",
            },
        }
        self.planes = {}
        self.cuotas = {}
        self.p_seq = 0
        self.c_seq = 0

    def obtener_unidad_con_empresa(self, id_unidad):
        return self.unidades.get(id_unidad)

    def obtener_cliente_con_empresa(self, id_cliente):
        return self.clientes.get(id_cliente)

    def existe_plan_activo_unidad(self, id_unidad):
        return any(
            p["id_unidad"] == id_unidad and p["estado"] in ("ACTIVO", "COMPLETADO")
            for p in self.planes.values()
        )

    def generar_codigo_plan(self, id_unidad, unidad_codigo=None):
        count = sum(1 for p in self.planes.values() if p["id_unidad"] == id_unidad)
        ref = unidad_codigo or f"U{id_unidad}"
        return f"PP-{ref}-{count + 1:02d}"

    def crear_plan_con_cuotas(
        self,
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
        cuotas,
    ):
        if self.existe_plan_activo_unidad(id_unidad):
            raise ValueError("DUPLICATE_ACTIVE_PLAN")
        self.p_seq += 1
        u = self.unidades[id_unidad]
        c = self.clientes[id_cliente]
        id_p = self.p_seq
        self.planes[id_p] = {
            "id_plan_pago": id_p,
            "id_empresa": id_empresa,
            "id_unidad": id_unidad,
            "unidad_codigo": u["unidad_codigo"],
            "unidad_nombre": u["unidad_nombre"],
            "id_obra": u["id_obra"],
            "obra_codigo": u["obra_codigo"],
            "obra_nombre": u["obra_nombre"],
            "id_cliente": id_cliente,
            "cliente_nombre": c["nombre_completo"],
            "cliente_ci": c["ci"],
            "cliente_email": c["email"],
            "codigo": codigo,
            "moneda": moneda,
            "monto_total": monto_total,
            "cuota_inicial": cuota_inicial,
            "monto_financiado": monto_financiado,
            "numero_cuotas": numero_cuotas,
            "frecuencia": frecuencia,
            "fecha_inicio": fecha_inicio.isoformat(),
            "estado": "ACTIVO",
            "observaciones": observaciones,
            "motivo_anulacion": None,
            "id_usuario_registro": id_usuario_registro,
            "creador_nombre": f"Usuario {id_usuario_registro}",
            "creado_en": "2026-12-10T10:00:00Z",
            "actualizado_en": "2026-12-10T10:00:00Z",
        }
        lista_c = []
        for item in cuotas:
            self.c_seq += 1
            lista_c.append(
                {
                    "id_cuota": self.c_seq,
                    "id_plan_pago": id_p,
                    "numero_cuota": item["numero_cuota"],
                    "fecha_vencimiento": item["fecha_vencimiento"].isoformat(),
                    "monto_programado": item["monto_programado"],
                    "monto_pagado": Decimal("0.00"),
                    "estado": "PENDIENTE",
                    "fecha_ultimo_pago": None,
                    "metodo_pago": None,
                    "referencia_pago": None,
                    "observacion_pago": None,
                    "id_usuario_cobro": None,
                    "cobrador_nombre": None,
                }
            )
        self.cuotas[id_p] = lista_c
        return id_p

    def obtener_plan_por_id(self, id_plan_pago, id_empresa=None):
        p = self.planes.get(id_plan_pago)
        if not p:
            return None
        if id_empresa is not None and p["id_empresa"] != id_empresa:
            return None
        copy = dict(p)
        copy["cuotas"] = [dict(c) for c in self.cuotas.get(id_plan_pago, [])]
        return copy

    def listar_planes(self, id_empresa=None, id_obra=None, id_unidad=None, id_cliente=None, estado=None, moneda=None):
        out = []
        for id_p, p in self.planes.items():
            if id_empresa is not None and p["id_empresa"] != id_empresa:
                continue
            if id_obra is not None and p["id_obra"] != id_obra:
                continue
            if id_unidad is not None and p["id_unidad"] != id_unidad:
                continue
            if id_cliente is not None and p["id_cliente"] != id_cliente:
                continue
            if estado and p["estado"] != estado:
                continue
            if moneda and p["moneda"] != moneda:
                continue
            copy = dict(p)
            copy["cuotas"] = [dict(c) for c in self.cuotas.get(id_p, [])]
            out.append(copy)
        return out

    def registrar_cobro_cuota_transaccional(
        self,
        id_plan_pago,
        id_cuota,
        monto_abono,
        metodo_pago,
        referencia_pago,
        observacion_pago,
        id_usuario_cobro,
        id_empresa=None,
    ):
        p = self.planes.get(id_plan_pago)
        if not p or (id_empresa is not None and p["id_empresa"] != id_empresa):
            raise LookupError("PLAN_NOT_FOUND")
        if p["estado"] != "ACTIVO":
            raise ValueError(f"PLAN_NOT_ACTIVE:{p['estado']}")

        target = next((c for c in self.cuotas[id_plan_pago] if c["id_cuota"] == id_cuota), None)
        if not target:
            raise LookupError("CUOTA_NOT_FOUND")
        if target["estado"] in ("PAGADA", "ANULADA"):
            raise ValueError(f"CUOTA_CLOSED:{target['estado']}")

        saldo = (target["monto_programado"] - target["monto_pagado"]).quantize(Decimal("0.01"))
        if monto_abono > saldo:
            raise ValueError(f"EXCEEDS_BALANCE:{saldo}")

        target["monto_pagado"] = (target["monto_pagado"] + monto_abono).quantize(Decimal("0.01"))
        target["estado"] = "PAGADA" if target["monto_pagado"] == target["monto_programado"] else "PARCIAL"
        target["metodo_pago"] = metodo_pago
        target["referencia_pago"] = referencia_pago
        target["observacion_pago"] = observacion_pago
        target["id_usuario_cobro"] = id_usuario_cobro
        target["cobrador_nombre"] = f"Usuario {id_usuario_cobro}"
        target["fecha_ultimo_pago"] = "2026-12-10T15:00:00Z"

        if all(c["estado"] == "PAGADA" for c in self.cuotas[id_plan_pago]):
            p["estado"] = "COMPLETADO"

    def anular_plan_transaccional(self, id_plan_pago, motivo, id_empresa=None):
        p = self.planes.get(id_plan_pago)
        if not p or (id_empresa is not None and p["id_empresa"] != id_empresa):
            raise LookupError("PLAN_NOT_FOUND")
        if p["estado"] == "ANULADO":
            raise ValueError("ALREADY_CANCELLED")
        if sum(c["monto_pagado"] for c in self.cuotas[id_plan_pago]) > Decimal("0.00"):
            raise ValueError("PLAN_HAS_PAYMENTS")
        p["estado"] = "ANULADO"
        p["motivo_anulacion"] = motivo
        for c in self.cuotas[id_plan_pago]:
            c["estado"] = "ANULADA"


@pytest.fixture
def fake_env(monkeypatch):
    fake_repo = FakePlanPagoRepo()
    monkeypatch.setattr(service, "repo", fake_repo)
    monkeypatch.setattr(service, "obtener_permisos_rol", lambda rol: set())
    monkeypatch.setattr(service.bitacora_repos, "registrar_bitacora", lambda **kwargs: True)
    monkeypatch.setattr(
        service.crm_repos,
        "obtener_id_cliente_por_usuario_empresa",
        lambda id_usuario, id_empresa: {
            (30, 3): 501,
            (31, 3): 502,
        }.get((id_usuario, id_empresa)),
    )
    return fake_repo


def test_modulo_ruta_planes_pago_pertenece_a_crm():
    assert modulo_ruta("/api/planes-pago") == "crm"
    assert modulo_ruta("/api/planes-pago/10/cuotas/2/cobros") == "crm"


def test_generador_cuotas_decimal_ajusta_centavos_y_fin_de_mes():
    cuotas = service.generar_cronograma_cuotas(
        monto_financiado=Decimal("1000.00"),
        numero_cuotas=3,
        frecuencia="MENSUAL",
        fecha_inicio=date(2026, 1, 31),
    )
    assert [c["monto_programado"] for c in cuotas] == [
        Decimal("333.33"),
        Decimal("333.33"),
        Decimal("333.34"),
    ]
    assert sum(c["monto_programado"] for c in cuotas) == Decimal("1000.00")
    assert [c["fecha_vencimiento"] for c in cuotas] == [
        date(2026, 1, 31),
        date(2026, 2, 28),
        date(2026, 3, 31),
    ]


def test_creacion_bloquea_doble_plan_y_cruces_de_empresa(fake_env):
    creado = service.crear_plan_pago(
        {
            "id_unidad": 101,
            "id_cliente": 501,
            "moneda": "USD",
            "monto_total": "100000.00",
            "cuota_inicial": "20000.00",
            "numero_cuotas": 4,
            "frecuencia": "MENSUAL",
            "fecha_inicio": "2026-12-01",
        },
        ADMIN_EMP_3,
        fecha_corte=date(2026, 11, 15),
    )["data"]

    assert creado["codigo"] == "PP-DPTO-101-01"
    assert creado["monto_financiado"] == 80000.0
    assert len(creado["cuotas"]) == 4
    assert all(c["monto_programado"] == 20000.0 for c in creado["cuotas"])

    # No permite segundo plan activo en la misma unidad
    with pytest.raises(service.PlanPagoError) as exc_dup:
        service.crear_plan_pago(
            {
                "id_unidad": 101,
                "id_cliente": 502,
                "moneda": "USD",
                "monto_total": "90000",
                "cuota_inicial": "10000",
                "numero_cuotas": 2,
                "fecha_inicio": "2026-12-01",
            },
            ADMIN_EMP_3,
        )
    assert exc_dup.value.status_code == 409

    # Incluso SUPER_ADMIN no puede cruzar unidad de empresa 3 con cliente de empresa 4
    with pytest.raises(service.PlanPagoError) as exc_cross:
        service.crear_plan_pago(
            {
                "id_unidad": 102,
                "id_cliente": 601,
                "moneda": "BOB",
                "monto_total": "50000",
                "cuota_inicial": "0",
                "numero_cuotas": 2,
                "fecha_inicio": "2026-12-01",
            },
            SUPER_ADMIN,
        )
    assert exc_cross.value.status_code == 400


def test_cobro_parcial_total_cierre_automatico_y_bloqueo_anulacion(fake_env):
    plan = service.crear_plan_pago(
        {
            "id_unidad": 101,
            "id_cliente": 501,
            "moneda": "BOB",
            "monto_total": "15000.00",
            "cuota_inicial": "5000.00",
            "numero_cuotas": 2,
            "frecuencia": "QUINCENAL",
            "fecha_inicio": "2026-11-01",
        },
        ADMIN_EMP_3,
        fecha_corte=date(2026, 11, 10),
    )["data"]
    id_plan = plan["id_plan_pago"]
    c1, c2 = plan["cuotas"][0]["id_cuota"], plan["cuotas"][1]["id_cuota"]

    # Al 2026-11-10 la cuota 1 (2026-11-01) está en mora y la cuota 2 (2026-11-16) no
    assert plan["cuotas"][0]["estado_efectivo"] == "VENCIDA"
    assert plan["cuotas"][1]["estado_efectivo"] == "PENDIENTE"
    assert plan["monto_en_mora"] == 5000.0

    # Abono parcial a cuota 1
    parcial = service.registrar_cobro_cuota(
        id_plan,
        c1,
        {"monto_abono": "2000.00", "metodo_pago": "QR", "referencia_pago": "QR-001"},
        ADMIN_EMP_3,
        fecha_corte=date(2026, 11, 10),
    )["data"]
    assert parcial["cuotas"][0]["estado"] == "PARCIAL"
    assert parcial["cuotas"][0]["saldo_cuota"] == 3000.0
    assert parcial["estado"] == "ACTIVO"

    # Exceso sobre saldo falla con 400
    with pytest.raises(service.PlanPagoError) as exc_over:
        service.registrar_cobro_cuota(id_plan, c1, {"monto_abono": "3000.01"}, ADMIN_EMP_3)
    assert exc_over.value.status_code == 400

    # Anular con pagos previos falla con 409
    with pytest.raises(service.PlanPagoError) as exc_anul:
        service.anular_plan_pago(id_plan, {"motivo": "Error de carga"}, ADMIN_EMP_3)
    assert exc_anul.value.status_code == 409

    # Completar cuota 1 y cuota 2 cierra automáticamente el plan
    service.registrar_cobro_cuota(id_plan, c1, {"monto_abono": "3000.00", "metodo_pago": "TRANSFERENCIA"}, ADMIN_EMP_3)
    completado = service.registrar_cobro_cuota(
        id_plan,
        c2,
        {"monto_abono": "5000.00", "metodo_pago": "TRANSFERENCIA"},
        ADMIN_EMP_3,
        fecha_corte=date(2026, 11, 20),
    )["data"]
    assert completado["estado"] == "COMPLETADO"
    assert completado["saldo_pendiente"] == 0.0
    assert completado["total_recaudado"] == 15000.0
    assert completado["porcentaje_cobro_cuotas"] == 100.0


def test_anulacion_sin_cobros_libera_unidad_y_resumen_separa_monedas(fake_env):
    p1 = service.crear_plan_pago(
        {
            "id_unidad": 101,
            "id_cliente": 501,
            "moneda": "BOB",
            "monto_total": "10000",
            "cuota_inicial": "2000",
            "numero_cuotas": 2,
            "fecha_inicio": "2026-12-01",
        },
        ADMIN_EMP_3,
    )["data"]

    anulado = service.anular_plan_pago(p1["id_plan_pago"], {"motivo": "Cambio de moneda"}, ADMIN_EMP_3)["data"]
    assert anulado["estado"] == "ANULADO"

    # Ahora la unidad 101 permite crear un nuevo plan en USD
    service.crear_plan_pago(
        {
            "id_unidad": 101,
            "id_cliente": 501,
            "moneda": "USD",
            "monto_total": "50000",
            "cuota_inicial": "10000",
            "numero_cuotas": 4,
            "fecha_inicio": "2026-12-01",
        },
        ADMIN_EMP_3,
    )
    service.crear_plan_pago(
        {
            "id_unidad": 102,
            "id_cliente": 502,
            "moneda": "BOB",
            "monto_total": "200000",
            "cuota_inicial": "50000",
            "numero_cuotas": 5,
            "fecha_inicio": "2026-12-01",
        },
        ADMIN_EMP_3,
    )

    resumen = service.obtener_resumen_cartera(ADMIN_EMP_3, fecha_corte=date(2026, 11, 20))["data"]
    assert resumen["planes_activos"] == 2
    assert resumen["planes_anulados"] == 1
    monedas = {m["moneda"]: m for m in resumen["por_moneda"]}
    assert set(monedas.keys()) == {"BOB", "USD"}
    assert monedas["USD"]["total_financiado"] == 40000.0
    assert monedas["BOB"]["total_financiado"] == 150000.0


def test_aislamiento_rol_cliente_solo_ve_sus_planes(fake_env):
    p_501 = service.crear_plan_pago(
        {
            "id_unidad": 101,
            "id_cliente": 501,
            "moneda": "USD",
            "monto_total": "60000",
            "cuota_inicial": "10000",
            "numero_cuotas": 5,
            "fecha_inicio": "2026-12-01",
        },
        ADMIN_EMP_3,
    )["data"]
    p_502 = service.crear_plan_pago(
        {
            "id_unidad": 102,
            "id_cliente": 502,
            "moneda": "USD",
            "monto_total": "70000",
            "cuota_inicial": "10000",
            "numero_cuotas": 5,
            "fecha_inicio": "2026-12-01",
        },
        ADMIN_EMP_3,
    )["data"]

    lista_501 = service.listar_planes_pago(CLIENTE_501_E3)["data"]
    assert [p["id_plan_pago"] for p in lista_501] == [p_501["id_plan_pago"]]

    # Cliente 501 no puede consultar el detalle del plan del cliente 502 ni crear planes
    with pytest.raises(service.PlanPagoError) as exc_ajeno:
        service.obtener_plan_pago(p_502["id_plan_pago"], CLIENTE_501_E3)
    assert exc_ajeno.value.status_code == 404

    with pytest.raises(service.PlanPagoError) as exc_write:
        service.crear_plan_pago({}, CLIENTE_501_E3)
    assert exc_write.value.status_code == 403

    with pytest.raises(service.PlanPagoError) as exc_obr:
        service.listar_planes_pago(OBRERO_E3)
    assert exc_obr.value.status_code == 403
