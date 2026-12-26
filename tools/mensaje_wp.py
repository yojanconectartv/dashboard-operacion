"""Mensaje diario de WhatsApp al grupo I+M IBAGUE con la efectividad del día anterior por supervisor.

python3 -m tools.mensaje_wp data/diario.json [AAAA-MM-DD] → JSON {enviar, motivo, dia, texto}
Sale solo si hoy y ayer son días hábiles (no sale el lunes ni el día después de un festivo).
El dinero del día va solo cuando ya está facturado; si no, solo los indicadores.
"""
import datetime as dt
import json
import sys

from tools.dia_habil import es_habil

MESES = 'Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre'.split()
DIAS = 'lunes martes miércoles jueves viernes sábado domingo'.split()
CORTO = {'Edwar Lozano': 'Edwar', 'Alexander Pedraza': 'Pedraza', 'William Reina': 'Reina',
         'Darwin Suárez': 'Darwin', 'Oscar Pedrozo': 'Pedrozo', 'Juan Pablo Forero': 'Forero'}
META = 0.80


def _pct(v): return f'{v * 100:.1f}'.replace('.', ',') + ' %'
def _m(v): return '$' + f'{v / 1e6:.1f}'.replace('.', ',') + ' M'
def _icono(v): return '🟢' if v >= META else '🟡' if v >= 0.75 else '🔴'


def _linea(r):
    t, ok = r['total'], r['completadas']
    return f"{t} visitas · {ok} OK · {t - ok} razonadas"


def armar(diario, hoy, habil=es_habil):
    h = dt.date.fromisoformat(hoy)
    ayer = h - dt.timedelta(days=1)
    res = {'enviar': False, 'dia': ayer.isoformat(), 'texto': ''}
    if not (habil(h) and habil(ayer)):
        res['motivo'] = 'hoy no se envía (domingo, festivo o el día después de uno sin operación)'
        return res
    filas = [r for r in diario if r['dia'] == ayer.isoformat()]
    sups = sorted((r for r in filas if r['supervisor'] != 'Todos' and r['total']), key=lambda r: -r['efectividad'])
    if not sups:
        res['motivo'] = f'sin datos del {ayer:%d/%m} en el tablero'
        return res
    tot = next((r for r in filas if r['supervisor'] == 'Todos'), None) or {
        'total': sum(r['total'] for r in sups), 'completadas': sum(r['completadas'] for r in sups)}
    ef_tot = tot['completadas'] / tot['total']
    L = [f'📊 *Resumen operación I+M Ibagué · {MESES[ayer.month - 1]}*',
         f'*Resultado del {DIAS[ayer.weekday()]} {ayer:%d/%m}* (meta {META * 100:.0f} %)', '']
    for r in sups:
        L += [f"{_icono(r['efectividad'])} *{r['supervisor']}* — {_pct(r['efectividad'])}", _linea(r), '']
    L.append(f"*Total operación: {_pct(ef_tot)}* · {_linea(tot)}")
    din = sorted(((r['supervisor'], r.get('valor', 0) or 0) for r in filas if r['supervisor'] != 'Todos'), key=lambda x: -x[1])
    din = [x for x in din if x[1] > 0]
    if din:
        L += ['', f'💰 *Facturado el {ayer:%d/%m}*',
              ' · '.join(f'{CORTO.get(s, s.split()[0])} {_m(v)}' for s, v in din),
              f'*Total: {_m(sum(v for _, v in din))}*']
    L += ['', '📈 Acumulado del mes en el pantallazo. Abajo, el Top 10 de móviles 👇']
    res.update(enviar=True, motivo='', texto='\n'.join(L))
    return res


if __name__ == '__main__':
    hoy = sys.argv[2] if len(sys.argv) > 2 else dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date().isoformat()
    print(json.dumps(armar(json.load(open(sys.argv[1], encoding='utf-8')), hoy), ensure_ascii=False))
