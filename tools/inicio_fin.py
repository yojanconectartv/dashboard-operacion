import sys, unicodedata, difflib, json
import pandas as pd
# Uso: python3 -I inicio_fin.py <carpeta_salida> <excel1> [<excel2> ...]
# Compara la pestaña Inicio (visitas asignadas al empezar el día) con la pestaña Actividades (fin del día)
# por día, carpeta y supervisor, frente a las visitas necesarias (técnicos x meta diaria por técnico).
O = sys.argv[1].rstrip('/') + '/'
files = sys.argv[2:]
META = {'Mantenimiento y posventas FTTH': 5, 'Arreglos': 5, 'Instalaciones': 4, 'Instalaciones FTTH': 3,
        'Post venta': 5, 'Brownfield': 3, 'Desconexiones': 25}
CARP = {'MANTENIMIENTO Y POSVENTAS FTTH': 'Mantenimiento y posventas FTTH', 'ARREGLOS': 'Arreglos', 'INSTALACIONES': 'Instalaciones',
        'INSTALACIONES FTTH': 'Instalaciones FTTH', 'POST VENTA': 'Post venta', 'BROWNFIELD': 'Brownfield', 'DESCONEXIONES': 'Desconexiones'}
SUPERV = [('Darwin Suárez', {'DARWIN', 'SUAREZ'}), ('Jeisson Rivas', {'JEISSON', 'RIVAS'}), ('William Reina', {'WILLIAM', 'REINA'}),
          ('Edwar Lozano', {'EDWAR', 'LOZANO'}), ('Alexander Pedraza', {'ALEXANDER', 'PEDRAZA'}), ('Juan Pablo Forero', {'JUAN', 'PABLO', 'FORERO'})]

def toks(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().upper()
    return set(x.replace('?', '').split())
def sup_of(x):
    t = toks(x)
    for name, key in SUPERV:
        if key <= t: return name
    return None
def carp(x): return CARP.get(' '.join(str(x).upper().split()))
def norm(x): return ' '.join(sorted(toks(x)))

I, A = [], []
for f in files:
    try: I.append(pd.read_excel(f, 'Inicio'))
    except ValueError: pass
    A.append(pd.read_excel(f, 'Actividades'))
rows = []
if I:
    ini = pd.concat(I).drop_duplicates(subset=['Orden', 'Fecha', 'Nombre'])
    act = pd.concat(A).drop_duplicates(subset=['Orden', 'Fecha', 'Tecnico', 'Actividad', 'Estado'])
    ini['Fecha'] = pd.to_datetime(ini.Fecha, errors='coerce'); act['Fecha'] = pd.to_datetime(act.Fecha, errors='coerce')
    ini['carpeta'] = ini.Tipo.map(carp); act['carpeta'] = act.Actividad.map(carp)
    act = act[act.carpeta.notna() & act.Tecnico.notna() & act.Estado.notna() & act.Fecha.notna()].copy()
    # supervisor de cada técnico: el más frecuente en Actividades (sirve para cruzar la pestaña Inicio)
    act['sup_raw'] = act.Supervisor.map(lambda x: sup_of(x) or ('__otro__' if pd.notna(x) else None))
    tsup = act[act.sup_raw.notna()].groupby(act.Tecnico.map(norm)).sup_raw.agg(lambda x: x.value_counts().index[0]).to_dict()
    def find_sup(n):
        k = norm(n)
        if k in tsup: return tsup[k]
        m = difflib.get_close_matches(k, tsup.keys(), n=1, cutoff=0.85)
        return tsup[m[0]] if m else 'Sin cruce'
    ini = ini[ini.carpeta.notna() & ini.Fecha.notna() & ini.Nombre.notna()].copy()
    ini = ini[~ini.Nombre.astype(str).str.upper().str.contains('CONECTAR')]   # bolsa de órdenes sin técnico, no es un técnico
    ini['sup'] = ini.Nombre.map(find_sup)
    sin = sorted(ini[ini.sup == 'Sin cruce'].Nombre.unique()); print('Técnicos de Inicio sin cruce con Actividades:', sin)
    ini = ini[ini.sup != '__otro__']                      # sin Dilmer ni otros supervisores no incluidos
    act['sup'] = act.Supervisor.map(sup_of); act = act[act.sup.notna()]
    dias = sorted(ini.Fecha.unique()); act = act[act.Fecha.isin(dias)]
    con_fin = set(act.Fecha.unique())
    main = ini.groupby(['Fecha', 'Nombre']).agg(carpeta=('carpeta', lambda x: x.value_counts().index[0]), sup=('sup', 'first')).reset_index()
    for k in ['Todos'] + sorted(set(ini.sup) - {'Sin cruce'}):
        I_ = ini if k == 'Todos' else ini[ini.sup == k]; M_ = main if k == 'Todos' else main[main.sup == k]; A_ = act if k == 'Todos' else act[act.sup == k]
        tec = M_.groupby(['Fecha', 'carpeta']).size(); vi = I_.groupby(['Fecha', 'carpeta']).size()
        va = A_.groupby(['Fecha', 'carpeta']).size(); vc = A_[A_.Estado == 'Completado'].groupby(['Fecha', 'carpeta']).size()
        for d in dias:
            for c, m in META.items():
                t = int(tec.get((d, c), 0)); i = int(vi.get((d, c), 0)); hf = d in con_fin
                if not (t or i or (hf and va.get((d, c), 0))): continue
                rows.append(dict(mes=d.strftime('%Y-%m'), dia=d.strftime('%Y-%m-%d'), supervisor=k, carpeta=c, tecnicos=t, meta=m, necesarias=t * m,
                                 inicio=i, fin=int(va.get((d, c), 0)) if hf else None, completadas=int(vc.get((d, c), 0)) if hf else None))
json.dump(rows, open(O + 'inicio_fin.json', 'w', encoding='utf-8'), ensure_ascii=False)
df = pd.DataFrame(rows); print('inicio_fin', len(df), 'filas')
if len(df): print(df[df.supervisor == 'Todos'].groupby('dia')[['tecnicos', 'necesarias', 'inicio', 'fin', 'completadas']].sum(min_count=1).to_string())
