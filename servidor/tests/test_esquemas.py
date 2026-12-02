import pytest
from pydantic import ValidationError

from analisis import calculos, catalogo
from analisis.esquemas import ConfigProcedimiento


def cfg_dict():
    return catalogo.plantilla_ejemplo("Prueba").model_dump()


@pytest.mark.parametrize("plantilla", ["basica", "ejemplo"])
def test_plantillas_validas(plantilla):
    cfg = catalogo.PLANTILLAS[plantilla]("Prueba")
    assert any(f.activa for f in cfg.fases)


def test_grupo_inexistente():
    d = cfg_dict()
    d["fases"][0]["personal"] = [{"grupo": "ZZ", "personas": 1}]
    with pytest.raises(ValidationError, match="usa el grupo ZZ"):
        ConfigProcedimiento.model_validate(d)


def test_ids_repetidos():
    d = cfg_dict()
    d["fases"][1]["id"] = d["fases"][0]["id"]
    with pytest.raises(ValidationError, match="repetidos en fases"):
        ConfigProcedimiento.model_validate(d)


def test_sin_fases_activas():
    d = cfg_dict()
    for f in d["fases"]:
        f["activa"] = False
    with pytest.raises(ValidationError, match="al menos una fase activa"):
        ConfigProcedimiento.model_validate(d)


def test_regla_sin_destino():
    d = cfg_dict()
    d["reglas"][1]["destino"] = None
    with pytest.raises(ValidationError, match="fase de destino"):
        ConfigProcedimiento.model_validate(d)


def test_medida_porcentaje_mayor_que_100():
    d = cfg_dict()
    d["medidas"][0].update(modo="porcentaje", valor=120)
    with pytest.raises(ValidationError, match="100 %"):
        ConfigProcedimiento.model_validate(d)


def test_medida_subsanacion_en_fase_sin_subsanacion():
    d = cfg_dict()
    m = next(m for m in d["medidas"] if m["parametro"] == "subsanacion")
    m["fase"] = "valoracion"
    with pytest.raises(ValidationError, match="no tiene subsanación"):
        ConfigProcedimiento.model_validate(d)


def test_perfil_mensual():
    d = cfg_dict()
    d["general"]["perfil_mensual"] = [1] * 11
    with pytest.raises(ValidationError, match="12 meses"):
        ConfigProcedimiento.model_validate(d)


def test_resumen_calculos():
    cfg = catalogo.plantilla_ejemplo("Prueba")
    r = calculos.resumen(cfg)
    assert r["plazo_dias_habiles"] == round(3 * 250 / 12)
    assert r["entrada_diaria_media"] == round(4900 / 250, 2)
    val = next(f for f in r["fases"] if f["id"] == "valoracion")
    # 1 A1 + 2 A2 = 3 personas al 75 % de 420 min, 55 min por expediente
    assert val["capacidad_diaria"] == round(3 * 0.75 * 420 / 55, 2)
    assert val["coste_anual_personal"] == 52000 + 2 * 43000
    assert val["utilizacion"] > 1  # el cuello de botella del ejemplo
    rev = next(f for f in r["fases"] if f["id"] == "revision")
    assert rev["minutos_efectivos"] == 26  # 20 min + 30 % de subsanaciones
    # Cargas: 0,7×5 + 0,3×80 + 1×4 + 2×4 + 1×2
    assert r["cargas"]["por_expediente"] == pytest.approx(41.5)


def test_plazo_en_dias():
    cfg = catalogo.plantilla_basica("x")
    cfg.general.unidad_plazo, cfg.general.plazo = "habiles", 30
    assert calculos.plazo_dias_habiles(cfg) == 30
    cfg.general.unidad_plazo, cfg.general.plazo = "naturales", 365
    assert calculos.plazo_dias_habiles(cfg) == 250
