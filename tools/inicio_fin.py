import sys, os, unicodedata, difflib, json
import pandas as pd
# Uso: python3 -I inicio_fin.py <carpeta_salida> <excel1> [<excel2> ...]
# Compara la pestaña Inicio (visitas asignadas al empezar el día) con la pestaña Actividades (fin del día)
# por día, carpeta y supervisor, frente a las visitas necesarias (técnicos logueados x meta diaria por técnico).
# Cada técnico cuenta en la carpeta fija que le asigna tools/grupo_carpetas.csv (el grupo de técnicos).
# Un técnico está "logueado" un día si tiene al menos una visita ese día en Inicio o en Actividades.
O = sys.argv[1].rstrip('/') + '/'
files = sys.argv[2:]
GRUPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grupo_carpetas.csv')
# Días en que un técnico del grupo no se cuenta (no trabajó aunque tenga visitas en el Excel)
EXCLUIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'excluir_dias.csv')
META = {'Mantenimiento y posventas FTTH': 5, 'Arreglos': 5, 'Instalaciones': 4, 'Instalaciones FTTH': 3,
        'Post venta': 5, 'Brownfield': 3, 'Desconexiones': 25}
# Nombre de la carpeta en el listado del grupo -> nombre en el dashboard
GCARP = {'BROWNFIELD': 'Brownfield', 'INSTALACIONES FTTH': 'Instalaciones FTTH', 'ARREGLOS HFC': 'Arreglos', 'DESCONEXIONES': 'Desconexiones',
         'INSTALACIONES HFC': 'Instalaciones', 'ARREGLOS - POSVENTA FTTH': 'Mantenimiento y posventas FTTH', 'POSVENTAS': 'Post venta'}
SUPERV = [('Darwin Suárez', {'DARWIN', 'SUAREZ'}), ('Jeisson Rivas', {'JEISSON', 'RIVAS'}), ('William Reina', {'WILLIAM', 'REINA'}),
          ('Edwar Lozano', {'EDWAR', 'LOZANO'}), ('Alexander Pedraza', {'ALEXANDER', 'PEDRAZA'}), ('Juan Pablo Forero', {'JUAN', 'PABLO', 'FORERO'})]

def toks(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().upper()
    return set(x.replace('?', '').replace('.', ' ').split())
def sup_of(x):
    t = toks(x)
    for name, key in SUPERV:
        if key <= t: return name
    return None
def norm(x): return ' '.join(sorted(toks(x)))
def title(x): return ' '.join(w.capitalize() for w in str(x).split())

g = pd.read_csv(GRUPO, sep=';', dtype=str)
g['carpeta'] = g.CARPETA.map(lambda x: GCARP.get(' '.join(str(x).upper().split())))
assert g.carpeta.notna().all(), 'Carpeta desconocida en grupo_carpetas.csv: ' + str(g[g.carpeta.isna()].CARPETA.tolist())
g['ced'] = ['g%d' % i for i in range(len(g))]   # identificador interno de cada técnico del grupo (el archivo no lleva cédulas: el sitio es público)
gcarp = dict(zip(g.ced, g.carpeta)); gname = dict(zip(g.ced, g.NOMBRE))
gtok = {c: toks(n) for c, n in gname.items()}; gkey = {norm(n): c for c, n in gname.items()}
def ced_of(n):
    k = norm(n)
    if k in gkey: return gkey[k]
    m = difflib.get_close_matches(k, gkey.keys(), n=1, cutoff=0.85)
    if m: return gkey[m[0]]
    t = toks(n)   # nombre incompleto en una de las dos fuentes
    hit = [c for c, gt in gtok.items() if gt <= t or t <= gt]
    return hit[0] if len(hit) == 1 else None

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
    act = act[act.Tecnico.notna() & act.Estado.notna() & act.Fecha.notna()].copy()
    act['ced'] = act.Tecnico.map(ced_of)
    # supervisor de cada técnico: el más frecuente en Actividades
    act['sup_raw'] = act.Supervisor.map(lambda x: sup_of(x) or ('__otro__' if pd.notna(x) else None))
    csup = act[act.sup_raw.notna()].groupby('ced').sup_raw.agg(lambda x: x.value_counts().index[0]).to_dict()

    ini = ini[ini.Fecha.notna() & ini.Nombre.notna()].copy()
    ini = ini[~ini.Nombre.astype(str).str.upper().str.contains('CONECTAR')]   # bolsa de órdenes sin técnico, no es un técnico
    ini['ced'] = ini.Nombre.map(ced_of)
    fuera = sorted(set(ini[ini.ced.isna()].Nombre.map(title)) | set(act[act.ced.isna() & act.Fecha.isin(ini.Fecha.unique())].Tecnico.map(title)))
    print('Técnicos con visitas que no están en el grupo (no se cuentan):', fuera)
    ini = ini[ini.ced.notna()].copy(); act = act[act.ced.notna()].copy()
    # nombre a mostrar: el más completo entre Inicio, Actividades y el grupo (algunos vienen sin tildes ni eñes)
    cand = pd.concat([ini[['ced', 'Nombre']].rename(columns={'Nombre': 'n'}), act[['ced', 'Tecnico']].rename(columns={'Tecnico': 'n'})])
    cand = cand.assign(n=cand.n.astype(str).str.split().str.join(' ')).drop_duplicates()
    best = cand.groupby('ced').n.agg(lambda x: max(x, key=lambda v: (sum(ch.isalpha() for ch in v), -v.count('?')))).to_dict()
    for d in (ini, act):
        d['carpeta'] = d.ced.map(gcarp); d['sup'] = d.ced.map(csup).fillna('Sin cruce')
        d['tec'] = d.ced.map(lambda c: title(best.get(c, gname[c])))
    ini = ini[ini.sup != '__otro__']; act = act[act.sup != '__otro__']   # sin Dilmer ni otros supervisores no incluidos
    if os.path.exists(EXCLUIR):
        ex = pd.read_csv(EXCLUIR, sep=';', dtype=str)
        ex = {(pd.Timestamp(d), ced_of(n)) for d, n in zip(ex.DIA, ex.NOMBRE)}
        for c in {c for _, c in ex if c is None}: print('Excluir: técnico no encontrado en el grupo')
        keep = lambda d: [(f, c) not in ex for f, c in zip(d.Fecha, d.ced)]
        ini = ini[keep(ini)]; act = act[keep(act)]
        print('Excluidos:', sorted((f.strftime('%Y-%m-%d'), gname[c]) for f, c in ex if c))
    dias = sorted(ini.Fecha.unique()); act = act[act.Fecha.isin(dias)]
    con_fin = set(act.Fecha.unique())
    print('Del grupo sin visitas en estos días:', sorted(gname[c] for c in set(gname) - set(ini.ced) - set(act.ced)))
    for k in ['Todos'] + sorted(set(ini.sup) | set(act.sup) - {'Sin cruce'}):
        I_ = ini if k == 'Todos' else ini[ini.sup == k]; A_ = act if k == 'Todos' else act[act.sup == k]
        vi = I_.groupby(['Fecha', 'carpeta', 'tec']).size()
        va = A_.groupby(['Fecha', 'carpeta', 'tec']).size(); vc = A_[A_.Estado == 'Completado'].groupby(['Fecha', 'carpeta', 'tec']).size()
        for d in dias:
            hf = d in con_fin
            for c, m in META.items():
                names = sorted(set(I_[(I_.Fecha == d) & (I_.carpeta == c)].tec) | (set(A_[(A_.Fecha == d) & (A_.carpeta == c)].tec) if hf else set()))
                if not names: continue
                tl = [dict(n=n, i=int(vi.get((d, c, n), 0)), f=int(va.get((d, c, n), 0)) if hf else None,
                           c=int(vc.get((d, c, n), 0)) if hf else None) for n in names]
                t = len(tl)
                rows.append(dict(mes=d.strftime('%Y-%m'), dia=d.strftime('%Y-%m-%d'), supervisor=k, carpeta=c, tecnicos=t, meta=m, necesarias=t * m,
                                 inicio=sum(x['i'] for x in tl), fin=sum(x['f'] for x in tl) if hf else None,
                                 completadas=sum(x['c'] for x in tl) if hf else None, tec=tl))
json.dump(rows, open(O + 'inicio_fin.json', 'w', encoding='utf-8'), ensure_ascii=False)
df = pd.DataFrame(rows); print('inicio_fin', len(df), 'filas')
if len(df):
    t = df[df.supervisor == 'Todos']
    print(t.pivot_table(index='carpeta', columns='dia', values='tecnicos', aggfunc='sum').to_string())
    print(t.groupby('dia')[['tecnicos', 'necesarias', 'inicio', 'fin', 'completadas']].sum(min_count=1).to_string())
