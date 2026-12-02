import pytest
from fastapi.testclient import TestClient

from analisis.app import crear_app


@pytest.fixture
def cliente(tmp_path):
    app = crear_app(db_url=f"sqlite:///{tmp_path / 'prueba.db'}", web_dir=tmp_path / "sin-web")
    with TestClient(app) as c:
        yield c


@pytest.fixture
def proc(cliente):
    r = cliente.post("/api/procedimientos", json={"nombre": "Ayudas al alquiler", "plantilla": "ejemplo"})
    assert r.status_code == 201
    return r.json()
