"""Prueba de la sección "Sugerencias de movimiento" en el navegador (Playwright + Chromium).

d3 se sirve desde una copia local (variable D3_PATH) porque el CDN puede no estar disponible al probar.
"""
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import pytest

pw = pytest.importorskip('playwright.sync_api')
D3 = os.environ.get('D3_PATH', '/tmp/d3/package/dist/d3.min.js')
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', '/opt/pw-browsers')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BONO = lambda ppto, total, fe='verde', fc='ambar': dict(ppto=ppto, ajuste_calidad=0, ajuste_efectividad=total - ppto,
                                                        total=total, franja_calidad=fc, franja_efectividad=fe)
SUG = dict(generado='2026-11-14T18:05', mes='2026-11', estado='ok', mensaje='', avisos=[], supervisores=[
    dict(supervisor='Jeisson Rivas', mensaje='Intercambio sugerido',
         situacion=dict(prod_acum=66000000, prod_proy=133300000, meta=138200000, cumpl_proy=0.964, efect_proy=0.796,
                        calid=0.882, bono=BONO(1100000, 1265000), siguiente=dict(desde=0.97, bono=1150000),
                        falta_pesos=3300000, dias_trans=11, dias_rest=12),
         intercambios=[dict(a='Pedro Gomez', de_a='Arreglos HFC', b='Juan Ruiz', de_b='Instalaciones FTTH', delta_prod=4100000,
                            cumpl=0.994, efect=0.791, bono=BONO(1200000, 1380000), ganancia=115000,
                            razon='Pedro Gomez rinde $ 410.000/día en Instalaciones FTTH y $ 250.000/día en Arreglos HFC.')]),
    dict(supervisor='William Reina', mensaje='No hace falta mover a nadie',
         situacion=dict(prod_acum=80000000, prod_proy=167000000, meta=151000000, cumpl_proy=1.106, efect_proy=0.77,
                        calid=0.87, bono=BONO(1400000, 1400000, 'ambar'), siguiente=dict(desde=1.15, bono=1500000),
                        falta_pesos=6700000, dias_trans=11, dias_rest=12), intercambios=[]),
])


@pytest.fixture
def sitio(tmp_path):
    datos = tmp_path / 'datos'
    shutil.copytree(os.path.join(REPO, 'data'), datos)

    def construir(sug):
        (datos / 'sugerencias.json').write_text(json.dumps(sug), encoding='utf-8')
        out = tmp_path / 'web'
        subprocess.run([sys.executable, os.path.join(REPO, 'tools/build_web.py'), os.path.join(REPO, 'tools/page.html'),
                        str(datos), str(out), os.path.join(REPO, 'tools/shim.js')], check=True, capture_output=True)
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
        h.log_message = lambda *a: None
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv
    return construir


def abrir(srv, width=1280):
    p = pw.sync_playwright().start()
    b = p.chromium.launch()
    page = b.new_page(viewport={'width': width, 'height': 900})
    errores = []
    page.on('console', lambda m: errores.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errores.append(str(e)))
    page.route('**/d3.min.js', lambda r: r.fulfill(path=D3, content_type='application/javascript'))
    page.goto(f'http://127.0.0.1:{srv.server_port}/index.html')
    page.wait_for_selector('#sugerencias .sg-card, #sugerencias .sg-msg', timeout=10000)
    return p, b, page, errores


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_sugerencias_todos_y_un_supervisor(sitio):
    p, b, page, errores = abrir(sitio(SUG))
    try:
        assert page.locator('#sugerencias .sg-card').count() == 2
        page.evaluate("dash.setParams({sup: 'Jeisson Rivas'})")
        page.wait_for_timeout(300)
        assert page.locator('#sugerencias .sg-card').count() == 1
        t = page.locator('#sugerencias').inner_text()
        for s in ['Jeisson Rivas', '96,4 %', '$ 1.265.000', '$ 3.300.000', '97 %', 'Pedro Gomez', 'Arreglos HFC → Instalaciones FTTH',
                  'Juan Ruiz', 'Instalaciones FTTH → Arreglos HFC', '+$ 4.100.000', '99,4 %', '$ 1.380.000', '79,6 % → 79,1 %',
                  'rinde $ 410.000/día']:
            assert s in t, s
        page.evaluate("dash.setParams({sup: 'William Reina'})")
        page.wait_for_timeout(300)
        assert 'No hace falta mover a nadie' in page.locator('#sugerencias').inner_text()
        assert errores == []
    finally:
        b.close(); p.stop()


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_sin_metas_muestra_mensaje_y_el_resto_sigue(sitio):
    p, b, page, errores = abrir(sitio(dict(SUG, estado='sin_metas', mensaje='Faltan las metas de Diciembre', supervisores=[])))
    try:
        assert 'Faltan las metas de Diciembre' in page.locator('#sugerencias').inner_text()
        page.wait_for_selector('#t-ef:not(.dash-skeleton)', timeout=5000)
        assert errores == []
    finally:
        b.close(); p.stop()


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_movil_sin_desborde(sitio):
    p, b, page, errores = abrir(sitio(SUG), width=375)
    try:
        assert page.evaluate("document.querySelector('#sugerencias').scrollWidth <= document.querySelector('#sugerencias').clientWidth + 1")
    finally:
        b.close(); p.stop()
