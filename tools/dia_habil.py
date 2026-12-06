"""Días hábiles de las tareas programadas: lunes a sábado que no sean festivos en Colombia (tools/festivos_co.csv).

python3 -m tools.dia_habil [AAAA-MM-DD]  → JSON con:
  habil: si hoy se trabaja; anterior: el día hábil anterior (la corrida anterior);
  dias_pendientes: días desde la corrida anterior hasta ayer (lo que hay que cargar hoy, p. ej. el lunes: sábado y domingo);
  km_moto: kilometraje del preoperacional (36220 + 10 por cada día hábil desde el 4/12/2026).
"""
import datetime as dt
import json
import os
import sys

_F = os.path.join(os.path.dirname(__file__), 'festivos_co.csv')
FESTIVOS = {dt.date.fromisoformat(l.strip()) for l in open(_F) if l.strip()[:2] == '20'}


def es_habil(d):
    if d.year > max(FESTIVOS).year: raise ValueError(f'tools/festivos_co.csv no tiene los festivos de {d.year}')
    return d.weekday() < 6 and d not in FESTIVOS


def anterior(d):
    a = d - dt.timedelta(days=1)
    while not es_habil(a): a -= dt.timedelta(days=1)
    return a


def info(d):
    a = anterior(d)
    pend = [(a + dt.timedelta(days=i)).isoformat() for i in range((d - a).days)]
    km = 36220 + 10 * sum(es_habil(dt.date(2026, 12, 4) + dt.timedelta(days=i)) for i in range((d - dt.date(2026, 12, 4)).days + 1))
    return {'hoy': d.isoformat(), 'habil': es_habil(d), 'anterior': a.isoformat(), 'dias_pendientes': pend, 'km_moto': km}


if __name__ == '__main__':
    hoy = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date()
    print(json.dumps(info(hoy), ensure_ascii=False))
