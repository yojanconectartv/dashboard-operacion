"""Proyección de cierre, bono y sugerencias de intercambio de técnicos entre carpetas (mismo supervisor).

Uso: python3 -m tools.sugerencias <carpeta_entrada> <salida.json> <hoy YYYY-MM-DD> [<sugerencias_previas.json>]
La carpeta de entrada tiene: rend_tecnico_carpeta.json, asignacion.json (intermedios, con cédula),
metas.json, escala_bono.json y resumen.json. La salida es pública: solo nombres, nunca cédulas.
"""
import csv
import datetime as dt
import itertools
import json
import os
import sys
import pandas as pd
from tools.bono import bono_total, siguiente_escalon
from tools.comun import MESES

GANANCIA_MIN = 100000      # pesos de bono proyectado
HIST_MIN_DIAS = 5          # días en la carpeta para usar el historial propio
VENTANA_MESES = 3
TOLERANCIA = 0.10          # estabilidad: se mantiene la sugerencia previa si gana al menos el 90 % de la mejor
MIN_DIAS_TRANS = 3
FRANJA = {'rojo': 0, 'ambar': 1, 'verde': 2}
CALIDAD_SIN_DATO = 0.88    # ámbar: no suma ni resta


def festivos_co():
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'festivos_co.csv')
    return {dt.date.fromisoformat(r['fecha']) for r in csv.DictReader(open(f))}


def dias_habiles(desde, hasta, festivos):
    n, d = 0, desde
    while d <= hasta:
        n += d.weekday() < 6 and d not in festivos
        d += dt.timedelta(1)
    return n


def _dia_habil_n(mes_ini, n, festivos):
    d, k = mes_ini, 0
    while True:
        if d.weekday() < 6 and d not in festivos:
            k += 1
            if k == n:
                return d
        d += dt.timedelta(1)


def tasas(rend, asig, hoy):
    """Rendimiento esperado por (cedula, carpeta) para todos los técnicos asignados y todas las carpetas en juego."""
    ini = (pd.Timestamp(hoy.replace(day=1)) - pd.DateOffset(months=VENTANA_MESES - 1)).strftime('%Y-%m-%d')
    r = rend[(rend.dia >= ini) & (rend.dia <= hoy.isoformat())]
    # Solo cuentan como días de rendimiento los que tienen facturación en esa carpeta: hay días con actividades
    # registradas en una carpeta y facturadas en otra (p. ej. Instalaciones FTTH vs Brownfield).
    rv = r[r.valor > 0]
    por = rv.groupby(['cedula', 'carpeta']).agg(dias=('dia', 'nunique'), valor=('valor', 'sum'))
    pa = r[r.actividades > 0].groupby(['cedula', 'carpeta']).agg(dias_a=('dia', 'nunique'), act=('actividades', 'sum'), comp=('completadas', 'sum'))
    por = por.join(pa, how='left').fillna(0)
    car = r.groupby('carpeta').agg(valor=('valor', 'sum'), act=('actividades', 'sum'), comp=('completadas', 'sum'))
    dias_tc = rv.groupby(['carpeta', 'cedula']).dia.nunique().groupby('carpeta').sum()
    dias_ta = r[r.actividades > 0].groupby(['carpeta', 'cedula']).dia.nunique().groupby('carpeta').sum()
    tec = r.groupby('cedula').agg(act=('actividades', 'sum'), comp=('completadas', 'sum'))
    ef_glob = r.completadas.sum() / r.actividades.sum() if r.actividades.sum() else 1.0
    carpetas = sorted(set(asig.carpeta) | set(car.index))
    out = []
    for ced in asig.cedula.unique():
        ratio, sin_hist = 1.0, True
        if ced in tec.index and tec.at[ced, 'act'] > 0:
            ratio, sin_hist = (tec.at[ced, 'comp'] / tec.at[ced, 'act']) / ef_glob, False
        for c in carpetas:
            if (ced, c) in por.index and por.at[(ced, c), 'dias'] >= HIST_MIN_DIAS:
                p = por.loc[(ced, c)]
                da = dias_ta.get(c, 0)
                out.append(dict(cedula=ced, carpeta=c, valor_dia=p.valor / p.dias,
                                act_dia=p.act / p.dias_a if p.dias_a else (car.at[c, 'act'] / da if da else 0.0),
                                efect=p.comp / p.act if p.act else ef_glob, propio=True, sin_historial=False))
            else:
                dc, da = dias_tc.get(c, 0), dias_ta.get(c, 0)
                vd = car.at[c, 'valor'] / dc if dc else 0.0
                ad = car.at[c, 'act'] / da if da else 0.0
                ec = car.at[c, 'comp'] / car.at[c, 'act'] if c in car.index and car.at[c, 'act'] else ef_glob
                out.append(dict(cedula=ced, carpeta=c, valor_dia=vd * ratio, act_dia=ad, efect=min(1.0, ec * ratio),
                                propio=False, sin_historial=sin_hist))
    return pd.DataFrame(out, columns=['cedula', 'carpeta', 'valor_dia', 'act_dia', 'efect', 'propio', 'sin_historial'])


def _pesos(v):
    return '$ ' + f'{round(v):,}'.replace(',', '.')


class _Sup:
    """Estado de un supervisor: lo acumulado del mes y su equipo con sus carpetas."""

    def __init__(self, nombre, equipo, rend_mes, meta, calid, dt_, dr, dm, escala, tasa):
        self.nombre, self.meta, self.escala, self.tasa, self.dr = nombre, meta, escala, tasa, dr
        self.calid = calid
        self.prod_acum = float(rend_mes.valor.sum())
        self.act_acum, self.comp_acum = float(rend_mes.actividades.sum()), float(rend_mes.completadas.sum())
        self.prod_proy = self.prod_acum / dt_ * dm
        self.equipo = equipo   # {cedula: carpeta}

    def evaluar(self, equipo, delta_prod):
        act = sum(self.tasa[(c, k)]['act_dia'] for c, k in equipo.items())
        comp = sum(self.tasa[(c, k)]['act_dia'] * self.tasa[(c, k)]['efect'] for c, k in equipo.items())
        den = self.act_acum + self.dr * act
        efect = (self.comp_acum + self.dr * comp) / den if den else 0.0
        cumpl = (self.prod_proy + delta_prod) / self.meta
        b = bono_total(cumpl, efect, self.calid if self.calid is not None else CALIDAD_SIN_DATO, self.escala)
        return dict(cumpl=cumpl, efect=efect, bono=b)

    def delta(self, equipo):
        return self.dr * sum(self.tasa[(c, k)]['valor_dia'] - self.tasa[(c, self.equipo[c])]['valor_dia'] for c, k in equipo.items())


def _mejor_intercambio(s, equipo, base, nombres, excluir, preferido=None):
    cands = []
    for a, b in itertools.combinations(sorted(equipo), 2):
        if a in excluir or b in excluir or equipo[a] == equipo[b]:
            continue
        nuevo = dict(equipo); nuevo[a], nuevo[b] = equipo[b], equipo[a]
        dp = s.delta(nuevo)
        ev = s.evaluar(nuevo, dp)
        if ev['bono']['ppto'] < base['bono']['ppto'] or FRANJA[ev['bono']['franja_efectividad']] < FRANJA[base['bono']['franja_efectividad']]:
            continue
        gan = ev['bono']['total'] - base['bono']['total']
        sube = ev['bono']['ppto'] > base['bono']['ppto']
        if gan >= GANANCIA_MIN or sube:
            cands.append((gan, dp, a, b, nuevo, ev))
    if not cands:
        return None
    cands.sort(key=lambda x: (x[0], x[1]), reverse=True)
    mejor = cands[0]
    if preferido:
        for c in cands:
            if {nombres[c[2]], nombres[c[3]]} == preferido and c[0] >= (1 - TOLERANCIA) * mejor[0]:
                return c
    return mejor


def _razon(s, a, b, de_a, de_b, nombres):
    def una(c, desde, hacia):
        t1, t0 = s.tasa[(c, hacia)], s.tasa[(c, desde)]
        extra = ' (sin historial)' if t1['sin_historial'] else ('' if t1['propio'] else ' (estimado con el promedio de la carpeta)')
        return f"{nombres[c]} rinde {_pesos(t1['valor_dia'])}/día en {hacia}{extra} y {_pesos(t0['valor_dia'])}/día en {desde}"
    return una(a, de_a, de_b) + '. ' + una(b, de_b, de_a) + '.'


def generar(rend, asig, metas, resumen, escala, hoy, festivos, previas=None):
    hoy = dt.date.fromisoformat(hoy) if isinstance(hoy, str) else hoy
    rend = rend[rend.dia <= hoy.isoformat()]
    mes, mes_ini = hoy.strftime('%Y-%m'), hoy.replace(day=1)
    nom_mes = MESES[hoy.month - 1]
    res = dict(generado=dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).isoformat(timespec='minutes'),
               mes=mes, estado='ok', mensaje='', supervisores=[], avisos=[])
    mm = {m['supervisor']: m for m in metas if m['mes'] == mes}
    if not mm:
        res.update(estado='sin_metas', mensaje=f'Faltan las metas de {nom_mes}')
        return res
    dm = next(iter(mm.values()))['dias_habiles']
    # Corte: último día del mes con datos (la actualización corre en la mañana, antes de que haya datos de hoy).
    dias_mes = rend[rend.mes == mes].dia
    corte = min(hoy, dt.date.fromisoformat(dias_mes.max())) if len(dias_mes) else hoy
    dt_ = dias_habiles(mes_ini, corte, festivos)
    dr = max(0, dm - dt_)
    if dt_ < MIN_DIAS_TRANS:
        d3 = _dia_habil_n(mes_ini, MIN_DIAS_TRANS, festivos)
        res.update(estado='pronto', mensaje=f'Proyección disponible desde el {d3.day} de {nom_mes.lower()}')
        return res
    if dr == 0:
        res.update(estado='fin_de_mes', mensaje='Ya no quedan días hábiles en el mes')
    t = tasas(rend, asig, hoy)
    tasa = {(r.cedula, r.carpeta): r._asdict() for r in t.itertuples(index=False)}
    nombres = dict(zip(asig.cedula, asig.tecnico))
    cal = {(r['mes'], r['supervisor']): r.get('calidad') for r in resumen}
    prev = {p['supervisor']: p for p in (previas or {}).get('supervisores', [])}
    rmes = rend[rend.mes == mes]
    for nombre in sorted(asig.supervisor.unique()):
        if nombre not in mm:
            res['supervisores'].append(dict(supervisor=nombre, situacion=None, intercambios=[], mensaje=f'Faltan las metas de {nom_mes}'))
            continue
        eq = asig[asig.supervisor == nombre]
        s = _Sup(nombre, dict(zip(eq.cedula, eq.carpeta)), rmes[rmes.supervisor == nombre], mm[nombre]['meta'],
                 cal.get((mes, nombre)), dt_, dr, dm, escala, tasa)
        base = s.evaluar(s.equipo, 0.0)
        sig = siguiente_escalon(base['cumpl'], escala)
        sit = dict(prod_acum=round(s.prod_acum), prod_proy=round(s.prod_proy), meta=round(s.meta), cumpl_proy=base['cumpl'],
                   efect_proy=base['efect'], calid=s.calid, bono=base['bono'], siguiente=sig,
                   falta_pesos=round(sig['desde'] * s.meta - s.prod_proy) if sig else 0, dias_trans=dt_, dias_rest=dr)
        inter, equipo, ref, movidos = [], dict(s.equipo), base, set()
        pp = prev.get(nombre, {}).get('intercambios', [])
        preferidos = [{x['a'], x['b']} for x in pp]
        while dr > 0 and len(inter) < 2:
            m = _mejor_intercambio(s, equipo, ref, nombres, movidos, preferidos[len(inter)] if len(inter) < len(preferidos) else None)
            if not m or (inter and m[5]['bono']['ppto'] <= ref['bono']['ppto']):
                break
            gan, dp, a, b, nuevo, ev = m
            inter.append(dict(a=nombres[a], de_a=equipo[a], b=nombres[b], de_b=equipo[b], delta_prod=round(dp, 2),
                              cumpl=ev['cumpl'], efect=ev['efect'], bono=ev['bono'], ganancia=gan,
                              razon=_razon(s, a, b, equipo[a], equipo[b], nombres)))
            movidos |= {a, b}
            equipo, ref = nuevo, ev
        msg = 'Intercambio sugerido' if inter else ('Ya no quedan días hábiles en el mes' if dr == 0 else 'No hace falta mover a nadie')
        res['supervisores'].append(dict(supervisor=nombre, situacion=sit, intercambios=inter, mensaje=msg))
    return res


def main(entrada, salida, hoy, previa=None):
    j = lambda n: json.load(open(os.path.join(entrada, n), encoding='utf-8'))
    asig = j('asignacion.json')
    prev = json.load(open(previa, encoding='utf-8')) if previa and os.path.exists(previa) else None
    r = generar(pd.DataFrame(j('rend_tecnico_carpeta.json')), pd.DataFrame(asig['asignacion']), j('metas.json'),
                j('resumen.json'), j('escala_bono.json'), hoy, festivos_co(), prev)
    r['avisos'] = asig.get('avisos', [])
    json.dump(r, open(salida, 'w', encoding='utf-8'), ensure_ascii=False)
    print(r['estado'], r['mensaje'])
    for s in r['supervisores']:
        x = s['situacion']
        print(s['supervisor'], '-', s['mensaje'], '' if not x else f"{x['cumpl_proy']:.1%} bono {x['bono']['total']:,}",
              *[f"\n   {i['a']} ({i['de_a']}) <-> {i['b']} ({i['de_b']}): +{i['delta_prod']:,.0f}, {i['cumpl']:.1%}, bono {i['bono']['total']:,}"
                for i in s['intercambios']])


if __name__ == '__main__':
    main(*sys.argv[1:5])
