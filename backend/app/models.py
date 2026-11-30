import enum
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Role(str, enum.Enum):
    citizen = "citizen"
    officer = "officer"


class TicketType(str, enum.Enum):
    petition = "petition"
    complaint = "complaint"
    claim = "claim"
    suggestion = "suggestion"


class TicketStatus(str, enum.Enum):
    submitted = "submitted"
    in_progress = "in_progress"
    answered = "answered"
    closed = "closed"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(default=Role.citizen)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Two foreign keys point from tickets to users, so each relationship
    # must say which one it uses.
    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="citizen", foreign_keys="Ticket.citizen_id"
    )
    assigned_tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="officer", foreign_keys="Ticket.officer_id"
    )


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Filled in after the insert, once the id is known (PQRS-2026-000001).
    tracking_number: Mapped[str | None] = mapped_column(
        String(20), unique=True, index=True
    )
    type: Mapped[TicketType] = mapped_column()
    subject: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[TicketStatus] = mapped_column(default=TicketStatus.submitted)
    citizen_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    officer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    citizen: Mapped["User"] = relationship(
        back_populates="tickets", foreign_keys=[citizen_id]
    )
    officer: Mapped["User | None"] = relationship(
        back_populates="assigned_tickets", foreign_keys=[officer_id]
    )
    replies: Mapped[list["Reply"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="Reply.created_at",
    )


class Reply(Base):
    __tablename__ = "replies"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    ticket: Mapped["Ticket"] = relationship(back_populates="replies")
    author: Mapped["User"] = relationship()
