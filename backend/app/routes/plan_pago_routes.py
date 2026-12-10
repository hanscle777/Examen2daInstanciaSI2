"""
Router CU44 – Gestionar planes de cuotas y cobros de unidades inmobiliarias.
Prefijo: /api/planes-pago
"""
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request

from app.services import plan_pago_services as service
from app.utils.security import verificar_token

router = APIRouter(prefix="/api/planes-pago", tags=["Planes de Cuotas y Cobros (CU44)"])


def _ip(request: Request) -> str:
    return request.client.host if request and request.client else "unknown"


def _raise(exc: service.PlanPagoError):
    raise HTTPException(status_code=exc.status_code, detail=str(exc))


@router.get("/catalogos")
def get_catalogos(token: dict = Depends(verificar_token)):
    return {
        "success": True,
        "data": {
            "monedas": list(service.MONEDAS_PERMITIDAS),
            "frecuencias": list(service.FRECUENCIAS_PERMITIDAS),
            "estados_plan": list(service.ESTADOS_PLAN),
            "estados_cuota": list(service.ESTADOS_CUOTA),
            "metodos_pago": list(service.METODOS_PAGO),
        },
    }


@router.get("/resumen")
def get_resumen(
    id_obra: int | None = Query(default=None),
    id_empresa: int | None = Query(default=None),
    token: dict = Depends(verificar_token),
):
    try:
        return service.obtener_resumen_cartera(
            token=token,
            id_obra=id_obra,
            id_empresa_solicitada=id_empresa,
        )
    except service.PlanPagoError as exc:
        _raise(exc)


@router.get("")
def get_planes(
    id_obra: int | None = Query(default=None),
    id_unidad: int | None = Query(default=None),
    id_cliente: int | None = Query(default=None),
    estado: str | None = Query(default=None),
    moneda: str | None = Query(default=None),
    solo_mora: bool = Query(default=False),
    id_empresa: int | None = Query(default=None),
    token: dict = Depends(verificar_token),
):
    try:
        return service.listar_planes_pago(
            token=token,
            id_obra=id_obra,
            id_unidad=id_unidad,
            id_cliente=id_cliente,
            estado=estado,
            moneda=moneda,
            solo_mora=solo_mora,
            id_empresa_solicitada=id_empresa,
        )
    except service.PlanPagoError as exc:
        _raise(exc)


@router.get("/{id_plan_pago}")
def get_plan(
    id_plan_pago: int,
    token: dict = Depends(verificar_token),
):
    try:
        return service.obtener_plan_pago(id_plan_pago, token)
    except service.PlanPagoError as exc:
        _raise(exc)


@router.post("", status_code=201)
def post_plan(
    request: Request,
    data: dict = Body(...),
    token: dict = Depends(verificar_token),
):
    try:
        return service.crear_plan_pago(data, token, _ip(request))
    except service.PlanPagoError as exc:
        _raise(exc)


@router.post("/{id_plan_pago}/cuotas/{id_cuota}/cobros")
def post_cobro_cuota(
    id_plan_pago: int,
    id_cuota: int,
    request: Request,
    data: dict = Body(...),
    token: dict = Depends(verificar_token),
):
    try:
        return service.registrar_cobro_cuota(id_plan_pago, id_cuota, data, token, _ip(request))
    except service.PlanPagoError as exc:
        _raise(exc)


@router.patch("/{id_plan_pago}/anular")
def patch_anular_plan(
    id_plan_pago: int,
    request: Request,
    data: dict = Body(...),
    token: dict = Depends(verificar_token),
):
    try:
        return service.anular_plan_pago(id_plan_pago, data, token, _ip(request))
    except service.PlanPagoError as exc:
        _raise(exc)
