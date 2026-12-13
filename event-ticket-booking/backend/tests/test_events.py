"""Tests for event CRUD, unique event code, listing and search."""
from datetime import datetime, timedelta, timezone

EVENTS_URL = "/api/events"


def future(days=7):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def past(days=7):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def event_payload(**overrides):
    payload = {
        "event_code": "EVT001",
        "name": "Rock Night",
        "venue": "City Arena",
        "category": "concert",
        "date_time": future(),
        "ticket_price": 500.0,
        "seats_available": 100,
    }
    payload.update(overrides)
    return payload


def create(client, headers, **overrides):
    return client.post(EVENTS_URL, json=event_payload(**overrides), headers=headers)


class TestCreateEvent:
    def test_admin_can_create_event(self, client, admin_headers):
        res = create(client, admin_headers)
        assert res.status_code == 201
        body = res.json()
        assert body["event_code"] == "EVT001"
        assert body["seats_available"] == 100
        assert "id" in body

    def test_normal_user_is_forbidden(self, client, user_headers):
        assert create(client, user_headers).status_code == 403

    def test_unauthenticated_is_401(self, client):
        res = client.post(EVENTS_URL, json=event_payload())
        assert res.status_code == 401

    def test_duplicate_event_code_is_rejected(self, client, admin_headers):
        create(client, admin_headers)
        res = create(client, admin_headers, name="Other")
        assert res.status_code == 409
        assert "event code" in res.json()["detail"].lower()

    def test_invalid_category_is_rejected(self, client, admin_headers):
        assert create(client, admin_headers, category="circus").status_code == 422

    def test_negative_price_is_rejected(self, client, admin_headers):
        assert create(client, admin_headers, ticket_price=-1).status_code == 422

    def test_negative_seats_is_rejected(self, client, admin_headers):
        assert create(client, admin_headers, seats_available=-5).status_code == 422


class TestListEvents:
    def test_requires_login(self, client):
        assert client.get(EVENTS_URL).status_code == 401

    def test_lists_only_upcoming_events(self, client, admin_headers, user_headers):
        create(client, admin_headers, event_code="NEW", date_time=future())
        create(client, admin_headers, event_code="OLD", date_time=past())
        res = client.get(EVENTS_URL, headers=user_headers)
        assert res.status_code == 200
        codes = [e["event_code"] for e in res.json()]
        assert codes == ["NEW"]

    def test_sorted_by_date_soonest_first(self, client, admin_headers, user_headers):
        create(client, admin_headers, event_code="LATE", date_time=future(20))
        create(client, admin_headers, event_code="SOON", date_time=future(2))
        codes = [e["event_code"] for e in client.get(EVENTS_URL, headers=user_headers).json()]
        assert codes == ["SOON", "LATE"]


class TestUpdateEvent:
    def test_admin_can_update(self, client, admin_headers):
        event_id = create(client, admin_headers).json()["id"]
        res = client.put(f"{EVENTS_URL}/{event_id}",
                         json=event_payload(name="Renamed"), headers=admin_headers)
        assert res.status_code == 200
        assert res.json()["name"] == "Renamed"

    def test_can_keep_own_event_code(self, client, admin_headers):
        event_id = create(client, admin_headers).json()["id"]
        res = client.put(f"{EVENTS_URL}/{event_id}",
                         json=event_payload(venue="New Venue"), headers=admin_headers)
        assert res.status_code == 200

    def test_cannot_use_another_events_code(self, client, admin_headers):
        create(client, admin_headers, event_code="A")
        second = create(client, admin_headers, event_code="B").json()["id"]
        res = client.put(f"{EVENTS_URL}/{second}",
                         json=event_payload(event_code="A"), headers=admin_headers)
        assert res.status_code == 409

    def test_normal_user_is_forbidden(self, client, admin_headers, user_headers):
        event_id = create(client, admin_headers).json()["id"]
        res = client.put(f"{EVENTS_URL}/{event_id}",
                         json=event_payload(), headers=user_headers)
        assert res.status_code == 403

    def test_unknown_event_is_404(self, client, admin_headers):
        res = client.put(f"{EVENTS_URL}/999", json=event_payload(), headers=admin_headers)
        assert res.status_code == 404


class TestDeleteEvent:
    def test_admin_can_delete(self, client, admin_headers, user_headers):
        event_id = create(client, admin_headers).json()["id"]
        assert client.delete(f"{EVENTS_URL}/{event_id}", headers=admin_headers).status_code == 204
        assert client.get(EVENTS_URL, headers=user_headers).json() == []

    def test_normal_user_is_forbidden(self, client, admin_headers, user_headers):
        event_id = create(client, admin_headers).json()["id"]
        assert client.delete(f"{EVENTS_URL}/{event_id}", headers=user_headers).status_code == 403

    def test_unknown_event_is_404(self, client, admin_headers):
        assert client.delete(f"{EVENTS_URL}/999", headers=admin_headers).status_code == 404


class TestSearchEvents:
    def _seed(self, client, admin_headers):
        create(client, admin_headers, event_code="R1", name="Rock Night", venue="City Arena",
               category="concert", ticket_price=500, date_time=future(5))
        create(client, admin_headers, event_code="T1", name="Hamlet", venue="Grand Theatre",
               category="theatre", ticket_price=300, date_time=future(10))
        create(client, admin_headers, event_code="C1", name="Tech Summit", venue="Expo Hall",
               category="conference", ticket_price=2000, date_time=future(20))

    def _codes(self, client, headers, **params):
        res = client.get(f"{EVENTS_URL}/search", params=params, headers=headers)
        assert res.status_code == 200
        return sorted(e["event_code"] for e in res.json())

    def test_requires_login(self, client):
        assert client.get(f"{EVENTS_URL}/search").status_code == 401

    def test_no_filters_returns_all_upcoming(self, client, admin_headers, user_headers):
        self._seed(client, admin_headers)
        assert self._codes(client, user_headers) == ["C1", "R1", "T1"]

    def test_search_by_name_is_partial_and_case_insensitive(self, client, admin_headers, user_headers):
        self._seed(client, admin_headers)
        assert self._codes(client, user_headers, name="rock") == ["R1"]

    def test_search_by_venue(self, client, admin_headers, user_headers):
        self._seed(client, admin_headers)
        assert self._codes(client, user_headers, venue="theatre") == ["T1"]

    def test_search_by_category(self, client, admin_headers, user_headers):
        self._seed(client, admin_headers)
        assert self._codes(client, user_headers, category="conference") == ["C1"]

    def test_search_by_price_range(self, client, admin_headers, user_headers):
        self._seed(client, admin_headers)
        assert self._codes(client, user_headers, min_price=400, max_price=1000) == ["R1"]

    def test_search_by_date_range(self, client, admin_headers, user_headers):
        self._seed(client, admin_headers)
        assert self._codes(client, user_headers,
                           date_from=future(8), date_to=future(15)) == ["T1"]

    def test_filters_combine(self, client, admin_headers, user_headers):
        self._seed(client, admin_headers)
        assert self._codes(client, user_headers, category="concert", max_price=100) == []

    def test_search_does_not_return_past_events(self, client, admin_headers, user_headers):
        create(client, admin_headers, event_code="OLD", date_time=past())
        assert self._codes(client, user_headers) == []