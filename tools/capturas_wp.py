"""Pantallazos para el mensaje de WhatsApp: secciones "Efectividad diaria por supervisor" y "Top 10 móviles" de la página.

python3 -m tools.capturas_wp <carpeta del sitio (con index.html y data/)> <carpeta de salida> <ruta de d3.min.js>
Deja efectividad_diaria.png y top10_moviles.png (cada uno menos de 1,9 MB, para subir los dos juntos).
"""
import functools, http.server, os, sys, threading

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', '/opt/pw-browsers')


def sacar(sitio, salida, d3):
    from playwright.sync_api import sync_playwright
    os.makedirs(salida, exist_ok=True)
    class _H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(_H, directory=sitio)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={'width': 1366, 'height': 900}, device_scale_factor=2)
            pg.route('**/d3.min.js', lambda r: r.fulfill(path=d3, content_type='application/javascript'))
            pg.goto(f'http://127.0.0.1:{srv.server_port}/index.html')
            pg.wait_for_selector('#dia-sup .ds-row', timeout=20000)
            pg.wait_for_selector('#top10 li', timeout=20000)
            pg.wait_for_timeout(1000)
            for sel, n in (('#dia-sup', 'efectividad_diaria.png'), ('#top10', 'top10_moviles.png')):
                ruta = os.path.join(salida, n)
                pg.locator(sel).screenshot(path=ruta)
                if os.path.getsize(ruta) > 1_900_000:
                    raise SystemExit(f'{n} pesa más de 1,9 MB')
            b.close()
    finally:
        srv.shutdown()


if __name__ == '__main__':
    sacar(*sys.argv[1:4])
