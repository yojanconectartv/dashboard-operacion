"""Bono de supervisores IMM, con la misma fórmula de conectarapp.lat (Bonificaciones nueva).

Cumplimiento, efectividad y calidad van como fracción (0.988 = 98,8 %). La sombrilla no se incluye.
"""
import math


def _pts(cumpl):
    # Puntos enteros de cumplimiento (98,8 % -> 98). El redondeo evita errores de coma flotante.
    return math.floor(round(cumpl * 100, 6))


def bono_ppto(cumpl, escala):
    pts = _pts(cumpl)
    piso, bono_piso, bono_100 = escala['piso_pct'], escala['bono_piso'], escala['bono_100']
    if pts < piso:
        return 0
    if pts < 100:
        return int(bono_piso + (bono_100 - bono_piso) * (pts - piso) / (100 - piso))
    tramos = (min(pts, escala['tope_pct']) - 100) // escala['sobre100_cada_pp']
    return int(bono_100 + tramos * escala['sobre100_incremento'])


def franja(valor, kpi, escala):
    """kpi: 'calidad' (rojo si <= límite) o 'efectividad' (rojo si < límite)."""
    v = round(valor * 100, 6)
    rojo, verde = escala[kpi + '_rojo_hasta'], escala[kpi + '_verde_desde']
    if v >= verde:
        return 'verde'
    if (v <= rojo) if kpi == 'calidad' else (v < rojo):
        return 'rojo'
    return 'ambar'


def bono_total(cumpl, efect, calid, escala):
    ppto = bono_ppto(cumpl, escala)
    fc, fe = franja(calid, 'calidad', escala), franja(efect, 'efectividad', escala)
    signo = {'verde': 1, 'ambar': 0, 'rojo': -1}
    if ppto > 0:
        paso = ppto * escala['ajuste_kpi_pct'] / 100
        ac, ae = int(signo[fc] * paso), int(signo[fe] * paso)
        total = ppto + ac + ae
    else:
        verdes = (fc == 'verde') + (fe == 'verde')
        ac = escala['bono_fijo_kpi'] if fc == 'verde' else 0
        ae = escala['bono_fijo_kpi'] if fe == 'verde' else 0
        total = ac + ae if verdes else escala['bono_no_cumple']
    return {'ppto': ppto, 'ajuste_calidad': ac, 'ajuste_efectividad': ae, 'total': int(total),
            'franja_calidad': fc, 'franja_efectividad': fe}


def siguiente_escalon(cumpl, escala):
    """Primer cumplimiento (en puntos enteros) que sube el bono ppto.; None si ya está en el tope."""
    actual = bono_ppto(cumpl, escala)
    for pts in range(_pts(cumpl) + 1, escala['tope_pct'] + 1):
        b = bono_ppto(pts / 100, escala)
        if b > actual:
            return {'desde': pts / 100, 'bono': b}
    return None
