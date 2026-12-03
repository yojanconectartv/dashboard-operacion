import datetime as dt
import json
import pandas as pd
import pytest
from tools.sugerencias import dias_habiles, festivos_co, generar, tasas

ESC = json.load(open('data/escala_bono.json'))
FEST = festivos_co()
X, Y = 'Arreglos HFC', 'Brownfield'          # X paga poco, Y paga mucho
SUP = 'Jeisson Rivas'
HOY = '2026-11-14'                           # 11 días hábiles transcurridos, 12 por delante (nov: 23)


def dias(mes, n):
    """n días hábiles (lunes a sábado sin festivos) desde el inicio del mes."""
    d, out = dt.date(int(mes[:4]), int(mes[5:]), 1), []
    while len(out) < n:
        if d.weekday() < 6 and d not in FEST:
            out.append(d.isoformat())
        d += dt.timedelta(1)
    return out


def filas(ced, carpeta, mes, n, valor_dia, act_dia=5, ef=0.8, sup=SUP):
    return [dict(mes=mes, dia=d, cedula=ced, supervisor=sup, carpeta=carpeta, valor=int(valor_dia),
                 actividades=act_dia, completadas=round(act_dia * ef)) for d in dias(mes, n)]


def T(ced, carpeta, sup=SUP):
    return dict(cedula=ced, tecnico=f'Tecnico {ced}', supervisor=sup, carpeta=carpeta)


def caso(a_en_y=2.5e6, ef_a_en_y=0.8, act_a_en_y=5, c_d=None, sup2=False):
    """A está en X (rinde 1,0M) y antes rindió a_en_y en Y; B está en Y (rinde 1,2M) y antes rindió 1,1M en X."""
    rend = (filas(1, X, '2026-11', 11, 1.0e6) + filas(1, Y, '2026-10', 10, a_en_y, act_a_en_y, ef_a_en_y)
            + filas(2, Y, '2026-11', 11, 1.2e6) + filas(2, X, '2026-10', 10, 1.1e6))
    asig = [T(1, X), T(2, Y)]
    if c_d:
        f = c_d
        rend += (filas(3, X, '2026-11', 11, 1.0e6) + filas(3, Y, '2026-10', 10, 1.0e6 + f * 1.4e6)
                 + filas(4, Y, '2026-11', 11, 1.2e6) + filas(4, X, '2026-10', 10, 1.1e6))
        asig += [T(3, X), T(4, Y)]
    prod_acum = sum(r['valor'] for r in rend if r['mes'] == '2026-11')
    meta = prod_acum / 11 * 23 / 0.894         # proyección en 89,4 %
    metas = [dict(mes='2026-11', supervisor=SUP, meta=meta, dias_habiles=23)]
    if sup2:
        rend += filas(9, X, '2026-11', 11, 1.0e6, sup='William Reina') + filas(9, Y, '2026-10', 10, 9e6, sup='William Reina')
        asig += [T(9, X, 'William Reina')]
        metas.append(dict(mes='2026-11', supervisor='William Reina', meta=30e6, dias_habiles=23))
    resumen = [dict(mes='2026-11', supervisor=SUP, calidad=0.88), dict(mes='2026-11', supervisor='William Reina', calidad=0.88)]
    return dict(rend=pd.DataFrame(rend), asig=pd.DataFrame(asig), metas=metas, resumen=resumen, escala=ESC, festivos=FEST)


def sup(res, nombre=SUP):
    return next(s for s in res['supervisores'] if s['supervisor'] == nombre)


def test_dias_habiles_nov_2026():
    assert dias_habiles(dt.date(2026, 11, 1), dt.date(2026, 11, 30), FEST) == 23


def test_situacion_proyecta_y_ubica_escalon():
    s = sup(generar(hoy=HOY, **caso(a_en_y=1.0e6)))['situacion']
    assert s['cumpl_proy'] == pytest.approx(0.894, abs=1e-6)
    assert s['bono']['ppto'] == 0
    assert s['siguiente'] == {'desde': 0.90, 'bono': 800000}
    assert s['falta_pesos'] > 0


def test_sugiere_intercambio_que_cruza_escalon():
    s = sup(generar(hoy=HOY, **caso()))
    assert len(s['intercambios']) == 1
    i = s['intercambios'][0]
    assert {i['a'], i['b']} == {'Tecnico 1', 'Tecnico 2'}
    assert i['delta_prod'] == pytest.approx(12 * 1.4e6, rel=1e-6)
    assert i['bono']['ppto'] >= 800000
    assert s['mensaje'] == 'Intercambio sugerido'


def test_rechaza_si_efectividad_cae_a_rojo():
    s = sup(generar(hoy=HOY, **caso(ef_a_en_y=0.2, act_a_en_y=40)))
    assert s['intercambios'] == []
    assert s['mensaje'] == 'No hace falta mover a nadie'


def test_no_hace_falta_mover():
    s = sup(generar(hoy=HOY, **caso(a_en_y=1.0e6)))
    assert s['intercambios'] == [] and s['mensaje'] == 'No hace falta mover a nadie'


def test_segundo_intercambio_solo_si_suma_escalon():
    assert len(sup(generar(hoy=HOY, **caso(c_d=0.005)))['intercambios']) == 1
    assert len(sup(generar(hoy=HOY, **caso(c_d=1.0)))['intercambios']) == 2


def test_estabilidad_mantiene_previa():
    c = caso(c_d=0.95)
    previas = {'supervisores': [{'supervisor': SUP, 'intercambios': [{'a': 'Tecnico 3', 'b': 'Tecnico 4'}]}]}
    i = sup(generar(hoy=HOY, previas=previas, **c))['intercambios'][0]
    assert {i['a'], i['b']} == {'Tecnico 3', 'Tecnico 4'}


def test_sin_historial_usa_promedio_carpeta():
    rend = pd.DataFrame(filas(1, Y, '2026-11', 11, 2.0e6) + filas(2, Y, '2026-10', 10, 1.0e6))
    asig = pd.DataFrame([T(1, Y), T(2, Y), T(7, X)])
    t = tasas(rend, asig, dt.date(2026, 11, 14))
    r = t[(t.cedula == 7) & (t.carpeta == Y)].iloc[0]
    assert r.sin_historial
    assert r.valor_dia == pytest.approx((22e6 + 10e6) / 21)


def test_pronto_en_el_mes():
    r = generar(hoy='2026-11-04', **caso())
    assert r['estado'] == 'pronto'
    assert r['mensaje'] == 'Proyección disponible desde el 5 de noviembre'


def test_fin_de_mes():
    c = caso()   # con datos hasta el último día hábil del mes
    c['rend'] = pd.concat([c['rend'], pd.DataFrame(filas(1, X, '2026-11', 23, 1.0e6)).tail(1)])
    r = generar(hoy='2026-11-30', **c)
    assert r['estado'] == 'fin_de_mes'
    assert r['mensaje'] == 'Ya no quedan días hábiles en el mes'


def test_sin_metas():
    c = caso()
    c['metas'] = [dict(m, mes='2026-10') for m in c['metas']]
    r = generar(hoy=HOY, **c)
    assert r['estado'] == 'sin_metas'
    assert r['mensaje'] == 'Faltan las metas de Noviembre'


def test_supervisor_sin_meta_tiene_su_mensaje():
    c = caso()
    c['asig'] = pd.concat([c['asig'], pd.DataFrame([T(8, X, 'Oscar Pedrozo')])])
    s = sup(generar(hoy=HOY, **c), 'Oscar Pedrozo')
    assert s['mensaje'] == 'Faltan las metas de Noviembre' and s['intercambios'] == []


def test_todos_en_una_carpeta():
    c = caso()
    c['asig'] = pd.DataFrame([T(1, X), T(2, X)])
    s = sup(generar(hoy=HOY, **c))
    assert s['intercambios'] == [] and s['mensaje'] == 'No hace falta mover a nadie'


def test_nunca_cruza_supervisores():
    r = generar(hoy=HOY, **caso(sup2=True))
    nombres = {s['supervisor']: {f'Tecnico {c}' for c in (1, 2)} if s['supervisor'] == SUP else {'Tecnico 9'}
               for s in r['supervisores']}
    for s in r['supervisores']:
        for i in s['intercambios']:
            assert {i['a'], i['b']} <= nombres[s['supervisor']]
            assert i['de_a'] != i['de_b']


def test_salida_no_lleva_cedulas():
    assert 'cedula' not in json.dumps(generar(hoy=HOY, **caso()))


def test_ignora_datos_posteriores_a_hoy():
    c = caso(a_en_y=1.0e6)
    extra = pd.DataFrame(filas(1, X, '2026-11', 20, 5.0e6))
    extra = extra[extra.dia > HOY]
    c['rend'] = pd.concat([c['rend'], extra])
    s = sup(generar(hoy=HOY, **c))['situacion']
    assert s['cumpl_proy'] == pytest.approx(0.894, abs=1e-6)


def test_dias_solo_con_actividades_no_cuentan_como_rendimiento_cero():
    # El técnico 1 tiene 10 días de actividades en Y sin facturación ahí (se facturan en otra carpeta):
    # su rendimiento en Y no puede salir $0 propio; se usa el promedio de la carpeta.
    rend = pd.DataFrame(filas(1, Y, '2026-11', 10, 0) + filas(2, Y, '2026-11', 10, 1.0e6))
    asig = pd.DataFrame([T(1, Y), T(2, Y)])
    t = tasas(rend, asig, dt.date(2026, 11, 14))
    r = t[(t.cedula == 1) & (t.carpeta == Y)].iloc[0]
    assert not r.propio
    assert r.valor_dia > 0


def test_corre_en_la_manana_usa_el_ultimo_dia_con_datos():
    # A las 7:15 a. m. aún no hay datos de hoy: la proyección debe ser la misma que con la fecha del último día con datos.
    c = caso(a_en_y=1.0e6)
    s = sup(generar(hoy='2026-11-16', **c))['situacion']   # 16 nov es festivo; 17 nov sería "hoy" sin datos
    s2 = sup(generar(hoy='2026-11-17', **c))['situacion']
    assert s2['cumpl_proy'] == pytest.approx(s['cumpl_proy'])
    assert s2['dias_trans'] == s['dias_trans'] == 11
