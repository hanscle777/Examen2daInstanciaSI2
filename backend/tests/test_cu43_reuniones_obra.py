"""
Pruebas unitarias CU43 – Gestionar reuniones y minutas de obra.
Aisladas sin conexión a base de datos productiva.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services import reunion_obra_services as service
from app.services.planes_catalog import modulo_ruta

SUPER_ADMIN = {"nro_usuario": 1, "nombre_rol": "ADMINISTRADOR", "id_empresa": 1}
ADMIN_EMP_3 = {"nro_usuario": 10, "nombre_rol": "ADMINISTRADOR_EMPRESA", "id_empresa": 3}
ADMIN_EMP_4 = {"nro_usuario": 20, "nombre_rol": "ADMINISTRADOR_EMPRESA", "id_empresa": 4}
SUPERVISOR_E3 = {"nro_usuario": 15, "nombre_rol": "SUPERVISOR_OBRA", "id_empresa": 3}
CLIENTE_E3 = {"nro_usuario": 30, "nombre_rol": "CLIENTE", "id_empresa": 3}
OBRERO_E3 = {"nro_usuario": 40, "nombre_rol": "ALBAÑIL", "id_empresa": 3}


class FakeReunionObraRepo:
    def __init__(self):
        self.obras = {
            10: {"id_obra": 10, "id_empresa": 3, "codigo": "SCZ-01", "nombre": "Edificio Equipetrol", "estado_obra": "EN_EJECUCION"},
            20: {"id_obra": 20, "id_empresa": 4, "codigo": "LPZ-02", "nombre": "Torre Sopocachi", "estado_obra": "EN_EJECUCION"},
        }
        self.reuniones = {}
        self.seq = 0

    def obtener_obra_con_empresa(self, id_obra):
        return self.obras.get(id_obra)

    def generar_codigo_reunion(self, id_obra):
        obra = self.obras[id_obra]
        existentes = sum(1 for r in self.reuniones.values() if r["id_obra"] == id_obra)
        return f"MIN-{obra['codigo']}-{existentes + 1:03d}"

    def crear_reunion(
        self,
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
    ):
        self.seq += 1
        obra = self.obras[id_obra]
        rec = {
            "id_reunion": self.seq,
            "id_empresa": id_empresa,
            "id_obra": id_obra,
            "obra_codigo": obra["codigo"],
            "obra_nombre": obra["nombre"],
            "codigo": codigo,
            "titulo": titulo,
            "tipo_reunion": tipo_reunion,
            "fecha_reunion": fecha_reunion.isoformat(),
            "hora_inicio": hora_inicio,
            "ubicacion": ubicacion,
            "participantes": participantes,
            "agenda": agenda,
            "acuerdos": acuerdos,
            "observaciones": observaciones,
            "estado": estado,
            "id_usuario_registro": id_usuario_registro,
            "creador_nombre": f"Usuario {id_usuario_registro}",
            "id_usuario_cierre": None,
            "cerrador_nombre": None,
            "fecha_cierre": None,
            "creado_en": "2026-12-10T10:00:00Z",
            "actualizado_en": "2026-12-10T10:00:00Z",
        }
        self.reuniones[self.seq] = rec
        return dict(rec)

    def obtener_reunion_por_id(self, id_reunion, id_empresa=None):
        r = self.reuniones.get(id_reunion)
        if not r:
            return None
        if id_empresa is not None and r["id_empresa"] != id_empresa:
            return None
        return dict(r)

    def listar_reuniones(
        self,
        id_empresa=None,
        id_obra=None,
        estado=None,
        tipo_reunion=None,
        fecha_desde=None,
        fecha_hasta=None,
        q=None,
    ):
        out = []
        for r in self.reuniones.values():
            if id_empresa is not None and r["id_empresa"] != id_empresa:
                continue
            if id_obra is not None and r["id_obra"] != id_obra:
                continue
            if estado and r["estado"] != estado:
                continue
            if tipo_reunion and r["tipo_reunion"] != tipo_reunion:
                continue
            if fecha_desde and r["fecha_reunion"] < fecha_desde.isoformat():
                continue
            if fecha_hasta and r["fecha_reunion"] > fecha_hasta.isoformat():
                continue
            if q and q.lower() not in (r["titulo"] + " " + r["participantes"] + " " + r["acuerdos"]).lower():
                continue
            out.append(dict(r))
        return out

    def actualizar_reunion(
        self,
        id_reunion,
        titulo,
        tipo_reunion,
        fecha_reunion,
        hora_inicio,
        ubicacion,
        participantes,
        agenda,
        acuerdos,
        observaciones,
    ):
        r = self.reuniones[id_reunion]
        r.update(
            {
                "titulo": titulo,
                "tipo_reunion": tipo_reunion,
                "fecha_reunion": fecha_reunion.isoformat(),
                "hora_inicio": hora_inicio,
                "ubicacion": ubicacion,
                "participantes": participantes,
                "agenda": agenda,
                "acuerdos": acuerdos,
                "observaciones": observaciones,
            }
        )

    def cambiar_estado_reunion(self, id_reunion, nuevo_estado, acuerdos=None, observaciones=None, id_usuario_cierre=None):
        r = self.reuniones[id_reunion]
        r["estado"] = nuevo_estado
        if acuerdos is not None:
            r["acuerdos"] = acuerdos
        if observaciones is not None:
            r["observaciones"] = observaciones
        if nuevo_estado == "CERRADA":
            r["id_usuario_cierre"] = id_usuario_cierre
            r["cerrador_nombre"] = f"Usuario {id_usuario_cierre}"
            r["fecha_cierre"] = "2026-12-10T12:00:00Z"


@pytest.fixture
def fake_env(monkeypatch):
    fake_repo = FakeReunionObraRepo()
    monkeypatch.setattr(service, "repo", fake_repo)
    monkeypatch.setattr(service, "obtener_permisos_rol", lambda rol: set())
    monkeypatch.setattr(service.bitacora_repos, "registrar_bitacora", lambda **kwargs: True)
    return fake_repo


def test_modulo_ruta_reuniones_obra_pertenece_a_obras():
    assert modulo_ruta("/api/reuniones-obra") == "obras"
    assert modulo_ruta("/api/reuniones-obra/15/estado") == "obras"


def test_registro_autogenera_codigo_y_respeta_tenant(fake_env):
    res = service.registrar_reunion(
        {
            "id_obra": 10,
            "titulo": "Comité semanal de avance estructural",
            "tipo_reunion": "COMITE_OBRA",
            "fecha_reunion": "2026-12-12",
            "hora_inicio": "09:30",
            "ubicacion": "Sala técnica Obra Equipetrol",
            "participantes": "Ing. Residente, Supervisor Estructural, Maestro Mayor",
            "agenda": "Revisión de vaciado losa piso 4",
            "acuerdos": "Aprobar curado y habilitar encofrado piso 5 el lunes.",
        },
        ADMIN_EMP_3,
    )
    assert res["success"] is True
    assert res["data"]["codigo"] == "MIN-SCZ-01-001"
    assert res["data"]["id_empresa"] == 3
    assert res["data"]["estado"] == "PROGRAMADA"

    # Otra empresa no puede ver ni registrar sobre obra 10
    with pytest.raises(service.ReunionObraError) as exc_other:
        service.registrar_reunion(
            {
                "id_obra": 10,
                "titulo": "Intento cruzado",
                "fecha_reunion": "2026-12-12",
                "participantes": "N/A",
                "acuerdos": "N/A",
            },
            ADMIN_EMP_4,
        )
    assert exc_other.value.status_code == 403

    with pytest.raises(service.ReunionObraError) as exc_view:
        service.obtener_reunion(res["data"]["id_reunion"], ADMIN_EMP_4)
    assert exc_view.value.status_code == 404


def test_bloquea_rol_cliente_y_trabajador_sin_permisos(fake_env):
    with pytest.raises(service.ReunionObraError) as exc_cli:
        service.listar_reuniones(CLIENTE_E3)
    assert exc_cli.value.status_code == 403

    with pytest.raises(service.ReunionObraError) as exc_obr:
        service.listar_reuniones(OBRERO_E3)
    assert exc_obr.value.status_code == 403


def test_super_admin_adopta_empresa_real_de_la_obra(fake_env):
    res = service.registrar_reunion(
        {
            "id_obra": 20,
            "titulo": "Auditoría técnica de seguridad",
            "tipo_reunion": "SEGURIDAD",
            "fecha_reunion": "2026-12-15",
            "participantes": "Supervisión nacional y residente LPZ",
            "acuerdos": "Reforzar señalización perimetral.",
        },
        SUPER_ADMIN,
    )
    assert res["data"]["id_empresa"] == 4


def test_flujo_estados_y_bloqueo_edicion_tras_cierre(fake_env):
    creada = service.registrar_reunion(
        {
            "id_obra": 10,
            "titulo": "Coordinación de instalaciones",
            "tipo_reunion": "COORDINACION",
            "fecha_reunion": "2026-12-14",
            "hora_inicio": "14:00",
            "participantes": "Equipo MEP",
            "acuerdos": "Definir pases de tubería en vigas secundarias.",
        },
        SUPERVISOR_E3,
    )["data"]
    id_r = creada["id_reunion"]

    abierta = service.cambiar_estado_reunion(id_r, {"estado": "ABIERTA"}, SUPERVISOR_E3)["data"]
    assert abierta["estado"] == "ABIERTA"

    editada = service.actualizar_reunion(
        id_r,
        {"titulo": "Coordinación MEP actualizada", "acuerdos": "Pases validados en plano rev 3."},
        SUPERVISOR_E3,
    )["data"]
    assert editada["titulo"] == "Coordinación MEP actualizada"

    cerrada = service.cambiar_estado_reunion(id_r, {"estado": "CERRADA"}, ADMIN_EMP_3)["data"]
    assert cerrada["estado"] == "CERRADA"
    assert cerrada["id_usuario_cierre"] == ADMIN_EMP_3["nro_usuario"]

    # Ya cerrada: no admite edición ni reapertura
    with pytest.raises(service.ReunionObraError) as exc_edit:
        service.actualizar_reunion(id_r, {"titulo": "Cambio tardío"}, ADMIN_EMP_3)
    assert exc_edit.value.status_code == 409

    with pytest.raises(service.ReunionObraError) as exc_trans:
        service.cambiar_estado_reunion(id_r, {"estado": "ABIERTA"}, ADMIN_EMP_3)
    assert exc_trans.value.status_code == 409
