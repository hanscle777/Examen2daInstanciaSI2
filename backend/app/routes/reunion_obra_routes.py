"""
Router CU43 – Gestionar reuniones y minutas de obra.
Prefijo: /api/reuniones-obra
"""
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request

from app.services import reunion_obra_services as service
from app.utils.security import verificar_token

router = APIRouter(prefix="/api/reuniones-obra", tags=["Reuniones de Obra (CU43)"])


def _ip(request: Request) -> str:
    return request.client.host if request and request.client else "unknown"


def _raise(exc: service.ReunionObraError):
    raise HTTPException(status_code=exc.status_code, detail=str(exc))


@router.get("/catalogos")
def get_catalogos(token: dict = Depends(verificar_token)):
    try:
        service._exigir_lectura(token)
        return {
            "success": True,
            "data": {
                "tipos_reunion": list(service.TIPOS_REUNION),
                "estados": list(service.ESTADOS_REUNION),
            },
        }
    except service.ReunionObraError as exc:
        _raise(exc)


@router.get("")
def get_reuniones(
    id_obra: int | None = Query(default=None),
    estado: str | None = Query(default=None),
    tipo_reunion: str | None = Query(default=None),
    fecha_desde: str | None = Query(default=None),
    fecha_hasta: str | None = Query(default=None),
    q: str | None = Query(default=None),
    id_empresa: int | None = Query(default=None),
    token: dict = Depends(verificar_token),
):
    try:
        return service.listar_reuniones(
            token=token,
            id_obra=id_obra,
            estado=estado,
            tipo_reunion=tipo_reunion,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            q=q,
            id_empresa_solicitada=id_empresa,
        )
    except service.ReunionObraError as exc:
        _raise(exc)


@router.get("/{id_reunion}")
def get_reunion(
    id_reunion: int,
    token: dict = Depends(verificar_token),
):
    try:
        return service.obtener_reunion(id_reunion, token)
    except service.ReunionObraError as exc:
        _raise(exc)


@router.post("", status_code=201)
def post_reunion(
    request: Request,
    data: dict = Body(...),
    token: dict = Depends(verificar_token),
):
    try:
        return service.registrar_reunion(data, token, _ip(request))
    except service.ReunionObraError as exc:
        _raise(exc)


@router.put("/{id_reunion}")
def put_reunion(
    id_reunion: int,
    request: Request,
    data: dict = Body(...),
    token: dict = Depends(verificar_token),
):
    try:
        return service.actualizar_reunion(id_reunion, data, token, _ip(request))
    except service.ReunionObraError as exc:
        _raise(exc)


@router.patch("/{id_reunion}/estado")
def patch_estado_reunion(
    id_reunion: int,
    request: Request,
    data: dict = Body(...),
    token: dict = Depends(verificar_token),
):
    try:
        return service.cambiar_estado_reunion(id_reunion, data, token, _ip(request))
    except service.ReunionObraError as exc:
        _raise(exc)
