from tools.demoradas import calcular, LIMITES

def fila(rec, tipo, ini, fin='', estado='Iniciado', orden='9000001'):
    return {'Recurso': rec, 'Tipo de Actividad': tipo, 'Inicio': ini, 'Fin': fin, 'Estado': estado, 'Orden de trabajo': orden}

MAPA = {'PEDRO RIOS': 'Darwin Suárez', 'ANA DIAZ': 'Edwar Lozano', 'LUIS GIL': 'William Reina'}


def test_demoradas_en_vivo_ordenadas_por_exceso():
    filas = [fila('PEDRO RIOS', 'Arreglos', '08:00 AM'),             # 70 min, límite 60 → +10
             fila('ANA DIAZ', 'INSTALACIONES FTTH', '07:30 AM'),     # 100 min, límite 120 → no
             fila('LUIS GIL', 'MANTENIMIENTO FTTH', '06:30 AM'),     # 160 min, límite 60 → +100
             fila('LUIS GIL', 'Arreglos', '07:00 AM', '08:00 AM', 'Completado'),
             fila('Ibague CONECTAR', 'Arreglos', '06:00 AM')]
    r = calcular(filas, '2026-12-26', '09:10', MAPA)
    assert r['corte'] == '09:10' and r['fecha'] == '2026-12-26' and r['iniciadas'] == 3
    d = r['demoradas']
    assert [x['tecnico'] for x in d] == ['LUIS GIL', 'PEDRO RIOS']
    assert d[0] == {'tecnico': 'LUIS GIL', 'supervisor': 'William Reina', 'tipo': 'MANTENIMIENTO FTTH', 'orden': '9000001',
                    'inicio': '06:30', 'minutos': 160, 'limite': 60, 'exceso': 100}


def test_simular_un_corte_pasado_con_inicio_y_fin():
    filas = [fila('PEDRO RIOS', 'Arreglos', '07:00 AM', '10:00 AM', 'Completado'),
             fila('ANA DIAZ', 'Arreglos', '07:00 AM', '08:00 AM', 'Completado')]
    r = calcular(filas, '2026-12-16', '09:10', MAPA, simular=True)
    assert r['iniciadas'] == 1 and [x['tecnico'] for x in r['demoradas']] == ['PEDRO RIOS']


def test_sin_supervisor_conocido():
    r = calcular([fila('NUEVO TECNICO', 'Arreglos', '06:00 AM')], '2026-12-26', '09:10', {})
    assert r['demoradas'][0]['supervisor'] == 'Sin supervisor'


def test_limites_de_yojan():
    assert all(LIMITES[t] == 120 for t in ('Instalaciones', 'INSTALACIONES FTTH', 'MIGRACION FTTH'))
    assert all(LIMITES[t] == 60 for t in ('Arreglos', 'MANTENIMIENTO FTTH', 'POSTVENTA FTTH', 'Post Venta'))
