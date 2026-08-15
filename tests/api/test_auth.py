from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from services.api.app.db import Base, get_db
from services.api.app.main import app


def _client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "auth_test.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_register_login_me_and_unique_username(tmp_path):
    client = _client(tmp_path)

    r = client.post("/auth/register", json={"username": "Alice_01", "password": "secret123"})
    assert r.status_code == 201
    assert r.json()["username"] == "alice_01"

    dup = client.post("/auth/register", json={"username": "alice_01", "password": "secret123"})
    assert dup.status_code == 409

    bad = client.post("/auth/login", json={"username": "alice_01", "password": "wrongpass"})
    assert bad.status_code == 401

    login = client.post("/auth/login", json={"username": "Alice_01", "password": "secret123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert login.json()["username"] == "alice_01"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "alice_01"

    app.dependency_overrides.clear()


def test_predict_requires_auth(tmp_path):
    client = _client(tmp_path)
    r = client.post(
        "/predict/",
        json={
            "file_path": "storage/uploads/missing.stl",
            "print_params": {
                "layer_height": 0.2,
                "wall_thickness": 2,
                "infill_density": 20,
                "infill_pattern": "grid",
                "nozzle_temperature": 210,
                "bed_temperature": 60,
                "print_speed": 50,
                "material": "pla",
                "fan_speed": 100,
            },
        },
    )
    assert r.status_code == 401
    app.dependency_overrides.clear()
