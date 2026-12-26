from tools.mensaje_wp import armar

def fila(sup, dia, total, ok, valor=0):
    return dict(mes=dia[:7], supervisor=sup, dia=dia, total=total, completadas=ok,
                no_completadas=total - ok, efectividad=ok / total if total else 0, valor=valor)

D = [fila('Todos', '2026-12-24', 50, 40), fila('Juan Pablo Forero', '2026-12-24', 15, 10),
     fila('Edwar Lozano', '2026-12-24', 35, 30), fila('Edwar Lozano', '2026-12-23', 20, 10, 9_000_000)]


def test_sin_datos_del_dia_no_se_envia():
    r = armar(D + [fila('Todos', '2026-12-28', 1, 1)], '2026-12-29')
    assert r['enviar'] is False and 'sin datos' in r['motivo']


def test_mensaje_del_dia_anterior():
    r = armar(D, '2026-12-25', habil=lambda d: True)
    assert r['enviar'] is True and r['dia'] == '2026-12-24'
    t = r['texto']
    assert 'Diciembre' in t and 'jueves 24/12' in t
    assert t.index('Edwar Lozano') < t.index('Juan Pablo Forero')
    assert '🟢 *Edwar Lozano* — 85,7 %' in t and '35 visitas · 30 OK · 5 razonadas' in t
    assert '🔴 *Juan Pablo Forero* — 66,7 %' in t
    assert '*Total operación: 80,0 %* · 50 visitas · 40 OK · 10 razonadas' in t
    assert 'Facturado' not in t and '$' not in t


def test_dinero_solo_si_esta():
    r = armar(D, '2026-12-24', habil=lambda d: True)
    assert r['dia'] == '2026-12-23'
    assert '💰 *Facturado el 23/12*' in r['texto'] and 'Edwar $9,0 M' in r['texto'] and '*Total: $9,0 M*' in r['texto']


def test_no_sale_dia_despues_de_domingo_o_festivo():
    assert armar(D, '2026-12-28')['enviar'] is False  # lunes
    assert armar(D, '2026-12-26')['enviar'] is False  # después del festivo 25
    assert armar(D, '2026-12-27')['enviar'] is False  # domingo
