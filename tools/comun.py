"""Utilidades compartidas: supervisores, nombres y carpetas (las mismas reglas de prep.py e inicio_fin.py)."""
import unicodedata

# Supervisores incluidos: palabras que identifican a cada uno. Oscar Pedrozo entra desde diciembre 2026.
SUPERV = [('Darwin Suárez', {'DARWIN', 'SUAREZ'}), ('Jeisson Rivas', {'JEISSON', 'RIVAS'}), ('William Reina', {'WILLIAM', 'REINA'}),
          ('Edwar Lozano', {'EDWAR', 'LOZANO'}), ('Alexander Pedraza', {'ALEXANDER', 'PEDRAZA'}),
          ('Juan Pablo Forero', {'JUAN', 'PABLO', 'FORERO'}), ('Oscar Pedrozo', {'OSCAR', 'PEDROZO'})]

# Carpetas con cupo (Hoja1). Claves en mayúsculas, sin tildes y con espacios simples.
_CANON = {
    'ARREGLOS - POSVENTA FTTH': 'Arreglos - PosVenta FTTH', 'MANTENIMIENTO Y POSVENTAS FTTH': 'Arreglos - PosVenta FTTH',
    'POSVENTAS': 'Posventas', 'POSVENTAS HFC': 'Posventas', 'POST VENTA': 'Posventas',
    'INSTALACIONES HFC': 'Instalaciones HFC', 'INSTALACIONES': 'Instalaciones HFC',
    'ARREGLOS HFC': 'Arreglos HFC', 'ARREGLOS': 'Arreglos HFC',
    'INSTALACIONES FTTH': 'Instalaciones FTTH', 'DESCONEXIONES': 'Desconexiones', 'BROWNFIELD': 'Brownfield',
}
MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']


def ascii_up(x):
    return unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().upper()


def toks(x):
    return set(ascii_up(x).replace('?', '').replace('.', ' ').split())


def sup_of(x):
    t = toks(x)
    for name, key in SUPERV:
        if key <= t:
            return name
    return None


def sup_de_encabezado(x):
    """Encabezado corto de la tabla de cupos ('REINA', 'Oscar', 'JUAN') -> supervisor, si una sola palabra lo identifica."""
    t = toks(x)
    hits = [name for name, key in SUPERV if t & key]
    return hits[0] if len(hits) == 1 else None


def canon_carpeta(nombre):
    return _CANON.get(' '.join(ascii_up(nombre).split()))


def title(x):
    return ' '.join(w.capitalize() for w in str(x).split())
