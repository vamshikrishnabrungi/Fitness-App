from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4
from xml.etree import ElementTree

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.core.database import get_session
from backend.app.core.problems import ProblemError, problem_handler
from backend.app.core.security import current_user_id
from backend.app.maps import router as maps

GPX_NAMESPACE = {"gpx": "http://www.topografix.com/GPX/1/1"}


@pytest.fixture
def export_client(monkeypatch):
    app = FastAPI()
    app.include_router(maps.router)
    app.add_exception_handler(ProblemError, problem_handler)
    session = SimpleNamespace(execute=AsyncMock(return_value=Mock()))
    route = SimpleNamespace(id=uuid4(), name="Test route", owner_athlete_id=uuid4(), visibility="private")
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[current_user_id] = uuid4
    monkeypatch.setattr(maps, "athlete_id", AsyncMock(return_value=route.owner_athlete_id))
    return TestClient(app), session, route


def test_protected_export_preserves_the_raw_export(export_client):
    client, session, route = export_client
    session.execute.return_value.first.return_value = (
        route,
        '{"coordinates":[[0,0],[0.01,0],[0.02,0],[0.03,0]]}',
    )
    endpoint = f"/routes/{route.id}/export.gpx"
    raw = client.get(endpoint)
    protected = client.get(endpoint, params={"redact_endpoints": "true"})

    assert raw.status_code == protected.status_code == 200
    assert b"Test route" in raw.content
    assert b"Test route" not in protected.content
    assert protected.headers["content-type"] == "application/gpx+xml"
    assert protected.headers["cache-control"] == "private, no-store"
    assert protected.headers["content-disposition"].endswith('-shared.gpx"')
    points = ElementTree.fromstring(protected.content).findall(".//gpx:trkpt", GPX_NAMESPACE)
    assert [float(point.attrib["lon"]) for point in points] == [0.01, 0.02]


def test_protected_export_fails_closed_for_short_routes(export_client):
    client, session, route = export_client
    session.execute.return_value.first.return_value = (route, '{"coordinates":[[0,0],[0.001,0]]}')
    response = client.get(f"/routes/{route.id}/export.gpx", params={"redact_endpoints": "true"})

    assert response.status_code == 422
    assert response.json()["code"] == "route_redaction_failed"


def test_protected_export_respects_private_route_ownership(export_client):
    client, session, route = export_client
    route.owner_athlete_id = uuid4()
    session.execute.return_value.first.return_value = (route, '{"coordinates":[[0,0],[0.03,0]]}')
    response = client.get(f"/routes/{route.id}/export.gpx", params={"redact_endpoints": "true"})

    assert response.status_code == 404
    assert response.json()["code"] == "route_not_found"
