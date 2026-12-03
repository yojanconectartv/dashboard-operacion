import subprocess
import sys
import pandas as pd
from tools.excel_mes import crear


def test_prep_acepta_un_archivo_con_pestanas_vacias(tmp_path):
    vacio = tmp_path / 'Seguimiento Operacion Diciembre.xlsx'
    crear(vacio)
    lleno = tmp_path / 'Seguimiento Operacion Octubre.xlsx'
    act = pd.DataFrame([dict(Cedula=1, Tecnico='JUAN PEREZ', Franja='07-13', Fecha=pd.Timestamp('2026-10-01'),
                             Supervisor='JEISSON EDELBER RIVAS SEGOVIA', **{'Subtipo Actividad': 'X'}, Orden=5, Actividad='Arreglos',
                             Estado='Completado')])
    cal = pd.DataFrame(columns=['Cuenta', 'Orden hoy', 'Fecha', 'Técnico garantía', 'Supervisor'])
    sup = pd.DataFrame(columns=['Orden', 'Fecha', 'Nombre', 'Inicio', 'Tipo', 'Aptitud laboral', 'Subtipo', 'Reincidencias Garantia', 'Ciudad'])
    with pd.ExcelWriter(lleno) as w:
        act.to_excel(w, sheet_name='Actividades', index=False)
        cal.to_excel(w, sheet_name='Calidad', index=False)
        sup.to_excel(w, sheet_name='Supervisiones', index=False)
    out = tmp_path / 'out'; out.mkdir()
    r = subprocess.run([sys.executable, 'tools/prep.py', str(out), str(lleno), str(vacio)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:].replace("\n", " | ")
    assert (out / 'resumen.json').exists()
