"""Gestión del archivo de potenciales Brownfield: organizarlo, marcar las cuentas ya migradas y asignar visitas diarias.

Cada supervisor recibe cada día 5 visitas: 2 pymes y 3 masivo; las masivo de una misma troncal (misma zona).
Si se acaban las pymes, se completa con masivo.
"""
import datetime as dt
import pandas as pd

COLUMNAS = ['Cuenta', 'Nombre', 'Dirección', 'Teléfono 1', 'Teléfono 2', 'Teléfono 3', 'Tipo', 'Edificio', 'Nodo', 'Troncal',
            'Novedades', 'Supervisor', 'Fecha asignación', 'Observación del supervisor']


def _arreglar(x):
    """Texto con tildes dañadas (HERNÃNDEZ): se intenta recuperar; si no, queda igual."""
    if not isinstance(x, str): return x
    try: return x.encode('latin1').decode('utf8')
    except (UnicodeEncodeError, UnicodeDecodeError): return x


def _tel(x):
    if pd.isna(x): return None
    try: return str(int(float(x)))
    except (TypeError, ValueError): return str(x)


def organizar(d, migradas):
    o = pd.DataFrame({
        'Cuenta': d.CUENTA, 'Nombre': d.NOMBRE.map(_arreglar), 'Dirección': d.DIRECCION_HHPP.map(_arreglar),
        'Teléfono 1': d.TEL1.map(_tel), 'Teléfono 2': d.TEL2.map(_tel), 'Teléfono 3': d.TEL3.map(_tel), 'Tipo': d.Tipo,
        'Edificio': d.NOMBRE_EDIFICIO.map(_arreglar), 'Nodo': d.NODO, 'Troncal': d.TRONCAL})
    o = o.drop_duplicates('Cuenta').reset_index(drop=True)
    o['Novedades'] = o.Cuenta.map(lambda c: 'ok' if c in migradas else None)
    o['Supervisor'] = None
    o['Fecha asignación'] = None
    o['Observación del supervisor'] = None
    return o[COLUMNAS]


def _libres(o):
    return o[o.Novedades.isna() & o.Supervisor.isna()]


def asignar_dia(o, supervisores, fecha, n_pymes=2, n_masivo=3):
    """Asigna las visitas del día. Devuelve (archivo actualizado, {supervisor: [filas asignadas como dict]})."""
    o = o.copy()
    asign = {s: [] for s in supervisores}
    for s in supervisores:
        lib = _libres(o)
        pym = lib[lib.Tipo == 'Pymes']
        # pymes: preferir las de un mismo nodo
        if pym.Nodo.notna().any():
            nodo = pym.Nodo.value_counts().index[0]
            pym = pd.concat([pym[pym.Nodo == nodo], pym[pym.Nodo != nodo]])
        idx = list(pym.index[:n_pymes])
        faltan = n_masivo + (n_pymes - len(idx))
        mas = lib[(lib.Tipo != 'Pymes') & ~lib.index.isin(idx)]
        if len(mas):
            # la troncal con más cuentas libres (zona más grande primero); si no alcanza, la siguiente del mismo nodo
            tr = mas.Troncal.value_counts()
            t0 = tr.index[0]
            nodo = mas[mas.Troncal == t0].Nodo.iloc[0]
            orden = pd.concat([mas[mas.Troncal == t0], mas[(mas.Troncal != t0) & (mas.Nodo == nodo)], mas[mas.Nodo != nodo]])
            idx += list(orden.index[:faltan])
        o.loc[idx, 'Supervisor'] = s
        o.loc[idx, 'Fecha asignación'] = fecha
        asign[s] = o.loc[idx].to_dict('records')
    return o, asign


# ---------- archivo en Excel y mensajes diarios ----------
import sys
import openpyxl
from openpyxl.utils import get_column_letter

ANCHOS = {'Cuenta': 11, 'Nombre': 26, 'Dirección': 38, 'Teléfono 1': 13, 'Teléfono 2': 13, 'Teléfono 3': 13, 'Tipo': 9, 'Edificio': 24,
          'Nodo': 7, 'Troncal': 9, 'Novedades': 11, 'Supervisor': 18, 'Fecha asignación': 14, 'Observación del supervisor': 40}
OPCIONES = '"Agendada,No hay troncal,No contesta,No interesado,Dirección errada,Otra (escribir)"'
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']


def guardar(o, path):
    from openpyxl import Workbook
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook(); ws = wb.active; ws.title = 'Potenciales'
    ws.append(COLUMNAS)
    for r in o[COLUMNAS].itertuples(index=False):
        ws.append([None if (isinstance(v, float) and pd.isna(v)) else v for v in r])
    n = len(o) + 1
    t = Table(displayName='Potenciales', ref=f'A1:{get_column_letter(len(COLUMNAS))}{n}')
    t.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True); ws.add_table(t)
    ws.freeze_panes = 'B2'
    for i, c in enumerate(COLUMNAS, 1): ws.column_dimensions[get_column_letter(i)].width = ANCHOS[c]
    col = get_column_letter(COLUMNAS.index('Observación del supervisor') + 1)
    dv = DataValidation(type='list', formula1=OPCIONES, allow_blank=True, showErrorMessage=False)
    ws.add_data_validation(dv); dv.add(f'{col}2:{col}{n}')
    for c in ws[get_column_letter(COLUMNAS.index('Fecha asignación') + 1)][1:]: c.number_format = 'yyyy-mm-dd'
    wb.save(path)


def _fecha(v):
    if isinstance(v, dt.datetime): return v.date()
    return v


def _mensaje(sup, visitas, fecha, enlace):
    nombre = sup.split()[0]
    lineas = [f'Buenos días, {nombre}. Estas son tus {len(visitas)} visitas de potenciales Brownfield para hoy, '
              f'{DIAS[fecha.weekday()]} {fecha.day} de {MESES[fecha.month - 1]}:']
    limpio = lambda x: ' '.join(str(x).split()) if x is not None and not (isinstance(x, float) and pd.isna(x)) else ''
    for i, v in enumerate(visitas, 1):
        tels = [t for t in (_tel(v.get(k)) for k in ('Teléfono 1', 'Teléfono 2', 'Teléfono 3')) if t and t.strip('0')]
        tels = ' / '.join(dict.fromkeys(tels))
        partes = [f"Cuenta {v['Cuenta']}", limpio(v['Nombre']), limpio(v['Dirección']), f"Tel. {tels or 'sin teléfono'}", v['Tipo']]
        if limpio(v.get('Troncal')): partes.append(f"Troncal {limpio(v['Troncal'])}")
        lineas.append(f'{i}. ' + ' · '.join(partes))
    lineas.append('Por favor registra en el archivo, en la columna "Observación del supervisor", cómo te fue con cada visita: '
                  'si se pudo agendar, si no hay troncal o cualquier otra novedad.')
    lineas.append(f'Enlace del archivo (guárdalo, es el mismo todos los días): {enlace}')
    lineas.append('Gracias.')
    return '\n'.join(lineas)


def asignar_archivo(path, fecha, supervisores, migradas, enlace):
    """Actualiza el Excel en su lugar (conserva lo que escribieron los supervisores): marca 'ok' las cuentas migradas,
    asigna las visitas de `fecha` si aún no se han asignado, y devuelve {supervisor: mensaje de WhatsApp}."""
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    cols = [c.value for c in ws[1]]
    ix = {c: cols.index(c) for c in COLUMNAS}
    filas = []
    for r in range(2, ws.max_row + 1):
        filas.append({c: ws.cell(r, ix[c] + 1).value for c in COLUMNAS} | {'fila': r})
    o = pd.DataFrame(filas)
    for r in o.itertuples():
        if r.Cuenta in migradas and r.Novedades != 'ok':
            ws.cell(r.fila, ix['Novedades'] + 1, 'ok')
    o['Novedades'] = [('ok' if c in migradas else n) for c, n in zip(o.Cuenta, o.Novedades)]
    for k in ('Teléfono 1', 'Teléfono 2', 'Teléfono 3'):
        for r, v in zip(o.fila, o[k]):
            t = _tel(v)
            t = t if t and t.strip('0') else None
            if t != v:
                c = ws.cell(r, ix[k] + 1); c.value = t; c.number_format = '@'   # ws.cell(..., None) no borra la celda
    o['Fecha asignación'] = o['Fecha asignación'].map(_fecha)
    if not (o['Fecha asignación'] == fecha).any():
        o2, _ = asignar_dia(o.drop(columns='fila'), supervisores, fecha)
        for i, s in o2[o2['Fecha asignación'] == fecha].Supervisor.items():
            r = int(o.at[i, 'fila'])
            ws.cell(r, ix['Supervisor'] + 1, s)
            c = ws.cell(r, ix['Fecha asignación'] + 1, fecha); c.number_format = 'yyyy-mm-dd'
            o.at[i, 'Supervisor'], o.at[i, 'Fecha asignación'] = s, fecha
    wb.save(path)
    hoy = o[o['Fecha asignación'] == fecha].sort_values('fila')
    # pymes primero, luego masivo, en el orden del archivo
    hoy = pd.concat([hoy[hoy.Tipo == 'Pymes'], hoy[hoy.Tipo != 'Pymes']])
    asign = {s: hoy[hoy.Supervisor == s].drop(columns='fila').to_dict('records') for s in supervisores}
    return {s: _mensaje(s, v, fecha, enlace) for s, v in asign.items() if v}


def migradas_de(excels):
    """Cuentas con migración Brownfield hecha: actividad Brownfield completada o facturada en carpeta Brownfield."""
    out = set()
    for f in excels:
        a = pd.read_excel(f, 'Actividades', usecols=['Cuenta', 'Actividad', 'Estado'])
        a = a[a.Actividad.astype(str).str.contains('BROWNFIELD', case=False) & (a.Estado == 'Completado')]
        out |= set(pd.to_numeric(a.Cuenta, errors='coerce').dropna().astype(int))
        p = pd.read_excel(f, 'Presupuesto', usecols=['CUENTA', 'CARPETA'])
        p = p[p.CARPETA.astype(str).str.contains('Brownfield', case=False)]
        out |= set(pd.to_numeric(p.CUENTA, errors='coerce').dropna().astype(int))
    return out


# Supervisores a los que se envía, y cómo están guardados en el WhatsApp de Yojan.
CONTACTOS = {'Alexander Pedraza': 'ALEXANDER PEDRAZA MORA Mora', 'Darwin Suárez': 'Darwin Corp C',
             'Edwar Lozano': 'Lozano Duran EDWAR Fernando C', 'Juan Pablo Forero': 'Supervisor Juan Pablo C',
             'Oscar Pedrozo': 'Oscar Supervisor C', 'William Reina': 'William Reina Corporativo C'}

if __name__ == '__main__':
    # python3 -m tools.potenciales asignar <Potenciales.xlsx> <AAAA-MM-DD> <salida_mensajes.json> <enlace> <Seguimiento *.xlsx> ...
    import json
    _, cmd, archivo, fecha, salida, enlace, *seg = sys.argv
    msgs = asignar_archivo(archivo, dt.date.fromisoformat(fecha), list(CONTACTOS), migradas_de(seg), enlace)
    json.dump([{'supervisor': s, 'contacto_whatsapp': CONTACTOS[s], 'mensaje': m} for s, m in msgs.items()],
              open(salida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(msgs), 'mensajes')
