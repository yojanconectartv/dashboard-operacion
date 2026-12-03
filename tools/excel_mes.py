"""Archivo mensual "Seguimiento Operacion <Mes>.xlsx": mismas pestañas y columnas que el de octubre, solo con valores.

Uso:
  python3 -m tools.excel_mes crear "<archivo.xlsx>"
  python3 -m tools.excel_mes calidad "<archivo.xlsx>" "<correo.html>" <AAAA-MM-DD del correo> "<Control_Personal_y_Actividades reporte.xlsx>"
El correo es "Garantías agenda del día — Ibagué" de Nicolás Pulgarín; se toma su tabla "Detalle".
"""
import datetime as dt
import difflib
import html.parser
import sys
import openpyxl
import pandas as pd
from tools.comun import MESES, toks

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


if __name__ == '__main__':
    if sys.argv[1] == 'crear':
        crear(sys.argv[2])
    elif sys.argv[1] == 'calidad':
        n = agregar_calidad(sys.argv[2], open(sys.argv[3], encoding='utf-8').read(), dt.date.fromisoformat(sys.argv[4]), sys.argv[5])
        print('Calidad: filas nuevas', n)
