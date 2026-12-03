"""Asignación vigente técnico -> supervisor -> carpeta, y cupos por carpeta.

Uso: python3 -I -m tools.asignacion <salida.json> <Control_Personal_y_Actividades reporte.xlsx> <YYYY-MM>
Lee la hoja del mes ("Diciembre") y la tabla de cupos de Hoja1 (A1:I9).
Salida (archivo intermedio, NO se publica: lleva cédula; nunca teléfono ni placa):
  {"asignacion": [{cedula, tecnico, supervisor, carpeta}], "cupos": [{supervisor, carpeta, cupo}], "avisos": [str]}
"""
import json
import sys
import pandas as pd
from tools.comun import MESES, canon_carpeta, sup_de_encabezado, sup_of, title


def asignacion(x, mes):
    hoja = MESES[int(mes[5:7]) - 1]
    d = pd.read_excel(x, hoja, usecols=['CEDULA', 'NOMBRE', 'CARPETA', 'SUPERVISOR', 'ESTADO'])
    d = d[d.CEDULA.notna() & d.NOMBRE.notna()]
    d = d[d.ESTADO.isna() | (d.ESTADO.astype(str).str.strip().str.lower() == 'activo')]
    d = d.assign(carpeta=d.CARPETA.map(canon_carpeta), supervisor=d.SUPERVISOR.map(sup_of))
    d = d[d.carpeta.notna()]
    avisos = [f'Supervisor no incluido en las sugerencias: {s} ({n} técnicos)'
              for s, n in d[d.supervisor.isna()].SUPERVISOR.value_counts().items()]
    d = d[d.supervisor.notna()]
    filas = [{'cedula': int(r.CEDULA), 'tecnico': title(r.NOMBRE), 'supervisor': r.supervisor, 'carpeta': r.carpeta}
             for r in d.itertuples()]
    return filas, avisos


def cupos(x):
    h = pd.read_excel(x, 'Hoja1', header=None, nrows=12).iloc[:, :9]
    sups = {j: sup_de_encabezado(h.iat[0, j]) for j in range(1, h.shape[1]) if pd.notna(h.iat[0, j])}
    out = []
    for i in range(1, len(h)):
        carpeta = canon_carpeta(h.iat[i, 0]) if pd.notna(h.iat[i, 0]) else None
        if not carpeta:
            continue
        for j, s in sups.items():
            if s and pd.notna(h.iat[i, j]):
                out.append({'supervisor': s, 'carpeta': carpeta, 'cupo': int(h.iat[i, j])})
    return out


def main(out, x, mes):
    filas, avisos = asignacion(x, mes)
    json.dump({'asignacion': filas, 'cupos': cupos(x), 'avisos': avisos}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('asignacion:', len(filas), 'técnicos;', *avisos, sep='\n')


if __name__ == '__main__':
    main(*sys.argv[1:4])
