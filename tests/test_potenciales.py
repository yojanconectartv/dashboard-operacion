import datetime as dt
import pandas as pd
from tools.potenciales import COLUMNAS, asignar_dia, organizar

SUPS = ['Darwin Suárez', 'William Reina']


def base(n=10):
    filas = []
    for i in range(n):
        filas.append(dict(CUENTA=100 + i, DIRECCION_HHPP=f'CL {i}', NOMBRE=f'Si CLIENTE {i}', TEL1=300 + i, TEL2=None, TEL3=None, Tipo='Masivo',
                          Supervisor=None, NOMBRE_EDIFICIO='UNIDADES SOLAS', NODO='N1' if i < n * 0.6 else 'N2', TRONCAL='T1' if i < n * 0.6 else 'T2',
                          NAP='X', HANDLE=1, **{'Tipo Red': 'Red OnNet'}, ALIADO_ZONIFICADO='TOLIMA DISTRITO 1'))
    for i in range(5):
        filas.append(dict(CUENTA=500 + i, DIRECCION_HHPP=f'CR {i}', NOMBRE=f'No EMPRESA {i}', TEL1=310 + i, TEL2=None, TEL3=None, Tipo='Pymes',
                          Supervisor=None, NOMBRE_EDIFICIO='UNIDADES SOLAS', NODO='N1', TRONCAL='T9', NAP='X', HANDLE=1,
                          **{'Tipo Red': None}, ALIADO_ZONIFICADO=None))
    return pd.DataFrame(filas)


def test_organizar_marca_ok_las_cuentas_ya_migradas_y_deja_columnas_utiles():
    o = organizar(base(), {101, 502})
    assert list(o.columns) == COLUMNAS
    assert o.set_index('Cuenta').at[101, 'Novedades'] == 'ok'
    assert o.set_index('Cuenta').at[502, 'Novedades'] == 'ok'
    assert pd.isna(o.set_index('Cuenta').at[100, 'Novedades'])


def test_asignar_dia_da_2_pymes_y_3_masivo_por_supervisor_de_la_misma_troncal():
    o = organizar(base(), {101})
    o, asign = asignar_dia(o, SUPS, dt.date(2026, 12, 4))
    for s in SUPS:
        v = asign[s]
        assert sum(r['Tipo'] == 'Pymes' for r in v) == 2
        m = [r for r in v if r['Tipo'] == 'Masivo']
        assert len(m) == 3 and len({r['Troncal'] for r in m}) == 1
    todas = [r['Cuenta'] for s in SUPS for r in asign[s]]
    assert len(todas) == len(set(todas)) and 101 not in todas
    hoy = o[o['Fecha asignación'] == dt.date(2026, 12, 4)]
    assert len(hoy) == 10 and set(hoy.Supervisor) == set(SUPS)


def test_no_repite_lo_ya_asignado_y_se_adapta_cuando_se_acaban_pymes():
    o = organizar(base(20), set())
    o, _ = asignar_dia(o, SUPS, dt.date(2026, 12, 4))
    o, asign = asignar_dia(o, SUPS, dt.date(2026, 12, 5))
    pymes = [r for s in SUPS for r in asign[s] if r['Tipo'] == 'Pymes']
    assert len(pymes) == 1                       # quedaba 1 pyme
    previas = set(o[o['Fecha asignación'] == dt.date(2026, 12, 4)].Cuenta)
    assert not previas & {r['Cuenta'] for s in SUPS for r in asign[s]}
    assert all(len(asign[s]) == 5 for s in SUPS)  # se completa con masivo
