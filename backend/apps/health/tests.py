import datetime as dt
import pytest
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token

User = get_user_model()


@pytest.mark.django_db
def test_checkin_create_and_list():
    # create test user + token
    u = User.objects.create_user(username="alex", password="pw12345")
    token = Token.objects.create(user=u)

    # auth client with token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION="Token " + token.key)

    # today’s check-in payload
    d = dt.date.today()
    payload = {"date": d.isoformat(), "sleep_hours": "7.5", "fatigue": 3}

    # create check-in
    r = c.post("/api/checkins/", payload, format="json")
    assert r.status_code == 201
    assert r.data["sleep_hours"] == "7.50"

    # fetch check-in by date range
    r = c.get(f"/api/checkins/?start={d.isoformat()}&end={d.isoformat()}")
    assert r.status_code == 200
    assert len(r.data) == 1
    assert r.data[0]["fatigue"] == 3
