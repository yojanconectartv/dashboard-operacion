"""Rendimiento por técnico, carpeta y día, a partir de los Excel "Seguimiento Operacion".

Uso: python3 -I -m tools.fact_dias <salida.json> <excel1> [<excel2> ...]
Salida (archivo intermedio, NO se publica: lleva cédula):
  [{mes, dia, cedula, supervisor, carpeta, valor, actividades, completadas}]
valor = Precio x CANTIDAD_ACTIVIDAD (pestaña Presupuesto); actividades/completadas de la pestaña Actividades.
"""
import json
import sys
import pandas as pd
from tools.comun import canon_carpeta, sup_of


def _fecha(col):
    return pd.to_datetime(col, errors='coerce').dt.strftime('%Y-%m-%d')


def leer(files):
    P, A = [], []
    for f in files:
        x = pd.ExcelFile(f)
        if 'Presupuesto' in x.sheet_names:
            P.append(pd.read_excel(x, 'Presupuesto', usecols=['FECHA', 'CEDULA', 'IDORDEN_DE_TRABAJO', 'CODIGO', 'CARPETA',
                                                             'Precio', 'CANTIDAD_ACTIVIDAD', 'Supervisor']))
        A.append(pd.read_excel(x, 'Actividades', usecols=['Fecha', 'Cedula', 'Supervisor', 'Actividad', 'Orden', 'Estado']))
    p = pd.concat(P) if P else pd.DataFrame(columns=['FECHA', 'CEDULA', 'IDORDEN_DE_TRABAJO', 'CODIGO', 'CARPETA', 'Precio',
                                                     'CANTIDAD_ACTIVIDAD', 'Supervisor'])
    a = pd.concat(A)
    p['dia'] = _fecha(p.FECHA)
    p = p.drop_duplicates(subset=['IDORDEN_DE_TRABAJO', 'CODIGO', 'dia', 'CEDULA'])
    p = p.assign(carpeta=p.CARPETA.map(canon_carpeta), supervisor=p.Supervisor.map(sup_of), cedula=p.CEDULA,
                 valor=pd.to_numeric(p.Precio, errors='coerce').fillna(0) * pd.to_numeric(p.CANTIDAD_ACTIVIDAD, errors='coerce').fillna(1))
    a['dia'] = _fecha(a.Fecha)
    a = a.drop_duplicates(subset=['Orden', 'dia', 'Cedula', 'Actividad', 'Estado'])
    a = a.assign(carpeta=a.Actividad.map(canon_carpeta), supervisor=a.Supervisor.map(sup_of), cedula=a.Cedula,
                 comp=(a.Estado == 'Completado').astype(int))
    p = p[p.carpeta.notna() & p.supervisor.notna() & p.dia.notna() & p.cedula.notna()]
    a = a[a.carpeta.notna() & a.supervisor.notna() & a.dia.notna() & a.cedula.notna()]
    return p, a


def agregar(p, a):
    k = ['dia', 'cedula', 'carpeta']
    gp = p.groupby(k).agg(valor=('valor', 'sum'), sup_p=('supervisor', lambda x: x.value_counts().index[0]))
    ga = a.groupby(k).agg(actividades=('comp', 'size'), completadas=('comp', 'sum'),
                          sup_a=('supervisor', lambda x: x.value_counts().index[0]))
    d = gp.join(ga, how='outer').reset_index()
    d['supervisor'] = d.sup_p.fillna(d.sup_a)
    d[['valor', 'actividades', 'completadas']] = d[['valor', 'actividades', 'completadas']].fillna(0).round().astype(int)
    d['cedula'] = pd.to_numeric(d.cedula, errors='coerce').astype('Int64')
    d['mes'] = d.dia.str[:7]
    return d[['mes', 'dia', 'cedula', 'supervisor', 'carpeta', 'valor', 'actividades', 'completadas']]


def main(out, files):
    d = agregar(*leer(files))
    json.dump([{k: (int(v) if k == 'cedula' else v) for k, v in r.items()} for r in d.to_dict('records')],
              open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('rend_tecnico_carpeta:', len(d), 'filas;', d.groupby('mes').valor.sum().to_dict())


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
