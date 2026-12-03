import json
import subprocess
import sys
import pandas as pd


def _control(path):
    cupos = pd.DataFrame([
        ['Carpeta', 'Oscar', 'REINA', 'RIVAS', 'Total'],
        ['Brownfield', 3, 3, 3, 9],
        ['Arreglos HFC', 2, 2, 2, 6],
        ['Total', 5, 5, 5, 15],
    ])
    dic = pd.DataFrame([
        dict(CEDULA=111, NOMBRE='ANGARITA SALDAÑA PEDRO NEL', CARPETA='Brownfield', TELEFONO='300', PLACA='ABC 12D',
             SUPERVISOR='WILLIAM ROBERTO REINA BOHORQUEZ', ESTADO='Activo'),
        dict(CEDULA=222, NOMBRE='JUAN PEREZ', CARPETA='Arreglos HFC', TELEFONO='301', PLACA='XYZ',
             SUPERVISOR='PEDROZO CORDOBA OSCAR ALBERTO', ESTADO=None),
        dict(CEDULA=333, NOMBRE='AUX MOTO', CARPETA='AUXILIAR CON MOTO OPERACIÓN', TELEFONO='302', PLACA='Q',
             SUPERVISOR='WILLIAM ROBERTO REINA BOHORQUEZ', ESTADO='Activo'),
        dict(CEDULA=444, NOMBRE='DE DILMER', CARPETA='Brownfield', TELEFONO='303', PLACA='R',
             SUPERVISOR='DILMER', ESTADO='Activo'),
        dict(CEDULA=555, NOMBRE='RETIRADO', CARPETA='Brownfield', TELEFONO='304', PLACA='S',
             SUPERVISOR='WILLIAM ROBERTO REINA BOHORQUEZ', ESTADO='Disan'),
    ])
    with pd.ExcelWriter(path) as w:
        cupos.to_excel(w, sheet_name='Hoja1', index=False, header=False)
        dic.to_excel(w, sheet_name='Diciembre', index=False)


def _run(tmp_path):
    x, out = tmp_path / 'c.xlsx', tmp_path / 'asig.json'
    _control(x)
    r = subprocess.run([sys.executable, '-m', 'tools.asignacion', str(out), str(x), '2026-12'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.load(open(out))


def test_asignacion_sin_telefono_ni_placa(tmp_path):
    a = _run(tmp_path)['asignacion']
    assert all(set(r) == {'cedula', 'tecnico', 'supervisor', 'carpeta'} for r in a)


def test_asignacion_filtra_carpetas_estado_y_supervisores(tmp_path):
    a = {r['cedula']: r for r in _run(tmp_path)['asignacion']}
    assert set(a) == {111, 222}
    assert a[111] == {'cedula': 111, 'tecnico': 'Angarita Saldaña Pedro Nel', 'supervisor': 'William Reina', 'carpeta': 'Brownfield'}
    assert a[222]['supervisor'] == 'Oscar Pedrozo'


def test_asignacion_cupos(tmp_path):
    c = {(r['supervisor'], r['carpeta']): r['cupo'] for r in _run(tmp_path)['cupos']}
    assert c[('Jeisson Rivas', 'Brownfield')] == 3
    assert c[('Oscar Pedrozo', 'Arreglos HFC')] == 2
    assert ('Jeisson Rivas', 'Total') not in c


def test_supervisor_desconocido_va_a_avisos(tmp_path):
    av = _run(tmp_path)['avisos']
    assert any('DILMER' in x for x in av)
