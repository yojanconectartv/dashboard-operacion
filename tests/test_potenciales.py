import datetime as dt
import pandas as pd
from tools.potenciales import COLUMNAS, asignar_dia, organizar

SUPS = ['Darwin Suárez', 'William Reina']


def base(n=10):
    filas = []
    for i in range(n):
        filas.append(dict(CUENTA=100 + i, DIRECCION_HHPP=f'CL {i}', NOMBRE=f'Si CLIENTE {i}', TEL1=300 + i, TEL2=None, TEL3=None, Tipo='Masivo',
                          Supervisor=None, NOMBRE_EDIFICIO='UNIDADES SOLAS', NODO='N1' if i < n * 0.6 else 'N2', TRONCAL='T1' if i < n * 0.6 else 'T2',
                          NAP='X', HANDLE=1, **{'Tipo Red': 'Red OnNet'}, ALIADO_ZONIFICADO='TOLIMA DISTRITO 1'))
    for i in range(5):
        filas.append(dict(CUENTA=500 + i, DIRECCION_HHPP=f'CR {i}', NOMBRE=f'No EMPRESA {i}', TEL1=310 + i, TEL2=None, TEL3=None, Tipo='Pymes',
                          Supervisor=None, NOMBRE_EDIFICIO='UNIDADES SOLAS', NODO='N1', TRONCAL='T9', NAP='X', HANDLE=1,
                          **{'Tipo Red': None}, ALIADO_ZONIFICADO=None))
    return pd.DataFrame(filas)


def test_organizar_marca_completado_las_cuentas_ya_migradas_y_deja_columnas_utiles():
    o = organizar(base(), {101, 502})
    assert list(o.columns) == COLUMNAS
    assert o.set_index('Cuenta').at[101, 'Estado'] == 'Completado'
    assert o.set_index('Cuenta').at[502, 'Estado'] == 'Completado'
    assert pd.isna(o.set_index('Cuenta').at[100, 'Estado'])


def test_asignar_dia_da_2_pymes_y_3_masivo_por_supervisor_de_la_misma_troncal():
    o = organizar(base(), {101})
    o, asign = asignar_dia(o, SUPS, dt.date(2026, 12, 4))
    for s in SUPS:
        v = asign[s]
        assert sum(r['Tipo'] == 'Pymes' for r in v) == 2
        m = [r for r in v if r['Tipo'] == 'Masivo']
        assert len(m) == 3 and len({r['Troncal'] for r in m}) == 1
    todas = [r['Cuenta'] for s in SUPS for r in asign[s]]
    assert len(todas) == len(set(todas)) and 101 not in todas
    hoy = o[o['Fecha asignación'] == dt.date(2026, 12, 4)]
    assert len(hoy) == 10 and set(hoy.Supervisor) == set(SUPS)


def test_no_repite_lo_ya_asignado_y_se_adapta_cuando_se_acaban_pymes():
    o = organizar(base(20), set())
    o, _ = asignar_dia(o, SUPS, dt.date(2026, 12, 4))
    o, asign = asignar_dia(o, SUPS, dt.date(2026, 12, 5))
    pymes = [r for s in SUPS for r in asign[s] if r['Tipo'] == 'Pymes']
    assert len(pymes) == 1                       # quedaba 1 pyme
    previas = set(o[o['Fecha asignación'] == dt.date(2026, 12, 4)].Cuenta)
    assert not previas & {r['Cuenta'] for s in SUPS for r in asign[s]}
    assert all(len(asign[s]) == 5 for s in SUPS)  # se completa con masivo


def _archivo(tmp_path, n=40):
    from tools.potenciales import guardar
    f = tmp_path / 'Potenciales Brownfield.xlsx'
    guardar(organizar(base(n), {101}), f)
    return f


def test_asignar_archivo_conserva_observaciones_y_arma_mensajes(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo
    f = _archivo(tmp_path)
    wb = openpyxl.load_workbook(f); ws = wb.active
    cols = [c.value for c in ws[1]]
    ws.cell(2, cols.index('Observación del supervisor') + 1, 'Agendada')
    ws.cell(2, cols.index('Teléfono 2') + 1, 0); ws.cell(2, cols.index('Teléfono 3') + 1, 3001234567.0); wb.save(f)
    msgs = asignar_archivo(f, dt.date(2026, 12, 4), SUPS, migradas={102}, enlace='https://x/y')
    d = pd.read_excel(f)
    assert d.iloc[0]['Observación del supervisor'] == 'Agendada'
    ws2 = openpyxl.load_workbook(f).active
    assert ws2.cell(2, cols.index('Teléfono 2') + 1).value is None
    assert ws2.cell(2, cols.index('Teléfono 3') + 1).value == '3001234567'
    assert d.set_index('Cuenta').at[102, 'Estado'] == 'Completado'
    assert (pd.to_datetime(d['Fecha asignación']).dt.date == dt.date(2026, 12, 4)).sum() == 10
    m = msgs['Darwin Suárez']
    assert m.startswith('Buenos días, Darwin.') and 'viernes 4 de diciembre' in m and 'https://x/y' in m
    assert m.count('\n1. ') == 1 and '5. ' in m and 'Observación del supervisor' in m


def test_asignar_archivo_el_mismo_dia_no_reasigna(tmp_path):
    from tools.potenciales import asignar_archivo
    f = _archivo(tmp_path)
    m1 = asignar_archivo(f, dt.date(2026, 12, 4), SUPS, migradas=set(), enlace='e')
    m2 = asignar_archivo(f, dt.date(2026, 12, 4), SUPS, migradas=set(), enlace='e')
    assert m1 == m2
    d = pd.read_excel(f)
    assert d.Supervisor.notna().sum() == 10


def test_pymes_sin_nodo_tambien_se_asignan():
    b = base(20)
    b.loc[b.Tipo == 'Pymes', ['NODO', 'TRONCAL']] = None
    o, asign = asignar_dia(organizar(b, set()), SUPS, dt.date(2026, 12, 4))
    assert sum(r['Tipo'] == 'Pymes' for r in asign[SUPS[0]]) == 2


def test_mensaje_limpio_telefonos_y_troncal():
    from tools.potenciales import _mensaje
    v = [dict(Cuenta=1, Nombre='DUQUE     SUMINISTROS', Dirección='CR 8   51-12', **{'Teléfono 1': 3150635354.0, 'Teléfono 2': 0.0,
              'Teléfono 3': float('nan')}, Tipo='Pymes', Troncal=float('nan'))]
    m = _mensaje('Darwin Suárez', v, dt.date(2026, 12, 4), 'e')
    assert '1. Cuenta 1 · DUQUE SUMINISTROS · CR 8 51-12 · Tel. 3150635354 · Pymes\n' in m


def _obs(f, dia, n_por_sup):
    """Escribe una observación en las primeras n visitas de cada supervisor asignadas en `dia`."""
    import openpyxl
    wb = openpyxl.load_workbook(f); ws = wb.active
    cols = [c.value for c in ws[1]]
    iS, iF, iO = (cols.index(c) + 1 for c in ('Supervisor', 'Fecha asignación', 'Observación del supervisor'))
    hechas = {}
    for r in range(2, ws.max_row + 1):
        s, fe = ws.cell(r, iS).value, ws.cell(r, iF).value
        if s and fe and fe.date() == dia and hechas.get(s, 0) < n_por_sup.get(s, 0):
            ws.cell(r, iO, 'No contesta'); hechas[s] = hechas.get(s, 0) + 1
    wb.save(f)


def _visitas(f, sup):
    d = pd.read_excel(f)
    return d[d.Supervisor == sup]


def test_reemplaza_solo_las_gestionadas_y_conserva_las_gestionadas_en_el_archivo(tmp_path):
    from tools.potenciales import asignar_archivo
    f = _archivo(tmp_path)
    d1, d2 = dt.date(2026, 12, 4), dt.date(2026, 12, 5)
    asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    _obs(f, d1, {'Darwin Suárez': 3, 'William Reina': 5})
    msgs = asignar_archivo(f, d2, SUPS, migradas=set(), enlace='e')
    v = _visitas(f, 'Darwin Suárez')
    assert len(v) == 8                                            # 5 del día 1 (3 gestionadas) + 3 nuevas
    assert v['Observación del supervisor'].notna().sum() == 3     # las gestionadas siguen en el archivo
    nuevas = v[pd.to_datetime(v['Fecha asignación']).dt.date == d2]
    assert len(nuevas) == 3
    m = msgs['Darwin Suárez']
    pend = v[v['Observación del supervisor'].isna()]
    assert all(f'Cuenta {c} ' in m for c in pend.Cuenta) and m.count('Cuenta ') == 5
    assert 'pendiente' in m                                       # las que vienen de ayer se marcan
    assert len(_visitas(f, 'William Reina')) == 10                # gestionó todas: 5 nuevas
    assert 'Aún no veo' not in msgs['William Reina']


def test_sin_gestion_reenvia_las_mismas_con_recordatorio(tmp_path):
    from tools.potenciales import asignar_archivo
    f = _archivo(tmp_path)
    d1, d2 = dt.date(2026, 12, 4), dt.date(2026, 12, 5)
    m1 = asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    msgs = asignar_archivo(f, d2, SUPS, migradas=set(), enlace='e')
    assert len(_visitas(f, 'Darwin Suárez')) == 5                 # no se le asignan nuevas
    m = msgs['Darwin Suárez']
    cuentas = lambda t: sorted(l.split(' · ')[0].split()[-1] for l in t.splitlines() if ' · ' in l)
    assert cuentas(m) == cuentas(m1['Darwin Suárez'])
    assert 'Aún no veo' in m
    assert asignar_archivo(f, d2, SUPS, migradas=set(), enlace='e') == msgs   # repetir el día no cambia nada


def test_cuenta_migrada_sale_de_pendientes_y_se_reemplaza(tmp_path):
    from tools.potenciales import asignar_archivo
    f = _archivo(tmp_path)
    d1, d2 = dt.date(2026, 12, 4), dt.date(2026, 12, 5)
    asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    c = int(_visitas(f, 'Darwin Suárez').Cuenta.iloc[0])
    msgs = asignar_archivo(f, d2, SUPS, migradas={c}, enlace='e')
    assert f'Cuenta {c} ' not in msgs['Darwin Suárez'] and msgs['Darwin Suárez'].count('Cuenta ') == 5


def test_archivo_queda_filtrado_por_supervisor(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo
    f = _archivo(tmp_path)
    asignar_archivo(f, dt.date(2026, 12, 4), SUPS, migradas=set(), enlace='e')
    ws = openpyxl.load_workbook(f).active
    cols = [c.value for c in ws[1]]
    iS = cols.index('Supervisor') + 1
    ultima = max(r for r in range(2, ws.max_row + 1) if ws.cell(r, 1).value is not None)
    for r in range(2, ultima + 1):
        assert ws.row_dimensions[r].hidden == (ws.cell(r, iS).value is None)
    assert not any(ws.row_dimensions[r].hidden for r in range(ultima + 1, ultima + 20))   # filas libres a la vista
    t = list(ws.tables.values())[0]
    fc = t.autoFilter.filterColumn
    assert len(fc) == 1 and fc[0].colId == iS - 1 and set(fc[0].filters.filter) == set(SUPS)


def test_resumen_cuenta_lo_gestionado_desde_el_envio_anterior_y_lo_guarda_en_hoja_gestion(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo, resumen_gestion, correo_resumen
    f = _archivo(tmp_path)
    d1, d2, d3 = dt.date(2026, 12, 4), dt.date(2026, 12, 5), dt.date(2026, 12, 7)
    asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    _obs(f, d1, {'Darwin Suárez': 3})
    asignar_archivo(f, d2, SUPS, migradas=set(), enlace='e')
    r = resumen_gestion(f, d2, SUPS)
    assert r['desde'] == d1
    assert r['sup']['Darwin Suárez']['gestionadas'] == 3 and r['sup']['Darwin Suárez']['detalle'] == {'No contesta': 3}
    assert r['sup']['William Reina']['gestionadas'] == 0 and r['sup']['William Reina']['recordatorio']
    assert r['sup']['Darwin Suárez']['pendientes'] == 5
    ws = openpyxl.load_workbook(f)['Gestión']
    assert ws.max_row == 4                                  # encabezado + 3
    # al día siguiente solo cuenta lo nuevo
    _obs(f, d1, {'William Reina': 2})
    asignar_archivo(f, d3, SUPS, migradas=set(), enlace='e')
    r = resumen_gestion(f, d3, SUPS)
    assert r['desde'] == d2 and r['sup']['Darwin Suárez']['gestionadas'] == 0 and r['sup']['William Reina']['gestionadas'] == 2
    asunto, html = correo_resumen(r)
    assert asunto.startswith('Avance Brownfield asignadas') and 'William' in html and '<table' in html


def test_lista_de_observacion_incluye_ok_y_razonada_tambien_en_archivo_existente(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo, guardar
    f = _archivo(tmp_path)
    ws = openpyxl.load_workbook(f).active
    assert any('OK' in dv.formula1 and 'Razonada' in dv.formula1 for dv in ws.data_validations.dataValidation)
    # archivo hecho antes del cambio: lista vieja -> se actualiza al asignar
    wb = openpyxl.load_workbook(f); ws = wb.active
    for dv in ws.data_validations.dataValidation: dv.formula1 = '"Agendada,No contesta"'
    wb.save(f)
    asignar_archivo(f, dt.date(2026, 12, 4), SUPS, migradas=set(), enlace='e')
    dvs = openpyxl.load_workbook(f).active.data_validations.dataValidation
    assert len(dvs) == 1 and 'OK' in dvs[0].formula1 and 'Razonada' in dvs[0].formula1 and 'Agendada' in dvs[0].formula1


def test_tolera_columnas_extra_agregadas_a_mano(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo, resumen_gestion
    f = _archivo(tmp_path)
    d1, d2 = dt.date(2026, 12, 4), dt.date(2026, 12, 5)
    asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    _obs(f, d1, {'Darwin Suárez': 2})
    wb = openpyxl.load_workbook(f); ws = wb.active
    c = ws.max_column + 1
    ws.cell(1, c, 'Columna1'); ws.cell(2, c, 'razonada'); wb.save(f)
    msgs = asignar_archivo(f, d2, SUPS, migradas=set(), enlace='e')
    r = resumen_gestion(f, d2, SUPS)
    assert r['sup']['Darwin Suárez']['gestionadas'] == 2 and msgs['Darwin Suárez'].count('Cuenta ') == 5
    assert openpyxl.load_workbook(f).active.cell(2, c).value == 'razonada'


def test_supervisor_escrito_sin_tilde_se_reconoce(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo, resumen_gestion
    f = _archivo(tmp_path)
    d1, d2 = dt.date(2026, 12, 4), dt.date(2026, 12, 5)
    asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    _obs(f, d1, {'Darwin Suárez': 2})
    wb = openpyxl.load_workbook(f); ws = wb.active
    iS = [c.value for c in ws[1]].index('Supervisor') + 1
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, iS).value == 'Darwin Suárez': ws.cell(r, iS, 'Darwin Suarez')
    wb.save(f)
    msgs = asignar_archivo(f, d2, SUPS, migradas=set(), enlace='e')
    assert resumen_gestion(f, d2, SUPS)['sup']['Darwin Suárez']['gestionadas'] == 2
    d = _visitas(f, 'Darwin Suárez')
    assert len(d) == 7 and msgs['Darwin Suárez'].count('Cuenta ') == 5 and len(_visitas(f, 'Darwin Suarez')) == 0


def test_estado_con_las_bases_y_hoja_protegida(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo, CLAVE_HOJA
    f = _archivo(tmp_path)
    d1, d2 = dt.date(2026, 12, 4), dt.date(2026, 12, 5)
    asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    v = _visitas(f, 'Darwin Suárez').Cuenta.tolist()
    act = {v[0]: [(dt.date(2026, 12, 4), 'No completado')], v[1]: [(dt.date(2026, 11, 2), 'No completado')]}  # v[1]: antes de asignar
    msgs = asignar_archivo(f, d2, SUPS, migradas={v[2]}, enlace='e', actividades=act)
    d = pd.read_excel(f).set_index('Cuenta')
    assert d.at[v[0], 'Estado'] == 'No completado'
    assert pd.isna(d.at[v[1], 'Estado'])
    assert d.at[v[2], 'Estado'] == 'Completado'
    m = msgs['Darwin Suárez']
    assert f'Cuenta {v[2]} ' not in m and f'Cuenta {v[0]} ' in m       # No completado sin observación sigue pendiente
    assert 'solo puedes escribir en la columna "Observación del supervisor"' in m and m.endswith('Gracias.')
    wb = openpyxl.load_workbook(f); ws = wb['Potenciales']
    cols = [c.value for c in ws[1]]
    iO, iE = cols.index('Observación del supervisor') + 1, cols.index('Estado') + 1
    assert ws.protection.sheet and ws.protection.password
    assert ws.protection.autoFilter is False and ws.protection.insertRows is False
    assert ws.cell(2, iO).protection.locked is False
    assert ws.cell(2, 1).protection.locked and ws.cell(2, iE).protection.locked
    ultima = max(r for r in range(2, ws.max_row + 1) if ws.cell(r, 1).value is not None)
    assert ws.cell(ultima + 1, 1).protection.locked is False and ws.cell(ultima + 1, iE).protection.locked


def test_fila_agregada_por_supervisor_entra_a_la_tabla_y_sigue_editable(tmp_path):
    import openpyxl
    from tools.potenciales import asignar_archivo
    f = _archivo(tmp_path)
    d1, d2 = dt.date(2026, 12, 4), dt.date(2026, 12, 5)
    asignar_archivo(f, d1, SUPS, migradas=set(), enlace='e')
    wb = openpyxl.load_workbook(f); ws = wb['Potenciales']
    cols = [c.value for c in ws[1]]
    ultima = max(r for r in range(2, ws.max_row + 1) if ws.cell(r, 1).value is not None)
    n = ultima + 1
    ws.cell(n, 1, '9999'); ws.cell(n, cols.index('Nombre') + 1, 'NUEVO'); ws.cell(n, cols.index('Tipo') + 1, 'Masivo')
    ws.cell(n, cols.index('Supervisor') + 1, 'darwin suarez'); ws.cell(n, cols.index('Observación del supervisor') + 1, 'Agendada')
    ws.cell(1, cols.index('Estado') + 1).value = 'estado'      # encabezado en minúscula, como en el archivo real
    wb.save(f)
    asignar_archivo(f, d2, SUPS, migradas=set(), enlace='e')
    wb = openpyxl.load_workbook(f); ws = wb['Potenciales']
    assert ws.cell(n, 1).value == 9999 and ws.cell(n, cols.index('Supervisor') + 1).value == 'Darwin Suárez'
    assert ws.cell(n, cols.index('Fecha asignación') + 1).value.date() == d2
    assert list(ws.tables.values())[0].ref.endswith(str(n))
    assert ws.cell(n, 2).protection.locked is False and ws.cell(2, 2).protection.locked
