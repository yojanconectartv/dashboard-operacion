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


TSV = ('Actividad\tRecurso\tIntervalos de tiempo\tFecha\tDirección campo 1\tTipo de Actividad\tSubtipo de la Orden de Trabajo\t'
       'Orden de trabajo\tZonas de trabajo\tInicio\tFin\tParametrizaciones\tEstado\tNodo\tNúmero de cuenta\t'
       'Numero de Reprogramaciones\tCódigo de causa 3 del IIMS\n'
       'x\tJUAN ANDRES SALCEDO\t07-13\t02/12/26\t\tMANTENIMIENTO FTTH\tMantenimiento FTTH\t9403135_L_CO_781\tZ\t07:10\t09:40\t\tCompletado\tKI3\t579\t1\t\n'
       'x\tJUAN ANDRES SALCEDO\t13-18\t02/12/26\t\tMANTENIMIENTO FTTH\tMantenimiento FTTH\t9403136_L_CO_781\tZ\t\t\t\tNo completado\tKI3\t580\t0\tCLIENTE AUSENTE\n'
       'x\tJUAN ANDRES SALCEDO\t13-18\t02/12/26\t\tMANTENIMIENTO FTTH\tMantenimiento FTTH\t9403137_L_CO_781\tZ\t\t\t\tCancelado\tKI3\t581\t0\t\n'
       'x\tPEDRO NEL ANGARITA SALDA?A\tAlmuerzo 7\t02/12/26\t\tAlmuerzo\t\t\t\t12:00\t13:00\t\tCompletado\t\t\t\t\n')


def test_agregar_actividades_filtra_convierte_y_reemplaza_el_dia(tmp_path):
    from tools.excel_mes import agregar_actividades
    f, p, tsv = tmp_path / 'dic.xlsx', tmp_path / 'personal.xlsx', tmp_path / 'ofs.tsv'
    crear(f); personal(p); tsv.write_text(TSV, encoding='utf-8')
    mapa = {'Mantenimiento FTTH': 'MANTENIMIENTO Y POSVENTAS  FTTH'}
    assert agregar_actividades(f, tsv, p, mapa) == 2
    assert agregar_actividades(f, tsv, p, mapa) == 2          # se reemplaza el día, no se duplica
    a = pd.read_excel(f, 'Actividades')
    assert len(a) == 2
    r = a.set_index('Orden').loc[9403135]
    assert (r.Tecnico, r.Franja, r.Estado, r.Actividad) == ('JUAN ANDRES SALCEDO', '07-13', 'Completado', 'MANTENIMIENTO Y POSVENTAS  FTTH')
    assert (r.Cedula, r.Supervisor, r.Cuenta, r.Reprogramacion) == (1003313598, 'JEISSON EDELBER RIVAS SEGOVIA', 579, 1)
    assert pd.Timestamp(r.Fecha) == pd.Timestamp('2026-12-02')
    assert str(r.Total) == '02:30:00'
    assert a.set_index('Orden').loc[9403136].Causa == 'CLIENTE AUSENTE'


def test_mapa_actividad_sale_de_los_meses_anteriores(tmp_path):
    from tools.excel_mes import mapa_actividad
    x = tmp_path / 'oct.xlsx'
    pd.DataFrame([{'Subtipo Actividad': 'BROWNFIELD', 'Actividad': 'BROWNFIELD'}, {'Subtipo Actividad': 'Arreglo Bidireccional', 'Actividad': 'Arreglos'},
                  {'Subtipo Actividad': 'Arreglo Bidireccional', 'Actividad': None}]).to_excel(x, sheet_name='Actividades', index=False)
    assert mapa_actividad([x]) == {'BROWNFIELD': 'BROWNFIELD', 'Arreglo Bidireccional': 'Arreglos'}


def test_horas_en_formato_am_pm():
    from tools.excel_mes import _hora
    assert _hora('6:56 AM') == dt.time(6, 56)
    assert _hora('1:05 PM') == dt.time(13, 5)
    assert _hora('12:10 PM') == dt.time(12, 10)
    assert _hora('12:10 AM') == dt.time(0, 10)
    assert _hora('07:10') == dt.time(7, 10)
    assert _hora('') is None


def test_nombre_con_letras_perdidas_o_errores_de_digitacion():
    from tools.excel_mes import _buscar, _clave
    per = {_clave('MARTINEZ JOSE REINERIO'): (1, 'A'), _clave('DIAZ FABIAN ANDRES'): (2, 'B'), _clave('JOSE MARTINEZ RUIZ'): (3, 'C')}
    assert _buscar('JOSE REINERO MARTINEZ BAUTISTA', per) == (1, 'A')
    assert _buscar('DAZ HORTUA FABIN ANDRS', per) == (2, 'B')


def test_agregar_inicio_copia_la_lista_de_la_manana_y_reemplaza_el_dia(tmp_path):
    from tools.excel_mes import agregar_inicio
    f, tsv = tmp_path / 'dic.xlsx', tmp_path / 'ofs.tsv'
    crear(f)
    tsv.write_text(TSV.replace('Cancelado', 'Pendiente'), encoding='utf-8')
    mapa = {'Mantenimiento FTTH': 'MANTENIMIENTO Y POSVENTAS  FTTH'}
    assert agregar_inicio(f, tsv, mapa) == 3            # las 3 órdenes, con cualquier estado; sin el almuerzo
    assert agregar_inicio(f, tsv, mapa) == 3
    i = pd.read_excel(f, 'Inicio')
    assert len(i) == 3
    r = i.set_index('Orden').loc['9403137_L_CO_781']
    assert (r.Nombre, r.Franja, r.Estado, r.Tipo, r['Tipo Actividad']) == ('JUAN ANDRES SALCEDO', '13-18', 'Pendiente',
                                                                           'MANTENIMIENTO Y POSVENTAS  FTTH', 'MANTENIMIENTO FTTH')
    assert pd.Timestamp(r.Fecha) == pd.Timestamp('2026-12-02')


TSV_SUP = ('Actividad\tRecurso\tIntervalos de tiempo\tFecha\tDirección campo 1\tTipo de Actividad\tSubtipo de la Orden de Trabajo\t'
           'Orden Original\tZonas de trabajo\tAptitud laboral\tInicio\tFin\tCiudad\tNodo\tNúmero de cuenta\t'
           'Numero de Reincidencias Serivicios\tNumero de Reincidencias Calidad\tTipo de Red\tCódigo de causa 3 del IIMS\n'
           'Supervision\tJUAN ANDRES SALCEDO\tall-day\t02/12/26\tCalle X\tSupervision\tINSTALACIONES FTTH\t483225787_O_CO_1381\tIbague_B_Sur\t'
           'SUP - Instalaciones(1/100)\t9:23 AM\t10:17 AM\tIBAGUÉ\tNGL1\t60819389\t0\t1\tFTTH\t\n'
           'Supervision\tADRIAN VERGARA CAAS\tall-day\t02/12/26\t\tSupervision\tINSTALACIONES FTTH\t483225788_O_CO_1381\tFlorencia_B\t\t\t\tFLORENCIA\tFIC\t1\t0\t0\tFTTH\t\n'
           'Supervisión_\tJUAN ANDRES SALCEDO\tall-day\t02/12/26\t\tSupervisión_\tMANTENIMIENTO FTTH\t8859308_L_CO_1\tIbague_FTTH_2\t\t\t\tIbague\tKI3\t2\t0\t0\tFTTX\tLIMPIEZA\n'
           'Almuerzo\tJUAN ANDRES SALCEDO\tAlmuerzo 7\t02/12/26\t\tAlmuerzo\t\t\t\t\t\t\t\t\t\t\t\t\t\n')


def test_agregar_supervisiones_solo_ibague_y_reemplaza_el_dia(tmp_path):
    from tools.excel_mes import agregar_supervisiones
    f, p, tsv = tmp_path / 'dic.xlsx', tmp_path / 'personal.xlsx', tmp_path / 'sup.tsv'
    crear(f); personal(p); tsv.write_text(TSV_SUP, encoding='utf-8')
    assert agregar_supervisiones(f, tsv, p) == 2
    assert agregar_supervisiones(f, tsv, p) == 2
    s = pd.read_excel(f, 'Supervisiones')
    assert len(s) == 2
    r = s.set_index('Orden').loc[483225787]
    assert (r.Nombre, r.Ciudad, r['Aptitud laboral'], r.Tipo, r['Reincidencias Garantia'], r.Zona) == (
        'JUAN ANDRES SALCEDO', 'Ibague', 'SUP - Instalaciones(1/100)', 'FTTH', 1, 'Ibague_B_Sur')
    assert str(r.Tiempo) == '00:54:00' and str(r.Inicio) == '09:23:00'
    assert s.set_index('Orden').loc[8859308].Causa == 'LIMPIEZA'


def test_agregar_presupuesto_ibague_con_precio_y_supervisor(tmp_path):
    from tools.excel_mes import agregar_presupuesto, mapa_precios
    f, p, base, ant = tmp_path / 'dic.xlsx', tmp_path / 'personal.xlsx', tmp_path / 'base.xlsx', tmp_path / 'oct.xlsx'
    crear(f); personal(p)
    fila = lambda cod, fecha, ciudad, ced, orden: dict(CODIGO=cod, FECHA=pd.Timestamp(fecha), ALIADO='CONECTAR TV SAS', MOVIL='M', NOMBRE='X',
                                                      CEDULA=ced, ELITE=None, CUENTA=1, T_USER='U', IDORDEN_DE_TRABAJO=orden, CODCIUDAD=ciudad,
                                                      CODNODO='N', AREA='A', CECO='C', CLASE='K', FACTURADO=1, CANTIDAD_ACTIVIDAD=1,
                                                      COMUNIDAD='C', MODULO='M', CARPETA='Brownfield', TIPO_TRABAJO='T', SUBTIPO_TRABAJO='S',
                                                      FECHA_CIERRE=pd.Timestamp(fecha))
    pd.DataFrame([fila('BRW1', '2026-12-01', 'IBA', 1003313598, 1), fila('BRW1', '2026-12-02', 'IBA', 1110520034, 2),
                  fila('NUEVO', '2026-12-02', 'IBA', 1003313598, 3), fila('BRW1', '2026-12-02', 'CAL', 999, 4)]).to_excel(base, index=False)
    pd.DataFrame([dict(CODIGO='BRW1', Precio=300000), dict(CODIGO='BRW1', Precio=300000)]).to_excel(ant, sheet_name='Presupuesto', index=False)
    precios = mapa_precios([ant])
    assert precios['BRW1'] == 300000
    n, sin_precio = agregar_presupuesto(f, base, p, precios)
    assert (n, sin_precio) == (3, ['NUEVO'])
    assert agregar_presupuesto(f, base, p, precios)[0] == 3          # reemplaza los días del archivo, no duplica
    d = pd.read_excel(f, 'Presupuesto').set_index('IDORDEN_DE_TRABAJO')
    assert len(d) == 3
    assert (d.at[1, 'Precio'], d.at[1, 'Supervisor']) == (300000, 'JEISSON EDELBER RIVAS SEGOVIA')
    assert d.at[2, 'Supervisor'] == 'ALEXANDER PEDRAZA MORA'
    assert pd.isna(d.at[3, 'Precio'])


def test_presupuesto_toma_la_carpeta_del_tecnico_en_personal(tmp_path):
    from tools.excel_mes import agregar_presupuesto
    f, p, base = tmp_path / 'dic.xlsx', tmp_path / 'personal.xlsx', tmp_path / 'base.xlsx'
    crear(f)
    pd.DataFrame([dict(CEDULA=1003313598, NOMBRE='SALCEDO JUAN ANDRES', CARPETA='Brownfield', SUPERVISOR='JEISSON EDELBER RIVAS SEGOVIA')]
                 ).to_excel(p, sheet_name='Diciembre', index=False)
    pd.DataFrame([dict(CODIGO='X', FECHA=pd.Timestamp('2026-12-01'), CEDULA=1003313598, IDORDEN_DE_TRABAJO=1, CODCIUDAD='IBA', CARPETA='--',
                       CANTIDAD_ACTIVIDAD=1),
                  dict(CODIGO='X', FECHA=pd.Timestamp('2026-12-01'), CEDULA=5, IDORDEN_DE_TRABAJO=2, CODCIUDAD='IBA', CARPETA='--',
                       CANTIDAD_ACTIVIDAD=1)]).to_excel(base, index=False)
    agregar_presupuesto(f, base, p, {'X': 1})
    d = pd.read_excel(f, 'Presupuesto').set_index('IDORDEN_DE_TRABAJO')
    assert d.at[1, 'CARPETA'] == 'Brownfield'
    assert d.at[2, 'CARPETA'] == '--'        # técnico que no está en personal: se deja como vino


def test_codigos_sin_precio_conocidos_valen_cero(tmp_path):
    from tools.excel_mes import mapa_precios
    ant = tmp_path / 'oct.xlsx'
    pd.DataFrame([dict(CODIGO='BRW1', Precio=300000)]).to_excel(ant, sheet_name='Presupuesto', index=False)
    p = mapa_precios([ant])
    assert p['NFXTOTEP'] == 0 and p['BRW1'] == 300000


def test_nodone_agrega_la_razon_a_las_actividades_no_completadas(tmp_path):
    import json, datetime as dt, openpyxl
    from tools.excel_mes import crear, agregar_nodone
    f = tmp_path / 'Seguimiento Operacion Diciembre.xlsx'
    crear(str(f))
    wb = openpyxl.load_workbook(f); ws = wb['Actividades']
    base = [1, 'TEC', '07-13', dt.datetime(2026, 12, 14), 'SUP', 'MANT', 'Mant', None, 'Arreglos', None, None, None, None, 'N', 1, 0, None]
    for orden, estado in [(9468065, 'No completado'), (9509421, 'No completado'), (9400000, 'Completado')]:
        r = list(base); r[7] = orden; r[12] = estado; ws.append(r)
    wb.save(f)
    j = tmp_path / 'nd.json'
    json.dump([{'ot': '9468065_L_CO_781', 'razon': 'CLIENTE RECIBE PERO NO PUEDE ATENDER', 'ok': True},
               {'ot': '9509421_L_CO_781', 'razon': 'PROBLEMAS RED EXTERNA / ODN / HFC', 'ok': True},
               {'ot': '9999999_L_CO_781', 'razon': 'X', 'ok': True}], open(j, 'w'))
    assert agregar_nodone(str(f), str(j), dt.date(2026, 12, 14)) == 2
    ws = openpyxl.load_workbook(f)['Actividades']
    enc = [c.value for c in ws[1]]
    assert enc[-1] == 'No Done Razones'
    vals = {r[7]: r[-1] for r in ws.iter_rows(min_row=2, values_only=True)}
    assert vals == {9468065: 'CLIENTE RECIBE PERO NO PUEDE ATENDER', 9509421: 'PROBLEMAS RED EXTERNA / ODN / HFC', 9400000: None}
    assert agregar_nodone(str(f), str(j), dt.date(2026, 12, 14)) == 2      # repetir no duplica la columna
    assert [c.value for c in openpyxl.load_workbook(f)['Actividades'][1]].count('No Done Razones') == 1
