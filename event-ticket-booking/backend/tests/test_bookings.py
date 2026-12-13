"""Tests for booking, cancellation, add-seats and all booking business rules."""
from datetime import datetime, timedelta, timezone

from app.models import Event

EVENTS_URL = "/api/events"
BOOKINGS_URL = "/api/bookings"


def future(days=7):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def event_payload(**overrides):
    payload = {
        "event_code": "EVT001",
        "name": "Rock Night",
        "venue": "City Arena",
        "category": "concert",
        "date_time": future(),
        "ticket_price": 500.0,
        "seats_available": 10,
    }
    payload.update(overrides)
    return payload


def make_event(client, admin_headers, **overrides):
    res = client.post(EVENTS_URL, json=event_payload(**overrides), headers=admin_headers)
    assert res.status_code == 201
    return res.json()


def book(client, headers, event_id, tickets):
    return client.post(f"{EVENTS_URL}/{event_id}/book",
                       json={"tickets": tickets}, headers=headers)


def seats_left(session_factory, event_id):
    with session_factory() as db:
        return db.get(Event, event_id).seats_available


def make_past_event(session_factory, client, admin_headers):
    """Create an event, then push its start time into the past directly in the DB."""
    event = make_event(client, admin_headers, event_code="PAST")
    with session_factory() as db:
        row = db.get(Event, event["id"])
        row.date_time = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
        db.commit()
    return event


class TestBookTickets:
    def test_successful_booking(self, client, admin_headers, user_headers, session_factory):
        event = make_event(client, admin_headers)
        res = book(client, user_headers, event["id"], 2)
        assert res.status_code == 201
        body = res.json()
        assert body["tickets"] == 2
        assert body["total_price"] == 1000.0
        assert body["status"] == "confirmed"
        assert body["event_id"] == event["id"]
        assert "booked_at" in body
        assert seats_left(session_factory, event["id"]) == 8

    def test_requires_login(self, client, admin_headers):
        event = make_event(client, admin_headers)
        res = client.post(f"{EVENTS_URL}/{event['id']}/book", json={"tickets": 1})
        assert res.status_code == 401

    def test_unknown_event_is_404(self, client, user_headers):
        assert book(client, user_headers, 999, 1).status_code == 404

    def test_zero_tickets_rejected(self, client, admin_headers, user_headers, session_factory):
        event = make_event(client, admin_headers)
        assert book(client, user_headers, event["id"], 0).status_code == 422
        assert seats_left(session_factory, event["id"]) == 10

    def test_negative_tickets_rejected(self, client, admin_headers, user_headers, session_factory):
        event = make_event(client, admin_headers)
        assert book(client, user_headers, event["id"], -3).status_code == 422
        assert seats_left(session_factory, event["id"]) == 10

    def test_fractional_tickets_rejected(self, client, admin_headers, user_headers, session_factory):
        event = make_event(client, admin_headers)
        assert book(client, user_headers, event["id"], 1.5).status_code == 422
        assert seats_left(session_factory, event["id"]) == 10

    def test_more_than_available_rejected(self, client, admin_headers, user_headers, session_factory):
        event = make_event(client, admin_headers)
        res = book(client, user_headers, event["id"], 11)
        assert res.status_code == 400
        assert "seats" in res.json()["detail"].lower()
        assert seats_left(session_factory, event["id"]) == 10

    def test_can_book_exactly_all_seats(self, client, admin_headers, user_headers, session_factory):
        event = make_event(client, admin_headers)
        assert book(client, user_headers, event["id"], 10).status_code == 201
        assert seats_left(session_factory, event["id"]) == 0

    def test_sold_out_event_rejected(self, client, admin_headers, user_headers):
        event = make_event(client, admin_headers, seats_available=0)
        assert book(client, user_headers, event["id"], 1).status_code == 400

    def test_past_event_cannot_be_booked(self, client, admin_headers, user_headers, session_factory):
        event = make_past_event(session_factory, client, admin_headers)
        res = book(client, user_headers, event["id"], 1)
        assert res.status_code == 400
        assert "started" in res.json()["detail"].lower() or "past" in res.json()["detail"].lower()
        assert seats_left(session_factory, event["id"]) == 10

    def test_price_is_locked_at_booking_time(self, client, admin_headers, user_headers):
        event = make_event(client, admin_headers)
        booking = book(client, user_headers, event["id"], 2).json()
        client.put(f"{EVENTS_URL}/{event['id']}",
                   json=event_payload(ticket_price=999.0), headers=admin_headers)
        mine = client.get(f"{BOOKINGS_URL}/me", headers=user_headers).json()
        assert mine[0]["id"] == booking["id"]
        assert mine[0]["total_price"] == 1000.0


class TestMyBookings:
    def test_requires_login(self, client):
        assert client.get(f"{BOOKINGS_URL}/me").status_code == 401

    def test_empty_for_new_user(self, client, user_headers):
        res = client.get(f"{BOOKINGS_URL}/me", headers=user_headers)
        assert res.status_code == 200
        assert res.json() == []

    def test_lists_only_own_bookings(self, client, admin_headers, user_headers):
        event = make_event(client, admin_headers)
        book(client, user_headers, event["id"], 1)
        # a second user with their own booking
        client.post("/api/auth/register", json={
            "name": "Ravi", "email": "ravi@example.com", "password": "secret123"})
        token = client.post("/api/auth/login", json={
            "email": "ravi@example.com", "password": "secret123"}).json()["access_token"]
        ravi = {"Authorization": f"Bearer {token}"}
        book(client, ravi, event["id"], 3)

        asha_bookings = client.get(f"{BOOKINGS_URL}/me", headers=user_headers).json()
        ravi_bookings = client.get(f"{BOOKINGS_URL}/me", headers=ravi).json()
        assert [b["tickets"] for b in asha_bookings] == [1]
        assert [b["tickets"] for b in ravi_bookings] == [3]

    def test_booking_includes_event_details(self, client, admin_headers, user_headers):
        event = make_event(client, admin_headers)
        book(client, user_headers, event["id"], 1)
        item = client.get(f"{BOOKINGS_URL}/me", headers=user_headers).json()[0]
        assert item["event"]["name"] == "Rock Night"
        assert item["event"]["event_code"] == "EVT001"


class TestCancelBooking:
    def _booked(self, client, admin_headers, user_headers, tickets=3):
        event = make_event(client, admin_headers)
        booking = book(client, user_headers, event["id"], tickets).json()
        return event, booking

    def test_cancel_returns_seats(self, client, admin_headers, user_headers, session_factory):
        event, booking = self._booked(client, admin_headers, user_headers, tickets=3)
        assert seats_left(session_factory, event["id"]) == 7
        res = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=user_headers)
        assert res.status_code == 200
        assert res.json()["status"] == "cancelled"
        assert seats_left(session_factory, event["id"]) == 10

    def test_requires_login(self, client, admin_headers, user_headers):
        _, booking = self._booked(client, admin_headers, user_headers)
        assert client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel").status_code == 401

    def test_cannot_cancel_twice(self, client, admin_headers, user_headers, session_factory):
        event, booking = self._booked(client, admin_headers, user_headers, tickets=3)
        client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=user_headers)
        res = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=user_headers)
        assert res.status_code == 400
        assert "already" in res.json()["detail"].lower()
        # seats must not be returned a second time
        assert seats_left(session_factory, event["id"]) == 10

    def test_other_user_cannot_cancel(self, client, admin_headers, user_headers, session_factory):
        event, booking = self._booked(client, admin_headers, user_headers, tickets=3)
        client.post("/api/auth/register", json={
            "name": "Ravi", "email": "ravi@example.com", "password": "secret123"})
        token = client.post("/api/auth/login", json={
            "email": "ravi@example.com", "password": "secret123"}).json()["access_token"]
        ravi = {"Authorization": f"Bearer {token}"}
        res = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=ravi)
        assert res.status_code == 403
        assert seats_left(session_factory, event["id"]) == 7

    def test_admin_cannot_cancel_someone_elses_booking(self, client, admin_headers, user_headers):
        _, booking = self._booked(client, admin_headers, user_headers)
        res = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=admin_headers)
        assert res.status_code == 403

    def test_unknown_booking_is_404(self, client, user_headers):
        assert client.post(f"{BOOKINGS_URL}/999/cancel", headers=user_headers).status_code == 404

    def test_cannot_cancel_after_event_started(self, client, admin_headers, user_headers, session_factory):
        event, booking = self._booked(client, admin_headers, user_headers, tickets=3)
        with session_factory() as db:
            row = db.get(Event, event["id"])
            row.date_time = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
            db.commit()
        res = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=user_headers)
        assert res.status_code == 400
        assert "started" in res.json()["detail"].lower()
        assert seats_left(session_factory, event["id"]) == 7


class TestAddSeats:
    def test_admin_can_add_seats(self, client, admin_headers):
        event = make_event(client, admin_headers)
        res = client.post(f"{EVENTS_URL}/{event['id']}/add-seats",
                          json={"seats": 50}, headers=admin_headers)
        assert res.status_code == 200
        assert res.json()["seats_available"] == 60

    def test_normal_user_is_forbidden(self, client, admin_headers, user_headers):
        event = make_event(client, admin_headers)
        res = client.post(f"{EVENTS_URL}/{event['id']}/add-seats",
                          json={"seats": 5}, headers=user_headers)
        assert res.status_code == 403

    def test_requires_login(self, client, admin_headers):
        event = make_event(client, admin_headers)
        res = client.post(f"{EVENTS_URL}/{event['id']}/add-seats", json={"seats": 5})
        assert res.status_code == 401

    def test_zero_seats_rejected(self, client, admin_headers):
        event = make_event(client, admin_headers)
        res = client.post(f"{EVENTS_URL}/{event['id']}/add-seats",
                          json={"seats": 0}, headers=admin_headers)
        assert res.status_code == 422

    def test_negative_seats_rejected(self, client, admin_headers):
        event = make_event(client, admin_headers)
        res = client.post(f"{EVENTS_URL}/{event['id']}/add-seats",
                          json={"seats": -5}, headers=admin_headers)
        assert res.status_code == 422

    def test_unknown_event_is_404(self, client, admin_headers):
        res = client.post(f"{EVENTS_URL}/999/add-seats",
                          json={"seats": 5}, headers=admin_headers)
        assert res.status_code == 404

class TestDeleteEventWithBookings:
    def test_cannot_delete_event_that_has_bookings(self, client, admin_headers, user_headers, session_factory):
        event = make_event(client, admin_headers)
        book(client, user_headers, event["id"], 2)
        res = client.delete(f"{EVENTS_URL}/{event['id']}", headers=admin_headers)
        assert res.status_code == 409
        assert "booking" in res.json()["detail"].lower()
        # event must still exist with its seats untouched
        assert seats_left(session_factory, event["id"]) == 8

    def test_can_delete_event_without_bookings(self, client, admin_headers):
        event = make_event(client, admin_headers)
        res = client.delete(f"{EVENTS_URL}/{event['id']}", headers=admin_headers)
        assert res.status_code == 204