from tools.cruce_razones import cruzar, filas_para_guardar, resumen

OFS = [
    {"ot": "9484102_L_CO_781", "recurso": "JUAN ANDRES SALCEDO", "razon": "CLIENTE NO ATIENDE", "ok": True},
    {"ot": "483969765_O_CO_1381", "recurso": "EDWIN VELOZA", "razon": "PERMISOS DE ADMINISTRACION", "ok": True},
    {"ot": "483214881", "recurso": "ROSELVER ACOSTA", "razon": "Problemas sistemas de información", "ok": True},
    {"ot": "9500000_L", "recurso": "X", "razon": "CLIENTE NO ATIENDE", "ok": True},
    {"ot": "9511111", "recurso": "Y", "razon": "", "ok": False},
]
APP = [
    {"orden": "9484102", "motivo": "CLIENTE NO ATIENDE", "estado": "autorizada", "respondido_por_nombre": "Ana Gómez"},
    {"orden": "483214881", "motivo": "PROBLEMAS SISTEMAS DE INFORMACIÓN", "estado": "autorizada", "respondido_por_nombre": "William Reina"},
    {"orden": "9500000", "motivo": "CLIENTE NO ATIENDE", "estado": "rechazada", "respondido_por_nombre": "William Reina"},
    {"orden": "483969765", "motivo": "MAL AGENDADO/MAL PROGRAMADO", "estado": "pendiente", "respondido_por_nombre": None},
]


def test_sin_autorizacion_incluye_pendientes_y_sin_solicitud():
    r = cruzar(OFS, APP)
    assert [x["orden"] for x in r["sin_autorizacion"]] == ["483969765"]
    assert r["sin_autorizacion"][0]["tecnico"] == "EDWIN VELOZA"


def test_razon_igual_ignora_tildes_y_mayusculas():
    r = cruzar(OFS, APP)
    assert r["razon_distinta"] == []


def test_razon_distinta():
    app = [dict(APP[0], motivo="MAL AGENDADO/MAL PROGRAMADO")]
    r = cruzar(OFS[:1], app)
    assert r["razon_distinta"][0]["motivo_app"] == "MAL AGENDADO/MAL PROGRAMADO"
    assert r["razon_distinta"][0]["motivo_ofs"] == "CLIENTE NO ATIENDE"


def test_rechazada_y_razonada():
    r = cruzar(OFS, APP)
    assert [x["orden"] for x in r["rechazadas_razonadas"]] == ["9500000"]
    assert "9500000" not in [x["orden"] for x in r["sin_autorizacion"]]


def test_reenvio_autorizado_gana_sobre_rechazo():
    app = [dict(APP[2]), dict(APP[2], estado="autorizada")]
    r = cruzar(OFS[3:4], app)
    assert r["rechazadas_razonadas"] == [] and r["sin_autorizacion"] == []


def test_vacio():
    assert cruzar([], APP) == {"sin_autorizacion": [], "razon_distinta": [], "rechazadas_razonadas": [], "autorizadas": []}


def test_filas_y_resumen():
    r = cruzar(OFS, APP)
    filas = filas_para_guardar(r, "2026-12-12")
    assert {f["tipo"] for f in filas} == {"sin_autorizacion", "rechazada", "autorizada"}
    assert all(f["fecha"] == "2026-12-12" for f in filas)
    texto = resumen(r)
    assert "Razonadas sin autorización: 1" in texto and "483969765" in texto


def test_autorizadas_quedan_en_el_cruce_con_quien_autorizo():
    r = cruzar(OFS, APP)
    assert [(x["orden"], x["autorizo"]) for x in r["autorizadas"]] == [("9484102", "Ana Gómez"), ("483214881", "William Reina")]
    filas = filas_para_guardar(r, "2026-12-12")
    por_orden = {f["orden"]: f for f in filas}
    assert len(filas) == 4  # todas las razonadas con razón leída
    assert por_orden["9484102"]["tipo"] == "autorizada" and por_orden["9484102"]["respondio"] == "Ana Gómez"
    assert por_orden["9500000"]["tipo"] == "rechazada" and por_orden["9500000"]["respondio"] == "William Reina"
    assert por_orden["483969765"]["respondio"] is None


def test_razon_distinta_guarda_quien_autorizo():
    app = [dict(APP[0], motivo="MAL AGENDADO/MAL PROGRAMADO")]
    f = filas_para_guardar(cruzar(OFS[:1], app), "2026-12-12")
    assert f == [{"orden": "9484102", "fecha": "2026-12-12", "tecnico": "JUAN ANDRES SALCEDO", "motivo_ofs": "CLIENTE NO ATIENDE",
                  "motivo_app": "MAL AGENDADO/MAL PROGRAMADO", "tipo": "razon_distinta", "respondio": "Ana Gómez"}]
