from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import get_current_officer
from app.models import Reply, Ticket, TicketStatus, TicketType, User
from app.schemas import ReplyCreate, ReplyRead, StatusUpdate, TicketWithUsers

# The dependency at router level protects every endpoint below (403 for citizens).
router = APIRouter(
    prefix="/management",
    tags=["management"],
    dependencies=[Depends(get_current_officer)],
)


@router.get("/tickets", response_model=list[TicketWithUsers])
def list_tickets(
    db: Annotated[Session, Depends(get_db)],
    status: TicketStatus | None = None,
    type: TicketType | None = None,
):
    # selectinload fetches citizens and officers in one extra query
    # instead of one query per ticket (the N+1 problem).
    query = (
        select(Ticket)
        .options(selectinload(Ticket.citizen), selectinload(Ticket.officer))
        .order_by(Ticket.created_at.desc())
    )
    if status is not None:
        query = query.where(Ticket.status == status)
    if type is not None:
        query = query.where(Ticket.type == type)

    return db.scalars(query).all()


def _get_ticket_or_404(db: Session, ticket_id: int) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )
    return ticket


@router.patch("/tickets/{ticket_id}/status", response_model=TicketWithUsers)
def update_status(
    ticket_id: int,
    data: StatusUpdate,
    officer: Annotated[User, Depends(get_current_officer)],
    db: Annotated[Session, Depends(get_db)],
):
    ticket = _get_ticket_or_404(db, ticket_id)

    ticket.status = data.status
    if ticket.officer_id is None:
        ticket.officer_id = officer.id

    db.commit()
    db.refresh(ticket)
    return ticket


@router.post(
    "/tickets/{ticket_id}/replies",
    response_model=ReplyRead,
    status_code=status.HTTP_201_CREATED,
)
def reply_to_ticket(
    ticket_id: int,
    data: ReplyCreate,
    officer: Annotated[User, Depends(get_current_officer)],
    db: Annotated[Session, Depends(get_db)],
):
    ticket = _get_ticket_or_404(db, ticket_id)
    if ticket.status == TicketStatus.closed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A closed ticket cannot be replied to",
        )

    reply = Reply(message=data.message, author_id=officer.id)
    ticket.replies.append(reply)
    ticket.status = TicketStatus.answered
    if ticket.officer_id is None:
        ticket.officer_id = officer.id

    db.commit()
    db.refresh(reply)
    return reply
