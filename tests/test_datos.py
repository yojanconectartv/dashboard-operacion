import json

ESC = 'data/escala_bono.json'
METAS = 'data/metas.json'
SUPERV = {'Darwin Suárez', 'Jeisson Rivas', 'William Reina', 'Edwar Lozano', 'Alexander Pedraza', 'Juan Pablo Forero', 'Oscar Pedrozo'}


def test_escala_tiene_los_parametros_de_conectarapp():
    e = json.load(open(ESC))
    assert (e['piso_pct'], e['bono_piso'], e['bono_100']) == (90, 800000, 1300000)
    assert (e['sobre100_cada_pp'], e['sobre100_incremento'], e['tope_pct']) == (5, 100000, 150)
    assert (e['calidad_rojo_hasta'], e['calidad_verde_desde']) == (85, 92)
    assert (e['efectividad_rojo_hasta'], e['efectividad_verde_desde']) == (75, 78)
    assert (e['ajuste_kpi_pct'], e['bono_fijo_kpi'], e['bono_no_cumple']) == (15, 250000, 200000)


def test_metas_noviembre_son_las_de_la_app():
    m = {(r['mes'], r['supervisor']): r['meta'] for r in json.load(open(METAS))}
    assert round(m[('2026-11', 'Jeisson Rivas')] / 1e6, 1) == 138.2
    assert round(m[('2026-11', 'Edwar Lozano')] / 1e6, 1) == 140.0
    assert {s for (mes, s) in m if mes == '2026-11'} == SUPERV - {'Oscar Pedrozo'}   # Oscar entra en diciembre


def test_metas_solo_supervisores_conocidos():
    assert {r['supervisor'] for r in json.load(open(METAS))} <= SUPERV
