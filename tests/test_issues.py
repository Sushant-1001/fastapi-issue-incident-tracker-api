from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_health_and_headers():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert "x-request-id" in res.headers
    assert "x-process-time" in res.headers


def test_issue_crud_lifecycle():
    payload = {
        "title": "VPN tunnel flapping",
        "description": "Intermittent packet loss on Pune-Mumbai link",
        "priority": "high",
    }
    create_res = client.post("/api/v1/issues/", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    issue_id = created["id"]
    assert created["status"] == "open"
    assert created["priority"] == "high"

    list_res = client.get("/api/v1/issues/", params={"status": "open", "priority": "high"})
    assert list_res.status_code == 200
    assert any(item["id"] == issue_id for item in list_res.json())

    get_res = client.get(f"/api/v1/issues/{issue_id}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "VPN tunnel flapping"

    update_res = client.put(
        f"/api/v1/issues/{issue_id}",
        json={"status": "closed"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["status"] == "closed"

    delete_res = client.delete(f"/api/v1/issues/{issue_id}")
    assert delete_res.status_code == 204

    missing_res = client.get(f"/api/v1/issues/{issue_id}")
    assert missing_res.status_code == 404