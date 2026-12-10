"""Gestión del archivo de potenciales Brownfield: organizarlo, marcar las cuentas ya migradas y asignar visitas diarias.

Cada supervisor tiene cada día 5 visitas pendientes: se le reenvían las que no ha gestionado y se completan con nuevas
(2 pymes y masivo de una misma troncal). Si no gestionó ninguna, se le reenvían con un recordatorio.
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


def asignar_dia(o, supervisores, fecha, n_pymes=2, n_masivo=3, cupos=None, troncal_pref=None):
    """Asigna las visitas del día. Devuelve (archivo actualizado, {supervisor: [filas asignadas como dict]}).
    cupos: {supervisor: cuántas nuevas necesita} (por defecto n_pymes + n_masivo); troncal_pref: {supervisor: troncal}
    para darle masivo cerca de las visitas que ya tiene pendientes."""
    o = o.copy()
    cupos = cupos or {}
    troncal_pref = troncal_pref or {}
    asign = {s: [] for s in supervisores}
    for s in supervisores:
        total = cupos.get(s, n_pymes + n_masivo)
        if total <= 0: continue
        lib = _libres(o)
        pym = lib[lib.Tipo == 'Pymes']
        # pymes: preferir las de un mismo nodo
        if pym.Nodo.notna().any():
            nodo = pym.Nodo.value_counts().index[0]
            pym = pd.concat([pym[pym.Nodo == nodo], pym[pym.Nodo != nodo]])
        idx = list(pym.index[:min(n_pymes, total)])
        faltan = total - len(idx)
        mas = lib[(lib.Tipo != 'Pymes') & ~lib.index.isin(idx)]
        if len(mas) and faltan:
            # la troncal preferida (donde ya tiene pendientes) o la que tenga más cuentas libres; luego el mismo nodo
            tr = mas.Troncal.value_counts()
            t0 = troncal_pref.get(s) if troncal_pref.get(s) in tr.index else tr.index[0]
            nodo = mas[mas.Troncal == t0].Nodo.iloc[0]
            orden = pd.concat([mas[mas.Troncal == t0], mas[(mas.Troncal != t0) & (mas.Nodo == nodo)], mas[(mas.Troncal != t0) & (mas.Nodo != nodo)]])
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
OPCIONES = '"Agendada,OK,Razonada,No hay troncal,No contesta,No interesado,Dirección errada,Otra (escribir)"'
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


def _mensaje(sup, visitas, fecha, enlace, recordatorio=False):
    nombre = sup.split()[0]
    dia = f'{DIAS[fecha.weekday()]} {fecha.day} de {MESES[fecha.month - 1]}'
    if recordatorio:
        lineas = [f'Buenos días, {nombre}. Aún no veo en el archivo la gestión de las visitas que te envié, así que te las reenvío. '
                  'Necesito que hoy registres la gestión de cada una, por favor.',
                  f'Tus {len(visitas)} visitas de potenciales Brownfield para hoy, {dia}:']
    else:
        lineas = [f'Buenos días, {nombre}. Estas son tus {len(visitas)} visitas de potenciales Brownfield para hoy, {dia}:']
    limpio = lambda x: ' '.join(str(x).split()) if x is not None and not (isinstance(x, float) and pd.isna(x)) else ''
    for i, v in enumerate(visitas, 1):
        tels = [t for t in (_tel(v.get(k)) for k in ('Teléfono 1', 'Teléfono 2', 'Teléfono 3')) if t and t.strip('0')]
        tels = ' / '.join(dict.fromkeys(tels))
        partes = [f"Cuenta {v['Cuenta']}", limpio(v['Nombre']), limpio(v['Dirección']), f"Tel. {tels or 'sin teléfono'}", v['Tipo']]
        if limpio(v.get('Troncal')): partes.append(f"Troncal {limpio(v['Troncal'])}")
        f0 = _fecha(v.get('Fecha asignación'))
        if isinstance(f0, dt.date) and f0 < fecha: partes.append(f'pendiente del {f0.day} {MESES[f0.month - 1][:3]}')
        lineas.append(f'{i}. ' + ' · '.join(partes))
    lineas.append('Por favor registra en el archivo, en la columna "Observación del supervisor", cómo te fue con cada visita: '
                  'si se pudo agendar, si no hay troncal o cualquier otra novedad.')
    lineas.append(f'Enlace del archivo (guárdalo, es el mismo todos los días): {enlace}')
    lineas.append('Gracias.')
    return '\n'.join(lineas)


def _sin_tildes(x):
    import unicodedata
    return ' '.join(unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().lower().split())


def asignar_archivo(path, fecha, supervisores, migradas, enlace, n_visitas=5):
    """Actualiza el Excel en su lugar (conserva lo que escribieron los supervisores): marca 'ok' las cuentas migradas,
    y deja a cada supervisor con `n_visitas` pendientes: conserva las que no ha gestionado (sin observación) y completa
    con nuevas las que gestionó o ya se migraron. Si no gestionó ninguna, se le reenvían las mismas con un recordatorio.
    Deja el archivo filtrado por supervisor. Devuelve {supervisor: mensaje de WhatsApp}."""
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    cols = [c.value for c in ws[1]]
    ix = {c: cols.index(c) for c in COLUMNAS}
    filas = []
    for r in range(2, ws.max_row + 1):
        filas.append({c: ws.cell(r, ix[c] + 1).value for c in COLUMNAS} | {'fila': r})
        # nombre de supervisor reescrito a mano (sin tilde, otras mayúsculas, espacios): se deja el nombre oficial
        s = filas[-1]['Supervisor']
        if isinstance(s, str) and s not in supervisores:
            oficial = {_sin_tildes(x): x for x in supervisores}.get(_sin_tildes(s))
            if oficial: ws.cell(r, ix['Supervisor'] + 1, oficial); filas[-1]['Supervisor'] = oficial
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
    vacia = lambda x: x is None or (isinstance(x, float) and pd.isna(x)) or not str(x).strip()
    o['pendiente'] = o.Supervisor.notna() & o['Observación del supervisor'].map(vacia) & (o.Novedades != 'ok')
    _registrar_gestion(wb, o, fecha)
    # cuántas nuevas necesita cada uno para completar 5 (las gestionadas o migradas se reemplazan)
    cupos = {s: max(0, n_visitas - int((o.pendiente & (o.Supervisor == s)).sum())) for s in supervisores}
    pref = {}
    for s in supervisores:
        t = o[o.pendiente & (o.Supervisor == s) & (o.Tipo != 'Pymes')].Troncal.dropna()
        if len(t): pref[s] = t.mode().iloc[0]
    if any(cupos.values()):
        o2, _ = asignar_dia(o.drop(columns=['fila', 'pendiente']), supervisores, fecha, cupos=cupos, troncal_pref=pref)
        nuevas = o2.Supervisor.notna() & o.Supervisor.isna()
        for i in o2.index[nuevas]:
            r, s = int(o.at[i, 'fila']), o2.at[i, 'Supervisor']
            ws.cell(r, ix['Supervisor'] + 1, s)
            c = ws.cell(r, ix['Fecha asignación'] + 1, fecha); c.number_format = 'yyyy-mm-dd'
            o.at[i, 'Supervisor'], o.at[i, 'Fecha asignación'], o.at[i, 'pendiente'] = s, fecha, True
    _filtrar_por_supervisor(ws, ix['Supervisor'], [x for x in dict.fromkeys(o.Supervisor.dropna())])
    _lista_observacion(ws, ix['Observación del supervisor'])
    wb.save(path)
    msgs = {}
    for s in supervisores:
        v = o[o.pendiente & (o.Supervisor == s)].sort_values(['Fecha asignación', 'fila'])
        if not len(v): continue
        # las que vienen de días anteriores primero; en cada grupo, pymes primero
        v = pd.concat([g.sort_values('Tipo', key=lambda t: t != 'Pymes', kind='stable') for _, g in v.groupby('Fecha asignación', sort=True)])
        recordatorio = not (v['Fecha asignación'] == fecha).any()
        msgs[s] = _mensaje(s, v.drop(columns=['fila', 'pendiente']).to_dict('records'), fecha, enlace, recordatorio)
    return msgs


def _lista_observacion(ws, i_obs):
    """Deja en la columna de observación la lista de opciones vigente (archivos hechos con una lista anterior)."""
    from openpyxl.worksheet.datavalidation import DataValidation
    col = get_column_letter(i_obs + 1)
    dvs = [dv for dv in ws.data_validations.dataValidation if str(dv.sqref).startswith(col)]
    if dvs:
        for dv in dvs: dv.formula1 = OPCIONES
    else:
        dv = DataValidation(type='list', formula1=OPCIONES, allow_blank=True, showErrorMessage=False)
        ws.add_data_validation(dv); dv.add(f'{col}2:{col}{ws.max_row}')


def _hoja(wb, nombre, encabezado):
    if nombre in wb.sheetnames: return wb[nombre]
    ws = wb.create_sheet(nombre); ws.append(encabezado)
    for i, w in enumerate([12, 20, 50, 14, 14][:len(encabezado)], 1): ws.column_dimensions[get_column_letter(i)].width = w
    return ws


def _registrar_gestion(wb, o, fecha):
    """Hoja 'Gestión': cada visita gestionada, con el día del envío en que se vio la observación por primera vez.
    Hoja 'Envíos': las fechas de cada envío (para saber desde cuándo contar)."""
    g = _hoja(wb, 'Gestión', ['Cuenta', 'Supervisor', 'Observación', 'Fecha asignación', 'Registrada al envío del'])
    vistas = {r[0] for r in g.iter_rows(min_row=2, values_only=True)}
    hechas = o[o.Supervisor.notna() & ~o.pendiente & o['Observación del supervisor'].notna()]
    for i, r in hechas.iterrows():
        if r['Cuenta'] in vistas: continue
        g.append([r['Cuenta'], r['Supervisor'], r['Observación del supervisor'], r['Fecha asignación'], fecha])
        for c in (g.cell(g.max_row, 4), g.cell(g.max_row, 5)): c.number_format = 'yyyy-mm-dd'
    nueva = 'Envíos' not in wb.sheetnames
    e = _hoja(wb, 'Envíos', ['Fecha'])
    if nueva:   # archivo que ya venía con envíos: se toman de las fechas de asignación
        for f0 in sorted({x for x in o['Fecha asignación'].dropna() if isinstance(x, dt.date) and x < fecha}):
            e.append([f0]); e.cell(e.max_row, 1).number_format = 'yyyy-mm-dd'
    if fecha not in {_fecha(v) for (v,) in e.iter_rows(min_row=2, values_only=True)}:
        e.append([fecha]); e.cell(e.max_row, 1).number_format = 'yyyy-mm-dd'


def _tipo_obs(x):
    return str(x).split('(')[0].strip() or 'Otra'


def resumen_gestion(path, fecha, supervisores):
    """Lo que gestionó cada supervisor desde el envío anterior, sus pendientes de hoy y cómo va el archivo."""
    wb = openpyxl.load_workbook(path, read_only=True)
    wp = wb['Potenciales'] if 'Potenciales' in wb.sheetnames else wb.worksheets[0]
    filas = list(wp.iter_rows(values_only=True))
    ix = [list(filas[0]).index(c) for c in COLUMNAS]          # ignora columnas extra agregadas a mano
    d = pd.DataFrame([[r[i] if i < len(r) else None for i in ix] for r in filas[1:]], columns=COLUMNAS)
    g = pd.DataFrame(list(wb['Gestión'].iter_rows(min_row=2, values_only=True)),
                     columns=['Cuenta', 'Supervisor', 'Observación', 'Fecha asignación', 'Envío'])
    envios = sorted({_fecha(v) for (v,) in wb['Envíos'].iter_rows(min_row=2, values_only=True)})
    g['Envío'] = g['Envío'].map(_fecha)
    d['Fecha asignación'] = d['Fecha asignación'].map(_fecha)
    vacia = lambda x: x is None or (isinstance(x, float) and pd.isna(x)) or not str(x).strip()
    pend = d.Supervisor.notna() & d['Observación del supervisor'].map(vacia) & (d.Novedades != 'ok')
    out = {'fecha': fecha, 'desde': max([e for e in envios if e < fecha], default=None), 'sup': {},
           'libres': int((d.Supervisor.isna() & (d.Novedades != 'ok')).sum()), 'migradas': int((d.Novedades == 'ok').sum()),
           'total': len(d), 'gestionadas_total': len(g)}
    for s in supervisores:
        hoy = g[(g.Supervisor == s) & (g['Envío'] == fecha)]
        p = d[pend & (d.Supervisor == s)]
        out['sup'][s] = {'gestionadas': len(hoy), 'detalle': hoy.Observación.map(_tipo_obs).value_counts().to_dict(),
                         'acumuladas': int((g.Supervisor == s).sum()), 'pendientes': len(p),
                         'recordatorio': bool(len(p)) and not (p['Fecha asignación'] == fecha).any()}
    return out


def correo_resumen(r):
    f, desde = r['fecha'], r['desde']
    fdia = lambda x: f'{DIAS[x.weekday()]} {x.day} de {MESES[x.month - 1]}'
    asunto = f'Avance Brownfield asignadas - {fdia(f)}'
    periodo = f'desde el envío del {fdia(desde)}' if desde else 'hasta hoy'
    filas = ''
    for s, v in r['sup'].items():
        det = ', '.join(f'{k}: {n}' for k, n in v['detalle'].items()) or '-'
        filas += (f'<tr><td>{s}</td><td style="text-align:center">{v["gestionadas"]}</td><td>{det}</td>'
                  f'<td style="text-align:center">{v["acumuladas"]}</td><td style="text-align:center">{v["pendientes"]}</td>'
                  f'<td style="text-align:center">{"Sí" if v["recordatorio"] else "No"}</td></tr>')
    tot = sum(v['gestionadas'] for v in r['sup'].values())
    th = 'style="background:#1f4e79;color:#fff;padding:4px 8px"'
    html = (f'<p>Buenos días, Nicolás.</p><p>Este es el avance de las visitas Brownfield asignadas a los supervisores '
            f'({periodo}): <b>{tot} visitas gestionadas</b>.</p>'
            f'<table border="1" cellspacing="0" cellpadding="4" style="border-collapse:collapse;font-family:Calibri,Arial;font-size:13px">'
            f'<tr><th {th}>Supervisor</th><th {th}>Gestionadas</th><th {th}>Resultado</th><th {th}>Acumulado</th>'
            f'<th {th}>Pendientes hoy</th><th {th}>Se le recordó</th></tr>{filas}</table>'
            f'<p>Gracias.</p><p>Yojan Corsy</p>')
    return asunto, html


def _filtrar_por_supervisor(ws, col0, supervisores):
    """Deja el archivo filtrado en la columna Supervisor: solo se ven las visitas asignadas (gestionadas o no)."""
    from openpyxl.worksheet.filters import FilterColumn, Filters
    t = list(ws.tables.values())[0] if ws.tables else None
    af = t.autoFilter if t is not None else ws.auto_filter
    if t is not None and af is None:
        from openpyxl.worksheet.filters import AutoFilter
        t.autoFilter = af = AutoFilter(ref=t.ref)
    af.filterColumn = [FilterColumn(colId=col0, filters=Filters(filter=list(supervisores)))]
    for r in range(2, ws.max_row + 1):
        ws.row_dimensions[r].hidden = ws.cell(r, col0 + 1).value is None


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

# A quién se le envía cada mañana el resumen de la gestión.
CORREO_RESUMEN = 'nicolas.pulgarin@grupoconectar.co'

if __name__ == '__main__':
    # python3 -m tools.potenciales asignar <Potenciales.xlsx> <AAAA-MM-DD> <salida_mensajes.json> <enlace> <Seguimiento *.xlsx> ...
    import json
    _, cmd, archivo, fecha, salida, enlace, *seg = sys.argv
    msgs = asignar_archivo(archivo, dt.date.fromisoformat(fecha), list(CONTACTOS), migradas_de(seg), enlace)
    json.dump([{'supervisor': s, 'contacto_whatsapp': CONTACTOS[s], 'mensaje': m} for s, m in msgs.items()],
              open(salida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    r = resumen_gestion(archivo, dt.date.fromisoformat(fecha), list(CONTACTOS))
    asunto, html = correo_resumen(r)
    json.dump({'para': CORREO_RESUMEN, 'asunto': asunto, 'html': html,
               'resumen': {s: {k: v for k, v in x.items()} for s, x in r['sup'].items()}, 'libres': r['libres']},
              open(salida.rsplit('.', 1)[0] + '_correo.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print(len(msgs), 'mensajes')
