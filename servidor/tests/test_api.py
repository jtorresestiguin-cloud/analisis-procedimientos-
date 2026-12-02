def test_salud(cliente):
    assert cliente.get("/api/salud").json() == {"estado": "ok"}


def test_catalogo(cliente):
    c = cliente.get("/api/catalogo").json()
    assert {f["id"] for f in c["fases"]} >= {"registro", "notificacion", "recurso"}
    assert len(c["tipos_carga"]) == 19


def test_crear_listar_y_buscar(cliente, proc):
    cliente.post("/api/procedimientos", json={"nombre": "Licencia de obra menor"})
    lista = cliente.get("/api/procedimientos").json()
    assert [p["nombre"] for p in lista] == ["Licencia de obra menor", "Ayudas al alquiler"]
    assert cliente.get("/api/procedimientos", params={"q": "alquiler"}).json()[0]["id"] == proc["id"]
    assert cliente.get("/api/procedimientos", params={"q": "2045871"}).json()[0]["id"] == proc["id"]


def test_guardar_y_control_de_version(cliente, proc):
    cfg = proc["config"]
    cfg["general"]["nombre"] = "Ayudas al alquiler joven"
    cfg["fases"][0]["minutos"] = 3
    r = cliente.put(f"/api/procedimientos/{proc['id']}", json={"version": 1, "config": cfg})
    assert r.status_code == 200
    assert r.json()["version"] == 2
    assert cliente.get(f"/api/procedimientos/{proc['id']}").json()["config"]["fases"][0]["minutos"] == 3
    assert cliente.get("/api/procedimientos").json()[0]["nombre"] == "Ayudas al alquiler joven"
    # Guardar sobre una versión antigua: conflicto
    r = cliente.put(f"/api/procedimientos/{proc['id']}", json={"version": 1, "config": cfg})
    assert r.status_code == 409


def test_errores_en_espanol(cliente, proc):
    cfg = proc["config"]
    cfg["fases"][0]["minutos"] = -1
    cfg["general"]["nombre"] = ""
    r = cliente.put(f"/api/procedimientos/{proc['id']}", json={"version": 1, "config": cfg})
    assert r.status_code == 422
    errores = {e["campo"]: e["mensaje"] for e in r.json()["errores"]}
    assert errores["config.fases.0.minutos"] == "Debe ser mayor o igual que 0"
    assert errores["config.general.nombre"] == "No puede estar vacío"


def test_error_de_coherencia(cliente, proc):
    cfg = proc["config"]
    cfg["fases"][0]["personal"] = [{"grupo": "XX", "personas": 1}]
    r = cliente.put(f"/api/procedimientos/{proc['id']}", json={"version": 1, "config": cfg})
    assert r.status_code == 422
    assert "usa el grupo XX" in r.json()["errores"][0]["mensaje"]


def test_duplicar_y_borrar(cliente, proc):
    r = cliente.post(f"/api/procedimientos/{proc['id']}/duplicar")
    assert r.status_code == 201
    copia = r.json()
    assert copia["config"]["general"]["nombre"] == "Ayudas al alquiler (copia)"
    assert cliente.delete(f"/api/procedimientos/{copia['id']}").status_code == 204
    assert cliente.get(f"/api/procedimientos/{copia['id']}").status_code == 404


def test_resumen(cliente, proc):
    r = cliente.get(f"/api/procedimientos/{proc['id']}/resumen").json()
    assert r["plazo_dias_habiles"] == 62
    assert r["coste_personal_anual"] > 0
    r2 = cliente.post("/api/resumen", json=proc["config"]).json()
    assert r2 == r
