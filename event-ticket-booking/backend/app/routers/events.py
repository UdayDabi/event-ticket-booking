"""Event endpoints: CRUD (admin), listing, search, booking and add-seats."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_admin
from app.models import Booking, Event, User
from app.schemas import (AddSeatsRequest, BookingOut, BookingRequest, EventIn,
                         EventOut, to_naive_utc)

router = APIRouter(prefix="/api/events", tags=["events"])


def _now() -> datetime:
    """Current time as naive UTC (matches how date_time is stored)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _ensure_code_free(db: Session, code: str, exclude_id: int | None = None) -> None:
    """Reject the request if another event already uses this event code."""
    query = db.query(Event).filter(Event.event_code == code)
    if exclude_id is not None:
        query = query.filter(Event.id != exclude_id)
    if query.first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Event code already exists")


def _get_event_or_404(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(data: EventIn, db: Session = Depends(get_db),
                 _: User = Depends(require_admin)):
    _ensure_code_free(db, data.event_code)
    event = Event(**data.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """All upcoming events, soonest first."""
    return (db.query(Event).filter(Event.date_time > _now())
            .order_by(Event.date_time).all())


# NOTE: /search must be declared before /{event_id} routes so it is not
# mistaken for an event id.
@router.get("/search", response_model=list[EventOut])
def search_events(
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Filter upcoming events. Every filter is optional and filters combine (AND)."""
    query = db.query(Event).filter(Event.date_time > _now())
    if name:
        query = query.filter(Event.name.ilike(f"%{name}%"))
    if venue:
        query = query.filter(Event.venue.ilike(f"%{venue}%"))
    if category:
        query = query.filter(Event.category == category.lower())
    if min_price is not None:
        query = query.filter(Event.ticket_price >= min_price)
    if max_price is not None:
        query = query.filter(Event.ticket_price <= max_price)
    if date_from:
        query = query.filter(Event.date_time >= to_naive_utc(date_from))
    if date_to:
        query = query.filter(Event.date_time <= to_naive_utc(date_to))
    return query.order_by(Event.date_time).all()


@router.put("/{event_id}", response_model=EventOut)
def update_event(event_id: int, data: EventIn, db: Session = Depends(get_db),
                 _: User = Depends(require_admin)):
    event = _get_event_or_404(db, event_id)
    _ensure_code_free(db, data.event_code, exclude_id=event_id)
    for field, value in data.model_dump().items():
        setattr(event, field, value)
    db.commit()
    db.refresh(event)
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: int, db: Session = Depends(get_db),
                 _: User = Depends(require_admin)):
    event = _get_event_or_404(db, event_id)
    # Bookings are financial records, so an event that has any cannot be deleted.
    if db.query(Booking).filter(Booking.event_id == event_id).first():
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Cannot delete an event that has bookings")
    db.delete(event)
    db.commit()


@router.post("/{event_id}/book", response_model=BookingOut,
             status_code=status.HTTP_201_CREATED)
def book_tickets(event_id: int, data: BookingRequest, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    event = _get_event_or_404(db, event_id)
    if event.date_time <= _now():
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Event has already started; booking is closed")
    if data.tickets > event.seats_available:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"Only {event.seats_available} seats available")

    event.seats_available -= data.tickets
    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        tickets=data.tickets,
        total_price=event.ticket_price * data.tickets,  # price locked now
    )
    db.add(booking)
    db.commit()  # seats and booking are saved together (one transaction)
    db.refresh(booking)
    return booking


@router.post("/{event_id}/add-seats", response_model=EventOut)
def add_seats(event_id: int, data: AddSeatsRequest, db: Session = Depends(get_db),
              _: User = Depends(require_admin)):
    event = _get_event_or_404(db, event_id)
    event.seats_available += data.seats
    db.commit()
    db.refresh(event)
    return event