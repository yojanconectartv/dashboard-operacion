import subprocess
import sys
import pandas as pd
from tools.excel_mes import crear


def test_prep_acepta_un_archivo_con_pestanas_vacias(tmp_path):
    vacio = tmp_path / 'Seguimiento Operacion Diciembre.xlsx'
    crear(vacio)
    lleno = tmp_path / 'Seguimiento Operacion Octubre.xlsx'
    act = pd.DataFrame([dict(Cedula=1, Tecnico='JUAN PEREZ', Franja='07-13', Fecha=pd.Timestamp('2026-10-01'),
                             Supervisor='JEISSON EDELBER RIVAS SEGOVIA', **{'Subtipo Actividad': 'X'}, Orden=5, Actividad='Arreglos',
                             Estado='Completado')])
    cal = pd.DataFrame(columns=['Cuenta', 'Orden hoy', 'Fecha', 'Técnico garantía', 'Supervisor'])
    sup = pd.DataFrame(columns=['Orden', 'Fecha', 'Nombre', 'Inicio', 'Tipo', 'Aptitud laboral', 'Subtipo', 'Reincidencias Garantia', 'Ciudad'])
    with pd.ExcelWriter(lleno) as w:
        act.to_excel(w, sheet_name='Actividades', index=False)
        cal.to_excel(w, sheet_name='Calidad', index=False)
        sup.to_excel(w, sheet_name='Supervisiones', index=False)
    out = tmp_path / 'out'; out.mkdir()
    r = subprocess.run([sys.executable, 'tools/prep.py', str(out), str(lleno), str(vacio)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:].replace("\n", " | ")
    assert (out / 'resumen.json').exists()


def test_oscar_pedrozo_cuenta_desde_diciembre(tmp_path):
    import json
    f = tmp_path / 'Seguimiento Operacion X.xlsx'
    act = pd.DataFrame([dict(Cedula=1, Tecnico=f'TEC {m}', Franja='07-13', Fecha=pd.Timestamp(f'2026-{m}-02'),
                             Supervisor='PEDROZO CORDOBA OSCAR ALBERTO', **{'Subtipo Actividad': 'X'}, Orden=m, Actividad='Arreglos',
                             Estado='Completado') for m in (11, 12)]
                       + [dict(Cedula=2, Tecnico='OTRO', Franja='07-13', Fecha=pd.Timestamp('2026-11-02'),
                               Supervisor='JEISSON EDELBER RIVAS SEGOVIA', **{'Subtipo Actividad': 'X'}, Orden=9, Actividad='Arreglos',
                               Estado='Completado')])
    cal = pd.DataFrame([dict(Cuenta=1, **{'Orden hoy': 5, 'Técnico garantía': 'TEC 11'}, Fecha=pd.Timestamp('2026-11-03'),
                             Supervisor='PEDROZO CORDOBA OSCAR ALBERTO')])
    sup = pd.DataFrame(columns=['Orden', 'Fecha', 'Nombre', 'Inicio', 'Tipo', 'Aptitud laboral', 'Subtipo', 'Reincidencias Garantia', 'Ciudad'])
    with pd.ExcelWriter(f) as w:
        act.to_excel(w, sheet_name='Actividades', index=False)
        cal.to_excel(w, sheet_name='Calidad', index=False)
        sup.to_excel(w, sheet_name='Supervisiones', index=False)
    out = tmp_path / 'out'; out.mkdir()
    r = subprocess.run([sys.executable, 'tools/prep.py', str(out), str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    res = {(x['mes'], x['supervisor']): x for x in json.load(open(out / 'resumen.json'))}
    assert ('2026-12', 'Oscar Pedrozo') in res
    assert ('2026-11', 'Oscar Pedrozo') not in res
    assert res[('2026-11', 'Todos')]['garantias'] == 0 and res[('2026-11', 'Todos')]['actividades'] == 1


def test_diario_trae_razonadas_y_dinero_por_dia(tmp_path):
    import json
    f = tmp_path / 'Seguimiento Operacion Diciembre.xlsx'
    base = dict(Cedula=1, Franja='07-13', Supervisor='WILLIAM ROBERTO REINA BOHORQUEZ', **{'Subtipo Actividad': 'X'}, Actividad='Arreglos')
    act = pd.DataFrame([dict(base, Tecnico='TEC A', Fecha=pd.Timestamp('2026-12-02'), Orden=1, Estado='Completado'),
                        dict(base, Tecnico='TEC A', Fecha=pd.Timestamp('2026-12-02'), Orden=2, Estado='No completado'),
                        dict(base, Tecnico='TEC A', Fecha=pd.Timestamp('2026-12-02'), Orden=3, Estado='Cancelado'),
                        dict(base, Tecnico='TEC A', Fecha=pd.Timestamp('2026-12-03'), Orden=4, Estado='Completado')])
    pre = pd.DataFrame([dict(CODIGO='A', FECHA=pd.Timestamp('2026-12-02'), NOMBRE='TEC A', IDORDEN_DE_TRABAJO=1, CARPETA='Arreglos',
                             Precio=1000, CANTIDAD_ACTIVIDAD=2, Supervisor='WILLIAM ROBERTO REINA BOHORQUEZ')])
    cal = pd.DataFrame(columns=['Cuenta', 'Orden hoy', 'Fecha', 'Técnico garantía', 'Supervisor'])
    sup = pd.DataFrame(columns=['Orden', 'Fecha', 'Nombre', 'Inicio', 'Tipo', 'Aptitud laboral', 'Subtipo', 'Reincidencias Garantia', 'Ciudad'])
    with pd.ExcelWriter(f) as w:
        act.to_excel(w, sheet_name='Actividades', index=False)
        cal.to_excel(w, sheet_name='Calidad', index=False)
        sup.to_excel(w, sheet_name='Supervisiones', index=False)
        pre.to_excel(w, sheet_name='Presupuesto', index=False)
    out = tmp_path / 'out'; out.mkdir()
    r = subprocess.run([sys.executable, 'tools/prep.py', str(out), str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    d = {(x['supervisor'], x['dia']): x for x in json.load(open(out / 'diario.json'))}
    w2 = d[('William Reina', '2026-12-02')]
    assert (w2['completadas'], w2['no_completadas'], w2['total'], w2['valor']) == (1, 1, 3, 2000)
    assert d[('William Reina', '2026-12-03')]['valor'] == 0
    assert d[('Todos', '2026-12-02')]['valor'] == 2000


def test_diario_cuenta_dinero_de_dias_sin_actividades(tmp_path):
    import json
    f = tmp_path / 'Seguimiento Operacion Diciembre.xlsx'
    base = dict(Cedula=1, Franja='07-13', Supervisor='WILLIAM ROBERTO REINA BOHORQUEZ', **{'Subtipo Actividad': 'X'}, Actividad='Arreglos')
    act = pd.DataFrame([dict(base, Tecnico='TEC A', Fecha=pd.Timestamp('2026-12-02'), Orden=1, Estado='Completado')])
    pre = pd.DataFrame([dict(CODIGO='A', FECHA=pd.Timestamp(f'2026-12-0{d}'), NOMBRE='TEC A', IDORDEN_DE_TRABAJO=d, CARPETA='Arreglos',
                             Precio=1000, CANTIDAD_ACTIVIDAD=1, Supervisor='WILLIAM ROBERTO REINA BOHORQUEZ') for d in (2, 3)])
    cal = pd.DataFrame(columns=['Cuenta', 'Orden hoy', 'Fecha', 'Técnico garantía', 'Supervisor'])
    sup = pd.DataFrame(columns=['Orden', 'Fecha', 'Nombre', 'Inicio', 'Tipo', 'Aptitud laboral', 'Subtipo', 'Reincidencias Garantia', 'Ciudad'])
    with pd.ExcelWriter(f) as w:
        act.to_excel(w, sheet_name='Actividades', index=False); cal.to_excel(w, sheet_name='Calidad', index=False)
        sup.to_excel(w, sheet_name='Supervisiones', index=False); pre.to_excel(w, sheet_name='Presupuesto', index=False)
    out = tmp_path / 'out'; out.mkdir()
    r = subprocess.run([sys.executable, 'tools/prep.py', str(out), str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    d = {(x['supervisor'], x['dia']): x for x in json.load(open(out / 'diario.json'))}
    assert d[('William Reina', '2026-12-03')]['valor'] == 1000 and d[('William Reina', '2026-12-03')]['total'] == 0
    assert sum(x['valor'] for x in d.values() if x['supervisor'] == 'William Reina') == 2000
