"""La API del modo navegador (web/src/navegador/api_navegador.py) debe comportarse como la del servidor."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "src" / "navegador"))
from api_navegador import atender  # noqa: E402


class Navegador:
    def __init__(self):
        self.almacen = ""

    def pedir(self, metodo, ruta, cuerpo=None):
        r = json.loads(atender(metodo, ruta, "" if cuerpo is None else json.dumps(cuerpo), self.almacen))
        if metodo != "GET" and r["estado"] < 400:
            self.almacen = json.dumps(r["almacen"])
        return r["estado"], r["cuerpo"]


@pytest.fixture
def nav():
    return Navegador()


def test_mismo_comportamiento_que_el_servidor(nav, cliente):
    e, p = nav.pedir("POST", "/procedimientos", {"nombre": "Ayudas al alquiler", "plantilla": "ejemplo"})
    srv = cliente.post("/api/procedimientos", json={"nombre": "Ayudas al alquiler", "plantilla": "ejemplo"}).json()
    assert e == 201 and p["config"] == srv["config"]
    assert nav.pedir("GET", f"/procedimientos/{p['id']}/resumen")[1] == cliente.get(f"/api/procedimientos/{srv['id']}/resumen").json()
    assert nav.pedir("GET", "/catalogo")[1] == cliente.get("/api/catalogo").json()

    cfg = p["config"]
    cfg["fases"][0]["minutos"] = -1
    cfg["general"]["nombre"] = ""
    e, r = nav.pedir("PUT", f"/procedimientos/{p['id']}", {"version": 1, "config": cfg})
    srv_r = cliente.put(f"/api/procedimientos/{srv['id']}", json={"version": 1, "config": cfg})
    assert e == 422 == srv_r.status_code and r == srv_r.json()


def test_ciclo_completo(nav):
    _, p = nav.pedir("POST", "/procedimientos", {"nombre": "Licencia de obra", "plantilla": "basica"})
    cfg = p["config"]
    cfg["general"]["sia"] = "123456"
    e, g = nav.pedir("PUT", f"/procedimientos/{p['id']}", {"version": 1, "config": cfg})
    assert e == 200 and g["version"] == 2
    assert nav.pedir("PUT", f"/procedimientos/{p['id']}", {"version": 1, "config": cfg})[0] == 409
    assert nav.pedir("GET", "/procedimientos?q=123456")[1][0]["id"] == p["id"]
    assert nav.pedir("GET", "/procedimientos?q=obra")[1][0]["nombre"] == "Licencia de obra"
    e, copia = nav.pedir("POST", f"/procedimientos/{p['id']}/duplicar")
    assert e == 201 and copia["config"]["general"]["nombre"] == "Licencia de obra (copia)"
    assert len(nav.pedir("GET", "/procedimientos")[1]) == 2
    assert nav.pedir("DELETE", f"/procedimientos/{copia['id']}")[0] == 204
    assert nav.pedir("GET", f"/procedimientos/{copia['id']}")[0] == 404
