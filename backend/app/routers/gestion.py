from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import get_funcionario_actual
from app.models import EstadoSolicitud, Respuesta, Solicitud, TipoSolicitud, Usuario
from app.schemas import CambioEstado, RespuestaCrear, RespuestaDetalle, SolicitudGestion

router = APIRouter(
    prefix="/gestion",
    tags=["gestion"],
    dependencies=[Depends(get_funcionario_actual)],
)


@router.get("/solicitudes", response_model=list[SolicitudGestion])
def listar_solicitudes(
    db: Annotated[Session, Depends(get_db)],
    estado: EstadoSolicitud | None = None,
    tipo: TipoSolicitud | None = None,
):
    consulta = (
        select(Solicitud)
        .options(selectinload(Solicitud.ciudadano), selectinload(Solicitud.funcionario))
        .order_by(Solicitud.creado_en.desc())
    )
    if estado is not None:
        consulta = consulta.where(Solicitud.estado == estado)
    if tipo is not None:
        consulta = consulta.where(Solicitud.tipo == tipo)

    return db.scalars(consulta).all()


@router.patch("/solicitudes/{solicitud_id}/estado", response_model=SolicitudGestion)
def cambiar_estado(
    solicitud_id: int,
    datos: CambioEstado,
    funcionario: Annotated[Usuario, Depends(get_funcionario_actual)],
    db: Annotated[Session, Depends(get_db)],
):
    solicitud = db.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        )

    solicitud.estado = datos.estado
    if solicitud.funcionario_id is None:
        solicitud.funcionario_id = funcionario.id

    db.commit()
    db.refresh(solicitud)
    return solicitud


@router.post(
    "/solicitudes/{solicitud_id}/respuestas",
    response_model=RespuestaDetalle,
    status_code=status.HTTP_201_CREATED,
)
def responder_solicitud(
    solicitud_id: int,
    datos: RespuestaCrear,
    funcionario: Annotated[Usuario, Depends(get_funcionario_actual)],
    db: Annotated[Session, Depends(get_db)],
):
    solicitud = db.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada",
        )
    if solicitud.estado == EstadoSolicitud.cerrada:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede responder una solicitud cerrada",
        )

    respuesta = Respuesta(mensaje=datos.mensaje, autor_id=funcionario.id)
    solicitud.respuestas.append(respuesta)
    solicitud.estado = EstadoSolicitud.respondida
    if solicitud.funcionario_id is None:
        solicitud.funcionario_id = funcionario.id

    db.commit()
    db.refresh(respuesta)
    return respuesta
