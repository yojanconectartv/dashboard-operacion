import sys, unicodedata, difflib, datetime
import pandas as pd
# Uso: python3 -I prep.py <carpeta_salida> <excel1> [<excel2> ...]
O = sys.argv[1].rstrip('/') + '/'
files = sys.argv[2:]
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
# Supervisores incluidos: palabras que identifican a cada uno (sirve para "DARWIN SUAREZ" y "DARWIN ARMANDO SUAREZ SILVA").
SUPERV = [('Darwin Suárez', {'DARWIN', 'SUAREZ'}), ('Jeisson Rivas', {'JEISSON', 'RIVAS'}), ('William Reina', {'WILLIAM', 'REINA'}),
          ('Edwar Lozano', {'EDWAR', 'LOZANO'}), ('Alexander Pedraza', {'ALEXANDER', 'PEDRAZA'}), ('Juan Pablo Forero', {'JUAN', 'PABLO', 'FORERO'}),
          ('Oscar Pedrozo', {'OSCAR', 'PEDROZO'})]
# Supervisores que cuentan solo desde un mes (antes se excluyen, para no cambiar los meses ya cerrados).
DESDE = {'Oscar Pedrozo': '2026-12'}

def toks(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().upper()
    return set(x.replace('?', '').split())
def sup_of(x):
    t = toks(x)
    for name, key in SUPERV:
        if key <= t: return name
    return None
def to_dt(v):
    if isinstance(v, (pd.Timestamp, datetime.datetime)): return pd.Timestamp(v)
    if isinstance(v, datetime.date): return pd.Timestamp(v)
    return pd.NaT
def fix_dates(col):
    # Algunas fechas vienen con día y mes invertidos (1 de noviembre guardado como 11 de enero).
    # Las filas van en orden; si una fecha retrocede más de 7 días y al invertirla encaja, se invierte.
    out, last = [], None
    for v in col:
        d = to_dt(v)
        if pd.isna(d): out.append(d); continue
        if last is not None and d < last - pd.Timedelta(days=7) and d.day <= 12:
            try:
                alt = d.replace(month=d.day, day=d.month)
                if alt >= last - pd.Timedelta(days=7): d = alt
            except ValueError: pass
        out.append(d); last = d if last is None or d > last else last
    return pd.Series(out, index=col.index)

A, C, S, P = [], [], [], []
for f in files:
    try:
        pr = pd.read_excel(f, 'Presupuesto'); pr['FECHA'] = fix_dates(pr.FECHA); P.append(pr)
    except ValueError: pass
    a = pd.read_excel(f, 'Actividades'); a['Fecha'] = fix_dates(a.Fecha); A.append(a)
    c = pd.read_excel(f, 'Calidad'); c['Fecha'] = c.Fecha.map(to_dt); C.append(c)
    s = pd.read_excel(f, 'Supervisiones'); s['Fecha'] = s.Fecha.map(to_dt); S.append(s)
# Las pestañas vacías (un mes que apenas empieza) no se suman: mezclarían tipos y dañarían las fechas.
lleno = lambda L: [x for x in L if len(x)] or L[:1]
A, C, S, P = lleno(A), lleno(C), lleno(S), [x for x in P if len(x)]
a = pd.concat(A).drop_duplicates(subset=['Orden', 'Fecha', 'Tecnico', 'Actividad', 'Estado'])
c = pd.concat(C).drop_duplicates(subset=['Cuenta', 'Orden hoy', 'Fecha', 'Técnico garantía'])
s = pd.concat(S).drop_duplicates(subset=['Orden', 'Fecha', 'Nombre', 'Inicio'])
# Presupuesto: valor de cada línea = Precio x CANTIDAD_ACTIVIDAD
if P:
    pr = pd.concat(P).drop_duplicates(subset=['IDORDEN_DE_TRABAJO', 'CODIGO', 'FECHA', 'NOMBRE'])
    pr = pr[pr.FECHA.notna()].copy()
    pr['sup'] = pr.Supervisor.map(sup_of)
    pr = pr[pr.sup.notna() & ~pr.CARPETA.astype(str).str.contains('pymes', case=False)].copy()
    pr['valor'] = pd.to_numeric(pr.Precio, errors='coerce').fillna(0) * pd.to_numeric(pr.CANTIDAD_ACTIVIDAD, errors='coerce').fillna(1)
    pr['mes'] = pr.FECHA.dt.strftime('%Y-%m')
else:
    pr = pd.DataFrame(columns=['sup', 'valor', 'mes', 'NOMBRE', 'CARPETA', 'IDORDEN_DE_TRABAJO'])

a = a[a.Tecnico.notna() & a.Estado.notna() & a.Fecha.notna()].copy()
a['Supervisor'] = a.Supervisor.map(sup_of)
pym = a.Actividad.astype(str).str.contains('pymes', case=False) | a['Subtipo Actividad'].astype(str).str.contains('pymes', case=False)
print('Actividades Pymes quitadas:', int(pym.sum())); a = a[~pym & a.Supervisor.notna()].copy()
c['Supervisor'] = c.Supervisor.map(sup_of)
n = len(c); c = c[c.Supervisor.notna() & c.Fecha.notna()].copy(); print('Garantías quitadas (Dilmer / sin supervisor / sin fecha):', n - len(c))
s['Sup'] = s.Nombre.map(sup_of)
ps = (s.Tipo.astype(str) == 'Pymes') | s['Aptitud laboral'].astype(str).str.contains('Pymes')
s = s[~ps & s.Sup.notna() & s.Fecha.notna()].copy()
for d in (a, c, s): d['Fecha'] = pd.to_datetime(d.Fecha); d['mes'] = d.Fecha.dt.strftime('%Y-%m')
def vigentes(df, col):
    ok = pd.Series([m >= DESDE.get(x, '') for x, m in zip(df[col], df.mes)], index=df.index, dtype=bool)
    return df.loc[ok].copy()
a, c, s, pr = vigentes(a, 'Supervisor'), vigentes(c, 'Supervisor'), vigentes(s, 'Sup'), vigentes(pr, 'sup')

def norm(x): return ' '.join(sorted(toks(x)))
tn = {norm(t): t for t in a.Tecnico.unique()}
def match(nm):
    k = norm(nm)
    if k in tn: return tn[k]
    m = difflib.get_close_matches(k, tn.keys(), n=1, cutoff=0.85)
    return tn[m[0]] if m else None
c['Tec'] = c['Técnico garantía'].map(match)
def title(x): return ' '.join(w.capitalize() for w in str(x).split())
def nice(x): return ' '.join(str(x).split()).capitalize().replace('ftth', 'FTTH').replace('fwa', 'FWA').replace('Postventas', 'Post venta')

a['comp'] = (a.Estado == 'Completado').astype(int)
s['ord'] = s.Orden.astype(str).str.split('_').str[0]
om = a.assign(ord=a.Orden.astype(str)).drop_duplicates('ord').set_index('ord').Tecnico
s['Tec'] = s.ord.map(om)
s['dia'] = s.Fecha.dt.strftime('%Y-%m-%d'); s['tipo'] = s.Subtipo.map(nice)

RES, TEC, CAR, DD, ST, FT, FC, CT, FCT = [], [], [], [], [], [], [], [], []
for mes in sorted(a.mes.unique()):
    am, cm, sm = a[a.mes == mes], c[c.mes == mes], s[s.mes == mes]
    ts = am.groupby('Tecnico').Supervisor.agg(lambda x: x.value_counts().index[0])
    g = am.groupby('Tecnico').agg(total=('comp', 'size'), completadas=('comp', 'sum'))
    for col, est in [('no_completadas', 'No completado'), ('suspendidas', 'Suspendido')]:
        g[col] = am[am.Estado == est].groupby('Tecnico').size().reindex(g.index).fillna(0).astype(int)
    g['garantias'] = cm.groupby('Tec').size().reindex(g.index).fillna(0).astype(int)
    g['supervisado'] = sm.groupby('Tec').size().reindex(g.index).fillna(0).astype(int)
    g['supervisor'] = ts
    g['efectividad'] = (g.completadas / g.total).round(4)
    g['calidad'] = (1 - g.garantias / g.completadas.where(g.completadas > 0)).fillna(0).clip(lower=0).round(4)
    g = g.reset_index().rename(columns={'Tecnico': 'tecnico'}); g['tecnico'] = g.tecnico.map(title)
    g = g.drop_duplicates('tecnico'); g['mes'] = mes
    tec = g[['mes', 'supervisor', 'tecnico', 'total', 'completadas', 'no_completadas', 'suspendidas', 'efectividad', 'garantias', 'calidad', 'supervisado']]
    TEC.append(tec)
    def carp(df, sup):
        r = df.assign(carpeta=df.Actividad.map(nice)).groupby('carpeta').agg(total=('comp', 'size'), completadas=('comp', 'sum')).reset_index()
        r['efectividad'] = (r.completadas / r.total).round(4); r['supervisor'] = sup; r['mes'] = mes; return r
    CAR.append(pd.concat([carp(am, 'Todos')] + [carp(d, k) for k, d in am.groupby('Supervisor')])[['mes', 'supervisor', 'carpeta', 'total', 'completadas', 'efectividad']])
    ct = am.assign(carpeta=am.Actividad.map(nice)).groupby(['carpeta', 'Tecnico']).agg(total=('comp', 'size'), completadas=('comp', 'sum'), supervisor=('Supervisor', lambda x: x.value_counts().index[0])).reset_index()
    ct['efectividad'] = (ct.completadas / ct.total).round(4); ct['tecnico'] = ct.Tecnico.map(title); ct['mes'] = mes
    CT.append(ct[['mes', 'carpeta', 'supervisor', 'tecnico', 'total', 'completadas', 'efectividad']])
    pm = pr[pr.mes == mes].assign(tecnico=lambda x: x.NOMBRE.map(title))
    if len(pm):
        ft = pm.groupby(['tecnico', 'sup']).agg(ordenes=('IDORDEN_DE_TRABAJO', 'nunique'), valor=('valor', 'sum')).reset_index().rename(columns={'sup': 'supervisor'})
        ft = ft.sort_values('valor', ascending=False).drop_duplicates('tecnico'); ft['mes'] = mes; ft['valor'] = ft.valor.round().astype(int)
        FT.append(ft[['mes', 'supervisor', 'tecnico', 'ordenes', 'valor']])
        fc = pd.concat([pm.assign(sup='Todos'), pm]).groupby(['sup', 'CARPETA']).agg(ordenes=('IDORDEN_DE_TRABAJO', 'nunique'), valor=('valor', 'sum')).reset_index().rename(columns={'sup': 'supervisor', 'CARPETA': 'carpeta'})
        fc['mes'] = mes; fc['valor'] = fc.valor.round().astype(int); FC.append(fc[['mes', 'supervisor', 'carpeta', 'ordenes', 'valor']])
        fct = pm.groupby(['CARPETA', 'tecnico']).agg(ordenes=('IDORDEN_DE_TRABAJO', 'nunique'), valor=('valor', 'sum'), supervisor=('sup', lambda x: x.value_counts().index[0])).reset_index().rename(columns={'CARPETA': 'carpeta'})
        fct['mes'] = mes; fct['valor'] = fct.valor.round().astype(int); FCT.append(fct[['mes', 'carpeta', 'supervisor', 'tecnico', 'ordenes', 'valor']])
    dias_trab = int(pm.FECHA[pm.FECHA.dt.weekday < 6].dt.normalize().nunique()) if len(pm) else 0
    d0, d1 = am.Fecha.min(), am.Fecha.max()
    periodo = f'{d0.day} al {d1.day} de {MESES[d1.month - 1]} de {d1.year}'
    for k in ['Todos'] + sorted(am.Supervisor.unique()):
        A_ = am if k == 'Todos' else am[am.Supervisor == k]; C_ = cm if k == 'Todos' else cm[cm.Supervisor == k]
        S_ = sm if k == 'Todos' else sm[sm.Sup == k]; T_ = tec if k == 'Todos' else tec[tec.supervisor == k]
        comp = int(A_.comp.sum()); rs = int((S_['Reincidencias Garantia'].fillna(0) > 0).sum())
        P_ = pm if k == 'Todos' else pm[pm.sup == k]; fv = int(round(P_.valor.sum())); nt = P_.tecnico.nunique()
        RES.append(dict(mes=mes, supervisor=k, tecnicos=int(len(T_)), actividades=int(len(A_)), completadas=comp,
                        efectividad=round(float(A_.comp.mean()), 4) if len(A_) else 0, garantias=int(len(C_)),
                        calidad=round(1 - len(C_) / comp, 4) if comp else 0, supervisiones=int(len(S_)),
                        tecnicos_supervisados=int((T_.supervisado > 0).sum()), cobertura=round(float((T_.supervisado > 0).mean()), 4) if len(T_) else 0,
                        sup_con_garantia=rs, reinc_total=int(len(C_)), pct_reinc_supervisadas=round(rs / len(C_), 4) if len(C_) else 0,
                        facturado=fv, ordenes_facturadas=int(P_.IDORDEN_DE_TRABAJO.nunique()), tecnicos_facturados=int(nt), prom_tec=int(round(fv / nt)) if nt else 0, dias_facturados=dias_trab,
                        mes_nombre=f'{MESES[d1.month - 1].capitalize()} {d1.year}', periodo=periodo, hasta=d1.strftime('%Y-%m-%d')))
    am = am.assign(dia=am.Fecha.dt.strftime('%Y-%m-%d'))
    am = am.assign(nocomp=(am.Estado == 'No completado').astype(int))
    dd = pd.concat([am.assign(supervisor='Todos'), am.rename(columns={'Supervisor': 'supervisor'})]).groupby(['supervisor', 'dia']).agg(total=('comp', 'size'), completadas=('comp', 'sum'), no_completadas=('nocomp', 'sum')).reset_index()
    dd['efectividad'] = (dd.completadas / dd.total).round(4); dd['mes'] = mes
    # Dinero facturado de cada día (pestaña Presupuesto, por fecha de la orden); 0 si ese día aún no está facturado.
    if len(pm):
        pv = pd.concat([pm.assign(sup='Todos'), pm]).assign(dia=lambda x: x.FECHA.dt.strftime('%Y-%m-%d')).groupby(['sup', 'dia']).valor.sum()
        dd['valor'] = [int(round(pv.get((k, d), 0))) for k, d in zip(dd.supervisor, dd.dia)]
        # días con facturación pero sin actividades cargadas (p. ej. un día que no se alimentó): igual cuentan en dinero
        ya = set(zip(dd.supervisor, dd.dia))
        extra = [dict(supervisor=k, dia=d, total=0, completadas=0, no_completadas=0, efectividad=0.0, mes=mes, valor=int(round(v)))
                 for (k, d), v in pv.items() if (k, d) not in ya and d[:7] == mes and v]
        if extra: dd = pd.concat([dd, pd.DataFrame(extra)], ignore_index=True)
    else:
        dd['valor'] = 0
    DD.append(dd[['mes', 'supervisor', 'dia', 'total', 'completadas', 'no_completadas', 'efectividad', 'valor']])
    st = pd.concat([sm.assign(Sup='Todos'), sm]).groupby(['Sup', 'tipo']).size().reset_index(name='supervisiones').rename(columns={'Sup': 'supervisor'})
    st['mes'] = mes; ST.append(st[['mes', 'supervisor', 'tipo', 'supervisiones']])

ftec = pd.concat(FT) if FT else pd.DataFrame(columns=['mes', 'supervisor', 'tecnico', 'ordenes', 'valor'])
fcar = pd.concat(FC) if FC else pd.DataFrame(columns=['mes', 'supervisor', 'carpeta', 'ordenes', 'valor'])
ctec = pd.concat(CT)
fctec = pd.concat(FCT) if FCT else pd.DataFrame(columns=['mes', 'carpeta', 'supervisor', 'tecnico', 'ordenes', 'valor'])
res = pd.DataFrame(RES); tec = pd.concat(TEC); car = pd.concat(CAR); dd = pd.concat(DD); st = pd.concat(ST)
s = s[s.mes.isin(res.mes)].sort_values(['Fecha', 'Inicio'], key=lambda x: x.astype(str))
s['tecnico_supervisado'] = s.Tec.map(lambda x: title(x) if isinstance(x, str) else 'Sin cruce')
sd = s.rename(columns={'Sup': 'supervisor', 'Orden': 'orden', 'Ciudad': 'ciudad', 'Reincidencias Garantia': 'reinc_garantia'})
sd['id'] = range(1, len(sd) + 1)
sd['reinc_garantia'] = sd.reinc_garantia.fillna(0).astype(int)
sd = sd[['id', 'mes', 'supervisor', 'dia', 'tipo', 'orden', 'tecnico_supervisado', 'reinc_garantia', 'ciudad']]

for name, df in [('resumen', res), ('tecnicos', tec), ('carpetas', car), ('diario', dd), ('supervisiones', sd), ('sup_tipo', st), ('fact_tecnicos', ftec), ('fact_carpetas', fcar), ('carpeta_tecnicos', ctec), ('fact_carpeta_tecnicos', fctec)]:
    df.to_json(O + name + '.json', orient='records', force_ascii=False); print(name, len(df), 'filas')
print(res[['mes', 'supervisor', 'periodo', 'actividades', 'efectividad', 'calidad', 'supervisiones', 'sup_con_garantia', 'facturado']].to_string(index=False))
