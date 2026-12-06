import datetime as dt
from tools.dia_habil import info

D = dt.date


def test_domingo_y_festivo_no_son_habiles():
    assert info(D(2026, 12, 6))['habil'] is False      # domingo
    assert info(D(2026, 12, 8))['habil'] is False      # Inmaculada Concepción
    assert info(D(2026, 12, 7))['habil'] is True


def test_dias_pendientes_cubre_lo_que_no_se_cargo():
    assert info(D(2026, 12, 7))['dias_pendientes'] == ['2026-12-05', '2026-12-06']                 # lunes: sábado y domingo
    assert info(D(2026, 12, 9))['dias_pendientes'] == ['2026-12-07', '2026-12-08']                 # tras el festivo
    assert info(D(2026, 12, 10))['dias_pendientes'] == ['2026-12-09']
    assert info(D(2026, 12, 9))['anterior'] == '2026-12-07'


def test_km_moto_sube_10_por_dia_habil():
    assert info(D(2026, 12, 4))['km_moto'] == 36230
    assert info(D(2026, 12, 5))['km_moto'] == 36240
    assert info(D(2026, 12, 7))['km_moto'] == 36250
    assert info(D(2026, 12, 9))['km_moto'] == 36260                                                 # el 8 es festivo
