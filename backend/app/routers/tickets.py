from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Reply, Role, Ticket, User
from app.schemas import TicketCreate, TicketDetail, TicketRead

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post(
    "",
    response_model=TicketRead,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    data: TicketCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    ticket = Ticket(
        type=data.type,
        subject=data.subject,
        description=data.description,
        citizen_id=user.id,
    )
    db.add(ticket)
    # flush sends the INSERT without committing, so the database assigns the id
    # and the tracking number is saved in the same transaction.
    db.flush()

    year = datetime.now(timezone.utc).year
    ticket.tracking_number = f"PQRS-{year}-{ticket.id:06d}"

    db.commit()
    db.refresh(ticket)
    return ticket


@router.get("", response_model=list[TicketRead])
def list_my_tickets(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    query = (
        select(Ticket)
        .where(Ticket.citizen_id == user.id)
        .order_by(Ticket.created_at.desc())
    )
    return db.scalars(query).all()


@router.get("/{ticket_id}", response_model=TicketDetail)
def get_ticket(
    ticket_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    query = (
        select(Ticket)
        .where(Ticket.id == ticket_id)
        .options(selectinload(Ticket.replies).selectinload(Reply.author))
    )
    ticket = db.scalar(query)

    # A citizen gets 404 (not 403) for someone else's ticket,
    # so the API does not reveal that the ticket exists.
    if ticket is None or (
        user.role == Role.citizen and ticket.citizen_id != user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    return ticket
