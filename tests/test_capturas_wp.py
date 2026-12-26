import os, subprocess, sys
import pytest

D3 = os.environ.get('D3_PATH', '/tmp/d3/package/dist/d3.min.js')


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_saca_los_dos_pantallazos(tmp_path):
    raiz = os.path.dirname(os.path.dirname(__file__))
    r = subprocess.run([sys.executable, '-m', 'tools.capturas_wp', raiz, str(tmp_path), D3], cwd=raiz, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    for n in ('efectividad_diaria.png', 'top10_moviles.png'):
        p = tmp_path / n
        assert p.exists() and p.stat().st_size > 50_000
        assert p.read_bytes()[:4] == b'\x89PNG'
