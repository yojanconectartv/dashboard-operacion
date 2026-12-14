"""Archivo mensual "Seguimiento Operacion <Mes>.xlsx": mismas pestañas y columnas que el de octubre, solo con valores.

Uso:
  python3 -m tools.excel_mes crear "<archivo.xlsx>"
  python3 -m tools.excel_mes actividades "<archivo.xlsx>" "<ofs.tsv>" "<Control_Personal.xlsx>" "<Seguimiento de meses anteriores.xlsx>" ...
  python3 -m tools.excel_mes inicio "<archivo.xlsx>" "<ofs.tsv>" "<Seguimiento de meses anteriores.xlsx>" ...
  python3 -m tools.excel_mes supervisiones "<archivo.xlsx>" "<ofs_supervisiones.tsv>" "<Control_Personal.xlsx>"
  python3 -m tools.excel_mes presupuesto "<archivo.xlsx>" "<Base_INFORME_CUENTA_*.xlsx>" "<Control_Personal.xlsx>" "<Seguimiento de meses anteriores.xlsx>" ...
  python3 -m tools.excel_mes calidad "<archivo.xlsx>" "<correo.html>" <AAAA-MM-DD del correo> "<Control_Personal_y_Actividades reporte.xlsx>"
El correo es "Garantías agenda del día — Ibagué" de Nicolás Pulgarín; se toma su tabla "Detalle".
"""
import datetime as dt
import difflib
import html.parser
import sys
import openpyxl
import pandas as pd
from tools.comun import MESES, ascii_up, toks

ENCABEZADOS = {
    'Inicio': ['Cedula', 'Nombre', 'Franja', 'Fecha', 'Direccion', 'Tipo Actividad', 'Subtipo de la orden', 'Orden', 'Tipo', 'Inicio',
               'Fin', 'Horas', 'Estado', 'Nodo', 'Cuenta', 'Numero Reprogramacion', 'Causa 3'],
    'Actividades': ['Cedula', 'Tecnico', 'Franja', 'Fecha', 'Supervisor', 'Tipo Actividad', 'Subtipo Actividad', 'Orden', 'Actividad',
                    'Inicio', 'Fin', 'Total', 'Estado', 'Nodo', 'Cuenta', 'Reprogramacion', 'Causa'],
    'Calidad': ['Días', 'Prioridad', 'Municipio', 'Cuenta', 'Orden hoy', 'Fecha', 'Cedula Tecnico', 'OT inicial', 'Fecha evento', 'Origen',
                'Técnico garantía', 'Supervisor', 'Causa'],
    'Presupuesto': ['CODIGO', 'FECHA', 'ALIADO', 'MOVIL', 'NOMBRE', 'CEDULA', 'ELITE', 'CUENTA', 'T_USER', 'IDORDEN_DE_TRABAJO', 'CODCIUDAD',
                    'CODNODO', 'AREA', 'CECO', 'CLASE', 'FACTURADO', 'CANTIDAD_ACTIVIDAD', 'COMUNIDAD', 'MODULO', 'CARPETA', 'TIPO_TRABAJO',
                    'SUBTIPO_TRABAJO', 'FECHA_CIERRE', 'Precio', 'Supervisor'],
    'Supervisiones': ['Cedula', 'Nombre', 'Intervalos', 'Fecha', 'Direccion', 'Tipo Actividad', 'Subtipo', 'Orden', 'Zona', 'Aptitud laboral',
                      'Inicio', 'Fin', 'Tiempo', 'Nodo', 'Cuenta', 'Reincidencias', 'Reincidencias Garantia', 'Tipo', 'Causa', 'Ciudad'],
}
FORMATO_FECHA = 'yyyy-mm-dd'


def crear(path):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for hoja, cols in ENCABEZADOS.items():
        ws = wb.create_sheet(hoja)
        ws.append(cols)
        ws.freeze_panes = 'A2'
    wb.save(path)


class _Tablas(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.tablas, self._fila, self._celda = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == 'table': self.tablas.append([])
        elif tag == 'tr' and self.tablas: self._fila = []
        elif tag in ('td', 'th') and self._fila is not None: self._celda = ''

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self._celda is not None:
            self._fila.append(' '.join(self._celda.split())); self._celda = None
        elif tag == 'tr' and self._fila is not None:
            self.tablas[-1].append(self._fila); self._fila = None

    def handle_data(self, data):
        if self._celda is not None: self._celda += data


def _num(x):
    try: return int(x)
    except ValueError: return x


def leer_garantias(html_txt, fecha):
    p = _Tablas(); p.feed(html_txt)
    t = next(t for t in p.tablas if t and 'Orden hoy' in t[0] and 'Técnico garantía' in t[0])
    cab, filas = t[0], t[1:]
    out = []
    for f in filas:
        r = dict(zip(cab, f))
        d, m = (int(x) for x in r['Fecha evento'].split('/'))
        anio = fecha.year - 1 if m > fecha.month else fecha.year
        out.append({'Días': _num(r['Días']), 'Prioridad': r['Prioridad'], 'Municipio': r['Municipio'], 'Cuenta': _num(r['Cuenta']),
                    'Orden hoy': _num(r['Orden hoy']), 'Fecha': fecha, 'OT inicial': _num(r['OT inicial']),
                    'Fecha evento': dt.date(anio, m, d), 'Origen': r['Origen'], 'Técnico garantía': r['Técnico garantía']})
    return out


def _clave(nombre):
    return ' '.join(sorted(toks(nombre)))


def _personal(path, fecha):
    """Nombre -> (cédula, supervisor). Primero la hoja del mes; los que no estén ahí, de la del mes anterior y de Hoja1."""
    x = pd.ExcelFile(path)
    hojas = [MESES[fecha.month - 1], MESES[fecha.month - 2], 'Hoja1']
    out = {}
    for h in hojas:
        if h not in x.sheet_names:
            continue
        if h == 'Hoja1':
            d = pd.read_excel(x, h, usecols='L:P')
        else:
            d = pd.read_excel(x, h)
        if not {'CEDULA', 'NOMBRE', 'SUPERVISOR'} <= set(d.columns):
            continue
        d = d[d.CEDULA.notna() & d.NOMBRE.notna() & d.SUPERVISOR.notna()]
        for r in d.itertuples():
            out.setdefault(_clave(r.NOMBRE), (int(r.CEDULA), r.SUPERVISOR))
    return out


def _buscar(nombre, per):
    k = _clave(nombre)
    if k in per: return per[k]
    m = difflib.get_close_matches(k, per.keys(), n=1, cutoff=0.85)
    if m: return per[m[0]]
    # Nombre incompleto en uno de los dos lados: todas las palabras del más corto están en el otro, y hay un solo candidato.
    t = set(k.split())
    c = [v for kk, v in per.items() if len(set(kk.split()) & t) >= 2 and (set(kk.split()) <= t or t <= set(kk.split()))]
    if len(c) == 1: return c[0]
    if c: return (None, None)
    # Palabras con letras perdidas (DAZ por DÍAZ) o mal escritas (REINERO por REINERIO): cada palabra del nombre
    # más corto se parece a una del otro; un solo candidato.
    def parecidas(a, b):
        return all(any(difflib.SequenceMatcher(None, x, y).ratio() >= 0.8 for y in b) for x in a)
    c = [v for kk, v in per.items() if len(kk.split()) >= 2 and len(t) >= 2 and
         (parecidas(kk.split(), t) if len(kk.split()) <= len(t) else parecidas(t, kk.split()))]
    return c[0] if len(c) == 1 else (None, None)


def agregar_calidad(path, html_txt, fecha, personal_path):
    """Agrega las garantías del correo a la pestaña Calidad. Devuelve cuántas filas nuevas escribió."""
    per = _personal(personal_path, fecha)
    wb = openpyxl.load_workbook(path)
    ws = wb['Calidad']
    cols = ENCABEZADOS['Calidad']
    def k(fila): return (str(fila['Cuenta']), str(fila['Orden hoy']), str(fila['Fecha'])[:10], str(fila['Técnico garantía']))
    vistas = {k(dict(zip(cols, [c.value for c in row]))) for row in ws.iter_rows(min_row=2)}
    nuevas = 0
    for r in leer_garantias(html_txt, fecha):
        if k(r) in vistas: continue
        r['Cedula Tecnico'], r['Supervisor'] = _buscar(r['Técnico garantía'], per)
        ws.append([r.get(c) for c in cols])
        for c in ('Fecha', 'Fecha evento'):
            ws.cell(ws.max_row, cols.index(c) + 1).number_format = FORMATO_FECHA
        vistas.add(k(r)); nuevas += 1
    wb.save(path)
    return nuevas


ESTADOS_ACTIVIDAD = ('Completado', 'No completado')   # como en los meses anteriores: sin canceladas ni suspendidas


def mapa_actividad(excels):
    """Subtipo de la orden -> Actividad (carpeta de OFS), tomado de las pestañas Actividades ya llenas."""
    out = {}
    for x in excels:
        a = pd.read_excel(x, 'Actividades', usecols=['Subtipo Actividad', 'Actividad']).dropna()
        for sub, g in a.groupby('Subtipo Actividad'):
            out.setdefault(sub, g.Actividad.value_counts().index[0])
    return out


def _hora(x):
    x = str(x).strip()
    if not x or x == 'nan': return None
    pm, am = x.upper().endswith('PM'), x.upper().endswith('AM')
    h, m = x[:-2].strip().split(':')[:2] if (pm or am) else x.split(':')[:2]
    h = int(h) % 12 + (12 if pm else 0) if (pm or am) else int(h)
    return dt.time(h, int(m))


def _duracion(ini, fin):
    if not (ini and fin): return None
    mins = (fin.hour * 60 + fin.minute) - (ini.hour * 60 + ini.minute)
    return dt.time(mins // 60, mins % 60) if mins >= 0 else None


def agregar_actividades(path, tsv_path, personal_path, mapa):
    """Pone en Actividades las órdenes de un día leídas de la Vista de lista de OFS (TSV del comando F12).
    Si ese día ya estaba, lo reemplaza. Devuelve cuántas filas quedaron del día."""
    t = pd.read_csv(tsv_path, sep='\t', dtype=str, encoding='utf-8-sig').fillna('')
    t = t[(t['Orden de trabajo'] != '') & t.Estado.isin(ESTADOS_ACTIVIDAD)]
    if not len(t): return 0
    fechas = {dt.datetime.strptime(f, '%d/%m/%y').date() for f in t.Fecha}
    per = _personal(personal_path, min(fechas))
    wb = openpyxl.load_workbook(path)
    ws = wb['Actividades']
    cols = ENCABEZADOS['Actividades']
    i_f = cols.index('Fecha')
    for row in range(ws.max_row, 1, -1):
        v = ws.cell(row, i_f + 1).value
        if v is not None and (v.date() if isinstance(v, dt.datetime) else v) in fechas:
            ws.delete_rows(row)
    for r in t.itertuples(index=False):
        r = dict(zip(t.columns, r))
        ced, sup = _buscar(r['Recurso'], per)
        ini, fin = _hora(r['Inicio']), _hora(r['Fin'])
        total = _duracion(ini, fin)
        fila = {'Cedula': ced, 'Tecnico': r['Recurso'], 'Franja': r['Intervalos de tiempo'],
                'Fecha': dt.datetime.strptime(r['Fecha'], '%d/%m/%y').date(), 'Supervisor': sup,
                'Tipo Actividad': r['Tipo de Actividad'], 'Subtipo Actividad': r['Subtipo de la Orden de Trabajo'],
                'Orden': _num(r['Orden de trabajo'].split('_')[0]), 'Actividad': mapa.get(r['Subtipo de la Orden de Trabajo']),
                'Inicio': ini, 'Fin': fin, 'Total': total, 'Estado': r['Estado'], 'Nodo': r['Nodo'],
                'Cuenta': _num(r['Número de cuenta']), 'Reprogramacion': _num(r['Numero de Reprogramaciones'] or '0'),
                'Causa': r['Código de causa 3 del IIMS'] or None}
        ws.append([fila[c] for c in cols])
        ws.cell(ws.max_row, i_f + 1).number_format = FORMATO_FECHA
        for c in ('Inicio', 'Fin', 'Total'):
            ws.cell(ws.max_row, cols.index(c) + 1).number_format = 'hh:mm:ss'
    wb.save(path)
    return len(t)


def agregar_inicio(path, tsv_path, mapa):
    """Pone en Inicio la lista de OFS tomada al empezar el día (todas las órdenes, cualquier estado).
    Si ese día ya estaba, lo reemplaza. Devuelve cuántas filas quedaron del día."""
    t = pd.read_csv(tsv_path, sep='\t', dtype=str, encoding='utf-8-sig').fillna('')
    t = t[t['Orden de trabajo'] != '']
    if not len(t): return 0
    fechas = {dt.datetime.strptime(f, '%d/%m/%y').date() for f in t.Fecha}
    wb = openpyxl.load_workbook(path)
    ws = wb['Inicio']
    cols = ENCABEZADOS['Inicio']
    i_f = cols.index('Fecha')
    for row in range(ws.max_row, 1, -1):
        v = ws.cell(row, i_f + 1).value
        if v is not None and (v.date() if isinstance(v, dt.datetime) else v) in fechas:
            ws.delete_rows(row)
    for r in t.itertuples(index=False):
        r = dict(zip(t.columns, r))
        fila = {'Cedula': r['Actividad'], 'Nombre': r['Recurso'], 'Franja': r['Intervalos de tiempo'],
                'Fecha': dt.datetime.strptime(r['Fecha'], '%d/%m/%y').date(), 'Direccion': None,
                'Tipo Actividad': r['Tipo de Actividad'], 'Subtipo de la orden': r['Subtipo de la Orden de Trabajo'],
                'Orden': r['Orden de trabajo'], 'Tipo': mapa.get(r['Subtipo de la Orden de Trabajo']),
                'Inicio': _hora(r['Inicio']), 'Fin': _hora(r['Fin']), 'Horas': None, 'Estado': r['Estado'], 'Nodo': r['Nodo'],
                'Cuenta': _num(r['Número de cuenta']), 'Numero Reprogramacion': _num(r['Numero de Reprogramaciones'] or '0'),
                'Causa 3': r['Código de causa 3 del IIMS'] or None}
        ws.append([fila[c] for c in cols])
        ws.cell(ws.max_row, i_f + 1).number_format = FORMATO_FECHA
    wb.save(path)
    return len(t)


def agregar_supervisiones(path, tsv_path, personal_path):
    """Pone en Supervisiones las visitas de supervisión de un día (cuenta SuperConectar de OFS), solo de Ibagué.
    Si ese día ya estaba, lo reemplaza. Devuelve cuántas filas quedaron del día."""
    t = pd.read_csv(tsv_path, sep='\t', dtype=str, encoding='utf-8-sig').fillna('')
    t = t[t['Tipo de Actividad'].map(lambda x: ascii_up(x).startswith('SUPERVIS')) & (t.Ciudad.map(ascii_up) == 'IBAGUE')]
    if not len(t): return 0
    fechas = {dt.datetime.strptime(f, '%d/%m/%y').date() for f in t.Fecha}
    per = _personal(personal_path, min(fechas))
    wb = openpyxl.load_workbook(path)
    ws = wb['Supervisiones']
    cols = ENCABEZADOS['Supervisiones']
    i_f = cols.index('Fecha')
    for row in range(ws.max_row, 1, -1):
        v = ws.cell(row, i_f + 1).value
        if v is not None and (v.date() if isinstance(v, dt.datetime) else v) in fechas:
            ws.delete_rows(row)
    for r in t.itertuples(index=False):
        r = dict(zip(t.columns, r))
        ini, fin = _hora(r['Inicio']), _hora(r['Fin'])
        fila = {'Cedula': _buscar(r['Recurso'], per)[0], 'Nombre': r['Recurso'], 'Intervalos': r['Intervalos de tiempo'],
                'Fecha': dt.datetime.strptime(r['Fecha'], '%d/%m/%y').date(), 'Direccion': None,
                'Tipo Actividad': 'Supervision', 'Subtipo': r['Subtipo de la Orden de Trabajo'],
                'Orden': _num(r['Orden Original'].split('_')[0]), 'Zona': r['Zonas de trabajo'],
                'Aptitud laboral': r['Aptitud laboral'] or None, 'Inicio': ini, 'Fin': fin, 'Tiempo': _duracion(ini, fin),
                'Nodo': r['Nodo'], 'Cuenta': _num(r['Número de cuenta']),
                'Reincidencias': _num(r['Numero de Reincidencias Serivicios'] or '0'),
                'Reincidencias Garantia': _num(r['Numero de Reincidencias Calidad'] or '0'),
                'Tipo': r['Tipo de Red'], 'Causa': r['Código de causa 3 del IIMS'] or None, 'Ciudad': 'Ibague'}
        ws.append([fila[c] for c in cols])
        ws.cell(ws.max_row, i_f + 1).number_format = FORMATO_FECHA
        for c in ('Inicio', 'Fin', 'Tiempo'):
            ws.cell(ws.max_row, cols.index(c) + 1).number_format = 'hh:mm:ss'
    wb.save(path)
    return len(t)


# Códigos que no pagan (confirmado por el usuario): precio 0, para que no salgan como "sin precio".
PRECIOS_FIJOS = {'NFXTOTEP': 0}


def mapa_precios(excels):
    """CODIGO -> Precio, tomado de las pestañas Presupuesto ya llenas (cada código tiene un solo precio)."""
    out = dict(PRECIOS_FIJOS)
    for x in excels:
        if 'Presupuesto' not in pd.ExcelFile(x).sheet_names: continue
        d = pd.read_excel(x, 'Presupuesto', usecols=['CODIGO', 'Precio']).dropna()
        for cod, g in d.groupby('CODIGO'):
            out.setdefault(cod, int(g.Precio.value_counts().index[0]))
    return out


def _supervisor_por_cedula(path, fecha):
    return {k: v[0] for k, v in _personal_por_cedula(path, fecha).items()}


def _personal_por_cedula(path, fecha):
    """Cédula -> (supervisor, carpeta), de la hoja del mes; los que no estén, del mes anterior y de Hoja1."""
    x = pd.ExcelFile(path)
    out = {}
    for h in [MESES[fecha.month - 1], MESES[fecha.month - 2], 'Hoja1']:
        if h not in x.sheet_names: continue
        d = pd.read_excel(x, h, usecols='L:P') if h == 'Hoja1' else pd.read_excel(x, h)
        if not {'CEDULA', 'SUPERVISOR'} <= set(d.columns): continue
        d = d[d.CEDULA.notna() & d.SUPERVISOR.notna()]
        for r in d.itertuples():
            try: out.setdefault(int(r.CEDULA), (r.SUPERVISOR, getattr(r, 'CARPETA', None)))
            except (TypeError, ValueError): pass
    return out


def agregar_presupuesto(path, base_path, personal_path, precios, ciudad='IBA'):
    """Pone en Presupuesto la facturación de Ibagué del consolidado de Viviana (Base_INFORME_CUENTA_*.xlsx).
    Los días que trae el consolidado reemplazan a los que ya estaban. Devuelve (filas, códigos sin precio)."""
    b = pd.read_excel(base_path, 0)
    b = b[b.CODCIUDAD.astype(str).str.strip().str.upper() == ciudad].copy()
    if not len(b): return 0, []
    b['FECHA'] = pd.to_datetime(b.FECHA, errors='coerce')
    b = b[b.FECHA.notna()]
    fechas = set(b.FECHA.dt.date)
    per = _personal_por_cedula(personal_path, min(fechas))
    wb = openpyxl.load_workbook(path)
    ws = wb['Presupuesto']
    cols = ENCABEZADOS['Presupuesto']
    i_f = cols.index('FECHA')
    for row in range(ws.max_row, 1, -1):
        v = ws.cell(row, i_f + 1).value
        if v is not None and (v.date() if isinstance(v, dt.datetime) else v) in fechas:
            ws.delete_rows(row)
    sin_precio = set()
    for r in b.to_dict('records'):
        r = {k: (None if (isinstance(v, float) and pd.isna(v)) or v is pd.NaT else v) for k, v in r.items()}
        r['FECHA'] = r['FECHA'].date()
        if isinstance(r.get('FECHA_CIERRE'), pd.Timestamp): r['FECHA_CIERRE'] = r['FECHA_CIERRE'].to_pydatetime()
        r['Precio'] = precios.get(r['CODIGO'])
        if r['Precio'] is None: sin_precio.add(r['CODIGO'])
        # El consolidado trae la carpeta vacía ("--"): la carpeta es la del técnico en el control de personal.
        try: s_c = per.get(int(r['CEDULA']))
        except (TypeError, ValueError): s_c = None
        r['Supervisor'] = s_c[0] if s_c else None
        if s_c and isinstance(s_c[1], str) and s_c[1].strip(): r['CARPETA'] = s_c[1]
        ws.append([r.get(c) for c in cols])
        ws.cell(ws.max_row, i_f + 1).number_format = FORMATO_FECHA
    wb.save(path)
    return len(b), sorted(sin_precio)



def agregar_nodone(path, json_path, fecha):
    """Pone en la hoja Actividades la columna 'No Done Razones' de las órdenes No completado del día `fecha`.
    json_path: lista [{ot: '9468065_L_CO_781', razon, ok}] leída del detalle de cada actividad en OFS (tools/ofs_nodone.js).
    Devuelve cuántas filas quedaron con razón."""
    import json
    datos = {}
    for d in json.load(open(json_path, encoding='utf-8')):
        if d.get('ok') and d.get('razon'):
            try: datos[int(str(d['ot']).split('_')[0])] = d['razon']
            except ValueError: pass
    wb = openpyxl.load_workbook(path)
    ws = wb['Actividades']
    enc = [c.value for c in ws[1]]
    if 'No Done Razones' not in enc:
        ws.cell(1, len(enc) + 1, 'No Done Razones'); enc.append('No Done Razones')
    iO, iF, iE, iR = (enc.index(c) + 1 for c in ('Orden', 'Fecha', 'Estado', 'No Done Razones'))
    n = 0
    for r in range(2, ws.max_row + 1):
        f = ws.cell(r, iF).value
        f = f.date() if isinstance(f, dt.datetime) else f
        if f != fecha or ws.cell(r, iE).value != 'No completado': continue
        try: o = int(ws.cell(r, iO).value)
        except (TypeError, ValueError): continue
        if o in datos:
            ws.cell(r, iR, datos[o]); n += 1
    wb.save(path)
    return n

if __name__ == '__main__':
    if sys.argv[1] == 'crear':
        crear(sys.argv[2])
    elif sys.argv[1] == 'calidad':
        n = agregar_calidad(sys.argv[2], open(sys.argv[3], encoding='utf-8').read(), dt.date.fromisoformat(sys.argv[4]), sys.argv[5])
        print('Calidad: filas nuevas', n)
    elif sys.argv[1] == 'inicio':
        # inicio <archivo.xlsx> <ofs.tsv> <excel de meses anteriores> ...
        print('Inicio del día:', agregar_inicio(sys.argv[2], sys.argv[3], mapa_actividad(sys.argv[4:])))
    elif sys.argv[1] == 'supervisiones':
        # supervisiones <archivo.xlsx> <ofs_supervisiones.tsv> <Control_Personal.xlsx>
        print('Supervisiones del día:', agregar_supervisiones(sys.argv[2], sys.argv[3], sys.argv[4]))
    elif sys.argv[1] == 'presupuesto':
        # presupuesto <archivo.xlsx> <Base_INFORME_CUENTA.xlsx> <Control_Personal.xlsx> <Seguimiento de meses anteriores.xlsx> ...
        n, sp = agregar_presupuesto(sys.argv[2], sys.argv[3], sys.argv[4], mapa_precios(sys.argv[5:]))
        print('Presupuesto (Ibagué):', n, 'filas; códigos sin precio:', sp or 'ninguno')
    elif sys.argv[1] == 'nodone':
        # nodone <archivo.xlsx> <nodone.json> <AAAA-MM-DD>
        print('Razones No Done:', agregar_nodone(sys.argv[2], sys.argv[3], dt.date.fromisoformat(sys.argv[4])))
    elif sys.argv[1] == 'actividades':
        # actividades <archivo.xlsx> <ofs.tsv> <Control_Personal.xlsx> <excel de meses anteriores> ...
        n = agregar_actividades(sys.argv[2], sys.argv[3], sys.argv[4], mapa_actividad(sys.argv[5:]))
        print('Actividades del día:', n)
