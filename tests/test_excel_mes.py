import datetime as dt
import openpyxl
import pandas as pd
from tools.excel_mes import ENCABEZADOS, agregar_calidad, crear, leer_garantias

HTML = """<p>Detalle</p><table><tbody><tr><th>Días</th><th>Prioridad</th><th>Municipio</th><th>Cuenta</th><th>Orden hoy</th>
<th>Franja</th><th>Quién la lleva</th><th>OT inicial</th><th>Fecha evento</th><th>Origen</th><th>Técnico garantía</th></tr>
<tr><td>4</td><td><b>ALTA (4-7 d)</b></td><td>Ibagué</td><td>56817158</td><td>9410380</td><td>13-18</td><td>DANIEL FELIPE MORENO TRIVIO</td>
<td>9385345</td><td>28/11</td><td>Arreglo (reincidencia)</td><td>JUAN ANDRES SALCEDO</td></tr>
<tr><td>21</td><td>BAJA (16+ d)</td><td>Ibagué</td><td>1272133</td><td>9410948</td><td>07-13</td><td>X</td><td>9218781</td><td>11/11</td>
<td>Arreglo (reincidencia)</td><td>PEDRO NEL ANGARITA SALDA?A</td></tr></tbody></table>"""


def personal(path):
    d = pd.DataFrame([dict(CEDULA=1003313598, NOMBRE='SALCEDO JUAN ANDRES ', SUPERVISOR='JEISSON EDELBER RIVAS SEGOVIA'),
                      dict(CEDULA=1110520034, NOMBRE='ANGARITA SALDAÑA PEDRO NEL', SUPERVISOR='ALEXANDER PEDRAZA MORA')])
    with pd.ExcelWriter(path) as w:
        d.to_excel(w, sheet_name='Diciembre', index=False)


def test_crear_tiene_las_pestanas_y_encabezados(tmp_path):
    f = tmp_path / 'Seguimiento Operacion Diciembre.xlsx'
    crear(f)
    wb = openpyxl.load_workbook(f)
    assert wb.sheetnames == ['Inicio', 'Actividades', 'Calidad', 'Presupuesto', 'Supervisiones']
    for hoja, cols in ENCABEZADOS.items():
        assert [c.value for c in wb[hoja][1]] == cols
    assert 'Supervisor' in ENCABEZADOS['Actividades'] and 'Técnico garantía' in ENCABEZADOS['Calidad']


def test_leer_garantias_convierte_fechas_y_numeros():
    r = leer_garantias(HTML, dt.date(2026, 12, 2))
    assert len(r) == 2
    assert r[0]['Prioridad'] == 'ALTA (4-7 d)'
    assert r[0]['Fecha evento'] == dt.date(2026, 11, 28)
    assert r[0]['Fecha'] == dt.date(2026, 12, 2)
    assert r[0]['Cuenta'] == 56817158 and r[0]['Días'] == 4


def test_fecha_evento_del_anio_anterior():
    r = leer_garantias(HTML.replace('28/11', '30/12'), dt.date(2027, 1, 2))
    assert r[0]['Fecha evento'] == dt.date(2026, 12, 30)


def test_agregar_calidad_cruza_cedula_y_supervisor_sin_duplicar(tmp_path):
    f, p = tmp_path / 'dic.xlsx', tmp_path / 'personal.xlsx'
    crear(f); personal(p)
    assert agregar_calidad(f, HTML, dt.date(2026, 12, 2), p) == 2
    assert agregar_calidad(f, HTML, dt.date(2026, 12, 2), p) == 0
    c = pd.read_excel(f, 'Calidad')
    assert len(c) == 2
    a = c.set_index('Orden hoy')
    assert a.at[9410380, 'Supervisor'] == 'JEISSON EDELBER RIVAS SEGOVIA'
    assert a.at[9410380, 'Cedula Tecnico'] == 1003313598
    assert a.at[9410948, 'Supervisor'] == 'ALEXANDER PEDRAZA MORA'
    assert pd.Timestamp(a.at[9410948, 'Fecha']) == pd.Timestamp('2026-12-02')


def test_tecnico_que_no_esta_en_la_hoja_del_mes_se_busca_en_la_anterior(tmp_path):
    f, p = tmp_path / 'dic.xlsx', tmp_path / 'personal.xlsx'
    crear(f)
    dic = pd.DataFrame([dict(CEDULA=1003313598, NOMBRE='SALCEDO JUAN ANDRES', SUPERVISOR='JEISSON EDELBER RIVAS SEGOVIA')])
    nov = pd.DataFrame([dict(CEDULA=1110520034, NOMBRE='ANGARITA SALDAÑA PEDRO NEL', SUPERVISOR='WILLIAM ROBERTO REINA BOHORQUEZ')])
    with pd.ExcelWriter(p) as w:
        dic.to_excel(w, sheet_name='Diciembre', index=False)
        nov.to_excel(w, sheet_name='Noviembre', index=False)
    agregar_calidad(f, HTML, dt.date(2026, 12, 2), p)
    c = pd.read_excel(f, 'Calidad').set_index('Orden hoy')
    assert c.at[9410948, 'Supervisor'] == 'WILLIAM ROBERTO REINA BOHORQUEZ'


def test_nombre_incompleto_en_personal_se_cruza_si_es_unico():
    from tools.excel_mes import _buscar, _clave
    per = {_clave('MEDINA EDILFONSO'): (1, 'A'), _clave('OSORIO FRANCISCO JAVIER'): (2, 'B'), _clave('JUAN PEREZ'): (3, 'C'),
           _clave('PEREZ RUIZ'): (4, 'D')}
    assert _buscar('EDILFONSO MEDINA TORRES', per) == (1, 'A')
    assert _buscar('FRANCISCO JAVIER OSORIO ANTOLINEZ', per) == (2, 'B')
    assert _buscar('JUAN PEREZ RUIZ', per) == (None, None)    # dos candidatos: no se adivina
