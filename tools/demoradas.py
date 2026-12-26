"""Móviles demoradas en evento iniciado: actividades de OFS en estado "Iniciado" que llevan más del límite de su tipo.

python3 -m tools.demoradas <ofs_actividades.tsv> <AAAA-MM-DD> <HH:MM> <Seguimiento Operacion Mes.xlsx> <salida demoradas.json> [--simular]
--simular: para un día pasado, toma como "iniciadas" las que empezaron antes del corte y terminaron después.
El supervisor de cada técnico sale de la hoja Actividades del Excel del mes (su último registro). Sin cédulas.
"""
import datetime as dt
import json
import sys

from tools.cruce_razones import _nombre

# Límite en minutos por tipo de actividad (Yojan, 26/12/2026): toda instalación (HFC, FTTH o Brownfield/migración) 2 h 30;
# todo mantenimiento o postventa (incluye Arreglos HFC) 1 h 30. El resto, cerca del 80 % de lo que tardan las completadas en diciembre.
LIMITES = {'INSTALACIONES FTTH': 150, 'Instalaciones': 150, 'MIGRACION FTTH': 150,
           'MANTENIMIENTO FTTH': 90, 'Arreglos': 90, 'POSTVENTA FTTH': 90, 'Post Venta': 90,
           'Traslados': 180, 'TRASLADO FTTH': 120, 'Desconexiones': 30, 'Actividades de Almacen': 60, 'Almuerzo': 75,
           'Capacitacion': 120}
LIMITE_OTROS = 120
BOLSA = {'IBAGUE CONECTAR'}


def _hora(s):
    s = (s or '').strip()
    if not s: return None
    for f in ('%I:%M %p', '%H:%M'):
        try: return dt.datetime.strptime(s, f)
        except ValueError: pass
    return None


def calcular(filas, fecha, corte, mapa, simular=False):
    c = _hora(corte)
    vivas = []
    for x in filas:
        if x.get('Recurso', '').strip().upper() in BOLSA: continue
        ini, fin = _hora(x.get('Inicio')), _hora(x.get('Fin'))
        if not ini or ini > c: continue
        if simular:
            if fin and fin <= c: continue
        elif not x.get('Estado', '').strip().lower().startswith(('iniciad', 'started')):
            continue
        vivas.append((x, ini))
    dem = []
    for x, ini in vivas:
        tipo = x.get('Tipo de Actividad', '').strip()
        lim = LIMITES.get(tipo, LIMITE_OTROS)
        mins = int((c - ini).total_seconds() // 60)
        if mins > lim:
            tec = x['Recurso'].strip()
            dem.append({'tecnico': tec, 'supervisor': mapa.get(tec.upper(), 'Sin supervisor'), 'tipo': tipo,
                        'orden': (x.get('Orden de trabajo') or '').strip(), 'inicio': ini.strftime('%H:%M'),
                        'minutos': mins, 'limite': lim, 'exceso': mins - lim})
    dem.sort(key=lambda d: -d['exceso'])
    return {'fecha': fecha, 'corte': c.strftime('%H:%M'), 'iniciadas': len(vivas), 'demoradas': dem}


def mapa_supervisores(excel):
    import pandas as pd
    a = pd.read_excel(excel, 'Actividades', usecols=['Tecnico', 'Supervisor', 'Fecha']).dropna(subset=['Tecnico', 'Supervisor'])
    a = a.sort_values('Fecha')
    return {str(t).strip().upper(): _nombre(s) for t, s in zip(a.Tecnico, a.Supervisor)}


if __name__ == '__main__':
    import csv
    tsv, fecha, corte, excel, salida = sys.argv[1:6]
    filas = list(csv.DictReader(open(tsv, encoding='utf-8-sig'), delimiter='\t'))
    r = calcular(filas, fecha, corte, mapa_supervisores(excel), simular='--simular' in sys.argv)
    json.dump(r, open(salida, 'w', encoding='utf-8'), ensure_ascii=False)
    print(json.dumps({'iniciadas': r['iniciadas'], 'demoradas': len(r['demoradas'])}))
