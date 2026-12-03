import json
import subprocess
import sys
import pandas as pd
from tools.comun import canon_carpeta, sup_of


def test_canon_carpeta_equivalencias():
    assert canon_carpeta('Posventas HFC') == 'Posventas'
    assert canon_carpeta('Post Venta') == 'Posventas'
    assert canon_carpeta('MANTENIMIENTO Y POSVENTAS  FTTH') == 'Arreglos - PosVenta FTTH'
    assert canon_carpeta('Arreglos') == 'Arreglos HFC'
    assert canon_carpeta('Instalaciones') == 'Instalaciones HFC'
    assert canon_carpeta('BROWNFIELD') == 'Brownfield'
    assert canon_carpeta('INSTALACIONES FTTH') == 'Instalaciones FTTH'
    assert canon_carpeta('Arreglos - PosVenta FTTH') == 'Arreglos - PosVenta FTTH'
    assert canon_carpeta('AUXILIAR CON MOTO OPERACIÓN') is None
    assert canon_carpeta('Instalaciones PYMES') is None
    assert canon_carpeta('Brownfield Pymes') is None
    assert canon_carpeta('Instalacion FWA') is None


def test_sup_of_incluye_a_oscar_pedrozo():
    assert sup_of('PEDROZO CORDOBA OSCAR ALBERTO') == 'Oscar Pedrozo'
    assert sup_of('JEISSON EDELBER RIVAS SEGOVIA') == 'Jeisson Rivas'
    assert sup_of('DILMER') is None


def _excel(path, pres, act):
    with pd.ExcelWriter(path) as w:
        pd.DataFrame(pres).to_excel(w, sheet_name='Presupuesto', index=False)
        pd.DataFrame(act).to_excel(w, sheet_name='Actividades', index=False)


def P(fecha, ced, carpeta, orden, precio, sup='JEISSON EDELBER RIVAS SEGOVIA', cant=1, nombre='X'):
    return dict(FECHA=pd.Timestamp(fecha), NOMBRE=nombre, CEDULA=ced, IDORDEN_DE_TRABAJO=orden, CODIGO='C',
                CARPETA=carpeta, Precio=precio, CANTIDAD_ACTIVIDAD=cant, Supervisor=sup)


def A(fecha, ced, actividad, orden, estado, sup='JEISSON EDELBER RIVAS SEGOVIA'):
    return dict(Fecha=pd.Timestamp(fecha), Cedula=ced, Tecnico='X', Supervisor=sup, Actividad=actividad,
                Orden=orden, Estado=estado)


def _run(tmp_path, *excels):
    out = tmp_path / 'rend.json'
    r = subprocess.run([sys.executable, '-m', 'tools.fact_dias', str(out)] + [str(e) for e in excels],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return pd.DataFrame(json.load(open(out)))


def test_fact_dias_agrega_por_tecnico_carpeta_y_dia(tmp_path):
    e = tmp_path / 'a.xlsx'
    _excel(e,
           [P('2026-11-03', 111, 'Brownfield', 1, 300000), P('2026-11-03', 111, 'Brownfield', 2, 200000, cant=2),
            P('2026-11-04', 111, 'Arreglos HFC', 3, 60000), P('2026-11-03', 222, 'Posventas HFC', 4, 50000)],
           [A('2026-11-03', 111, 'BROWNFIELD', 1, 'Completado'), A('2026-11-03', 111, 'BROWNFIELD', 2, 'No completado'),
            A('2026-11-04', 111, 'Arreglos', 3, 'Completado')])
    d = _run(tmp_path, e).set_index(['cedula', 'carpeta', 'dia'])
    r = d.loc[(111, 'Brownfield', '2026-11-03')]
    assert (r.valor, r.actividades, r.completadas, r.supervisor, r.mes) == (700000, 2, 1, 'Jeisson Rivas', '2026-11')
    assert d.loc[(111, 'Arreglos HFC', '2026-11-04')].valor == 60000
    assert d.loc[(222, 'Posventas', '2026-11-03')].actividades == 0


def test_fact_dias_no_duplica_entre_archivos_y_quita_pymes(tmp_path):
    e1, e2 = tmp_path / 'a.xlsx', tmp_path / 'b.xlsx'
    filas_p = [P('2026-11-03', 111, 'Brownfield', 1, 300000), P('2026-11-03', 111, 'Instalaciones PYMES', 9, 999)]
    filas_a = [A('2026-11-03', 111, 'BROWNFIELD', 1, 'Completado'), A('2026-11-03', 111, 'Instalaciones Pymes', 9, 'Completado')]
    _excel(e1, filas_p, filas_a)
    _excel(e2, filas_p, filas_a)
    d = _run(tmp_path, e1, e2)
    assert len(d) == 1
    assert (d.valor.iloc[0], d.actividades.iloc[0]) == (300000, 1)


def test_fact_dias_ignora_supervisores_no_incluidos(tmp_path):
    e = tmp_path / 'a.xlsx'
    _excel(e, [P('2026-11-03', 111, 'Brownfield', 1, 300000, sup='DILMER')],
           [A('2026-11-03', 111, 'BROWNFIELD', 1, 'Completado', sup='DILMER')])
    assert len(_run(tmp_path, e)) == 0
