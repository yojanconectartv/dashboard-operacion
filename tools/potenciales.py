"""Gestión del archivo de potenciales Brownfield: organizarlo, marcar las cuentas ya migradas y asignar visitas diarias.

Cada supervisor recibe cada día 5 visitas: 2 pymes y 3 masivo; las masivo de una misma troncal (misma zona).
Si se acaban las pymes, se completa con masivo.
"""
import datetime as dt
import pandas as pd

COLUMNAS = ['Cuenta', 'Nombre', 'Dirección', 'Teléfono 1', 'Teléfono 2', 'Teléfono 3', 'Tipo', 'Edificio', 'Nodo', 'Troncal', 'NAP',
            'Tipo de red', 'Distrito', 'Novedades', 'Supervisor', 'Fecha asignación', 'Observación del supervisor']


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
        'Edificio': d.NOMBRE_EDIFICIO.map(_arreglar), 'Nodo': d.NODO, 'Troncal': d.TRONCAL, 'NAP': d.NAP, 'Tipo de red': d['Tipo Red'],
        'Distrito': d.ALIADO_ZONIFICADO})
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
        if len(pym):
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
