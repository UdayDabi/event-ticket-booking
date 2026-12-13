"""Booking endpoints: list my bookings and cancel a booking."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Booking, User
from app.schemas import BookingOut, BookingWithEventOut

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@router.get("/me", response_model=list[BookingWithEventOut])
def my_bookings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The logged-in user's bookings, newest first."""
    return (db.query(Booking).filter(Booking.user_id == user.id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc()).all())


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    # Only the owner may cancel (admins included).
    if booking.user_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "You can only cancel your own bookings")
    if booking.status == "cancelled":
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Booking is already cancelled")
    if booking.event.date_time <= _now():
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Event has already started; booking cannot be cancelled")

    booking.status = "cancelled"
    booking.event.seats_available += booking.tickets  # return seats
    db.commit()
    db.refresh(booking)
    return booking