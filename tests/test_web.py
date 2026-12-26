"""Prueba de la sección "Efectividad diaria por supervisor" en el navegador (Playwright + Chromium).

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

MES = '2026-12'
DIARIO = [dict(mes=MES, supervisor=k, dia=d, total=t, completadas=ok, no_completadas=nc, efectividad=round(ok / t, 4), valor=v)
          for k, d, t, ok, nc, v in [
              ('William Reina', '2026-12-01', 42, 29, 13, 3383036), ('William Reina', '2026-12-02', 40, 30, 10, 5880843),
              ('Edwar Lozano', '2026-12-01', 50, 45, 5, 4780000), ('Edwar Lozano', '2026-12-02', 60, 54, 6, 0),
              ('Todos', '2026-12-01', 92, 74, 18, 8163036)]]


@pytest.fixture
def sitio(tmp_path):
    datos = tmp_path / 'datos'
    shutil.copytree(os.path.join(REPO, 'data'), datos)

    def construir(diario):
        viejo = [x for x in json.loads((datos / 'diario.json').read_text(encoding='utf-8')) if x['mes'] != MES]
        (datos / 'diario.json').write_text(json.dumps(viejo + diario), encoding='utf-8')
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
    page.wait_for_selector('#dia-sup .ds-card, #dia-sup .ef-note', timeout=10000)
    return p, b, page, errores


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_efectividad_diaria_por_supervisor(sitio):
    p, b, page, errores = abrir(sitio(DIARIO))
    try:
        page.evaluate(f"dash.setParams({{mes: '{MES}'}})"); page.wait_for_timeout(300)
        assert page.locator('#sugerencias').count() == 0, 'quedó la sección de sugerencias'
        nombres = page.locator('#dia-sup .ds-name').all_inner_texts()
        assert nombres == ['Edwar Lozano', 'William Reina'], nombres  # de mejor a peor efectividad, sin "Todos"
        t = page.locator('#dia-sup').inner_text()
        for x in ['59 OK', '23 razonadas', '69%', '75%', '3,4', '5,9', '90%', '—', '$9,3 M en el mes']:
            assert x in t, x
        assert page.locator('#dia-sup .ds-row').first.locator('.ds-day b').count() == 2
        assert page.locator('#dia-sup .ds-row').first.locator('circle').count() == 2
        svgt = page.locator('#dia-sup .ds-row').first.locator('svg text').all_text_contents()
        assert svgt == ['45', '5', '54', '6'], svgt  # cantidades de OK y razonadas en la misma gráfica
        assert page.locator('#dia-sup .ds-row').first.locator('rect').count() == 4
        page.locator('#dia-sup .ds-day').first.hover(); page.wait_for_timeout(100)
        assert '50 visitas: 45 OK · 5 razonadas' in page.locator('#dia-sup .ef-tip').first.inner_text()
        page.evaluate("dash.setParams({sup: 'William Reina'})"); page.wait_for_timeout(300)
        assert page.locator('#dia-sup .ds-name').all_inner_texts() == ['William Reina']
        assert 'William Reina' in page.locator('#ds-title').inner_text()
        assert errores == []
    finally:
        b.close(); p.stop()


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_movil_sin_desborde(sitio):
    p, b, page, errores = abrir(sitio(DIARIO), width=375)
    try:
        assert page.evaluate("document.querySelector('#dia-sup').scrollWidth <= document.querySelector('#dia-sup').clientWidth + 1")
    finally:
        b.close(); p.stop()


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_top10_moviles(sitio):
    p, b, page, errores = abrir(sitio(DIARIO))
    try:
        page.evaluate(f"dash.setParams({{mes: '{MES}'}})"); page.wait_for_timeout(300)
        assert page.locator('#equipo').count() == 0, 'quedó Equipo de supervisores'
        cols = page.locator('#top10 .tp-col')
        assert cols.count() == 3
        assert [c.strip() for c in page.locator('#top10 .tp-col h3').all_inner_texts()] == ['Mejor efectividad', 'Mejor facturación', 'Baja calidad']
        for i in range(3):
            n = cols.nth(i).locator('li').count(); assert 1 <= n <= 10, n
        tec = [x for x in json.load(open(os.path.join(REPO, 'data/tecnicos.json'))) if x['mes'] == MES]
        mejor = max((x for x in tec if x['total'] >= 30), key=lambda x: (x['efectividad'], x['total']))
        peor = min((x for x in tec if x['completadas'] >= 20), key=lambda x: (x['calidad'], -x['garantias']))
        assert mejor['tecnico'] in cols.nth(0).locator('li').first.inner_text()
        assert peor['tecnico'] in cols.nth(2).locator('li').first.inner_text()
        page.evaluate("dash.setParams({sup: 'William Reina'})"); page.wait_for_timeout(300)
        assert set(t.strip() for t in page.locator('#top10 .tp-t small').all_inner_texts()) <= {'William Reina'}
        assert errores == []
    finally:
        b.close(); p.stop()


@pytest.mark.skipif(not os.path.exists(D3), reason='falta la copia local de d3')
def test_demoradas_oculto_sin_datos_y_tabla_con_datos(sitio, tmp_path):
    p, b, page, errores = abrir(sitio(DIARIO))
    try:
        page.wait_for_timeout(500)
        assert page.locator('#demoradas').is_hidden() and errores == []
    finally:
        b.close(); p.stop()
    dem = {'fecha': '2026-12-16', 'corte': '15:40', 'iniciadas': 56, 'demoradas': [
        {'tecnico': 'MIGUEL ROJAS', 'supervisor': 'Darwin Suárez', 'tipo': 'Instalaciones', 'orden': '1', 'inicio': '10:59', 'minutos': 281, 'limite': 180, 'exceso': 101}]}
    (tmp_path / 'datos' / 'demoradas.json').write_text(json.dumps(dem), encoding='utf-8')
    p, b, page, errores = abrir(sitio(DIARIO))
    try:
        page.wait_for_selector('#dm-lista table', timeout=10000)
        t = page.inner_text('#demoradas')
        assert '3:40 p. m. del miércoles 16/12' in t and '1 demorada' in t and '+1 h 41 min' in t and 'Darwin Suárez' in t, t
        assert errores == []
    finally:
        b.close(); p.stop()
