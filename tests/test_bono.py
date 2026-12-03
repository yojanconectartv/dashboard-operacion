import json
import pytest
from tools.bono import bono_ppto, bono_total, franja, siguiente_escalon

ESC = json.load(open('data/escala_bono.json'))


# Casos reales de conectarapp.lat (oct y nov 2026): cumplimiento -> bono ppto.
@pytest.mark.parametrize('cumpl,bono', [
    (0.899, 0), (0.905, 800000), (0.9521, 1050000), (0.964, 1100000), (0.9707, 1150000),
    (0.9797, 1150000), (0.988, 1200000), (1.019, 1300000), (1.0966, 1400000), (1.093, 1400000),
    (1.138, 1500000), (1.209, 1700000), (1.2913, 1800000), (1.3667, 2000000), (1.5557, 2300000),
])
def test_bono_ppto_casos_reales(cumpl, bono):
    assert bono_ppto(cumpl, ESC) == bono


def test_jeisson_nov():   # 98,8 % · ef 79,6 % verde · cal 88,2 % ámbar
    assert bono_total(0.988, 0.796, 0.882, ESC)['total'] == 1380000


def test_vega_nov():      # 120,9 % · ef 72,7 % rojo · cal 82,9 % rojo
    assert bono_total(1.209, 0.727, 0.829, ESC)['total'] == 1190000


def test_darwin_oct():    # 97,07 % · ef 73,06 % rojo · cal 89,1 % ámbar
    assert bono_total(0.9707, 0.7306, 0.891, ESC)['total'] == 977500


def test_sin_ppto_ninguno_en_verde_paga_no_cumple():   # Alexander nov
    assert bono_total(0.873, 0.747, 0.900, ESC)['total'] == 200000


def test_sin_ppto_paga_fijo_por_kpi_en_verde():
    assert bono_total(0.85, 0.80, 0.93, ESC)['total'] == 500000
    assert bono_total(0.85, 0.80, 0.90, ESC)['total'] == 250000


def test_limites_franjas():
    assert franja(0.85, 'calidad', ESC) == 'rojo'
    assert franja(0.851, 'calidad', ESC) == 'ambar'
    assert franja(0.92, 'calidad', ESC) == 'verde'
    assert franja(0.75, 'efectividad', ESC) == 'ambar'
    assert franja(0.7499, 'efectividad', ESC) == 'rojo'
    assert franja(0.78, 'efectividad', ESC) == 'verde'


def test_siguiente_escalon():
    assert siguiente_escalon(0.894, ESC) == {'desde': 0.90, 'bono': 800000}
    assert siguiente_escalon(0.964, ESC) == {'desde': 0.97, 'bono': 1150000}
    assert siguiente_escalon(1.019, ESC) == {'desde': 1.05, 'bono': 1400000}
    assert siguiente_escalon(1.50, ESC) is None
