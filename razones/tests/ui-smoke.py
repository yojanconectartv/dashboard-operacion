# Prueba de pantallas con Supabase falso: abre cada rol, recorre lo principal y falla si hay errores de consola.
import asyncio, subprocess, sys, os, time
from playwright.async_api import async_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = open(os.path.join(RAIZ, 'tests', 'fake-supabase.js')).read()
SHEETJS = open('/tmp/sj/node_modules/xlsx/xlsx.mjs').read() if os.path.exists('/tmp/sj/node_modules/xlsx/xlsx.mjs') else None
def ruta_cdn(r):
    if 'xlsx' in r.request.url and SHEETJS: return r.fulfill(body=SHEETJS, content_type='application/javascript')
    return r.fulfill(body=FAKE, content_type='application/javascript')
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/razones-ui'
import base64
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAACgAAAAeCAIAAADRv8uKAAAAOklEQVR4Xu3QQQ0AMAzDwK6Uwp/BQE0j4Xx8BCz53GQathH9DGNcjXE1xtUYV2NcjXE1xtUYV2Nqqx+p0QFuI2293gAAAABJRU5ErkJggg==')
os.makedirs(OUT, exist_ok=True)

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8765', '-d', RAIZ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    fallas = []
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for rol in ['none', 'tecnico', 'tecnico-gestion', 'supervisor', 'backoffice', 'admin']:
                ctx = await b.new_context(viewport={'width': 390, 'height': 844})
                pg = await ctx.new_page()
                errores = []
                pg.on('pageerror', lambda e: errores.append(str(e)))
                pg.on('console', lambda m: errores.append(m.text) if m.type == 'error' and 'fonts' not in m.text else None)
                await pg.route('https://cdn.jsdelivr.net/**', ruta_cdn)
                await pg.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
                await pg.add_init_script(f"localStorage.setItem('fake_rol', '{rol.split('-')[0]}')")
                await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(700)
                await pg.screenshot(path=f'{OUT}/{rol}-1.png')
                assert await pg.evaluate("document.body.classList.contains('navidad')") == (await pg.evaluate("(()=>{const m=new Date().getMonth();const d=new Date().getDate();return m===11||(m===0&&d<=6)})()")), 'clase navidad'
                ok_gorro = await pg.evaluate("fetch('gorro.svg').then(r=>r.ok)"); assert ok_gorro, 'falta gorro.svg'
                if await pg.evaluate("document.body.classList.contains('navidad')"):
                    anim = await pg.evaluate("[...document.querySelectorAll('.cab .luces')].map(e => getComputedStyle(e).animationName + '|' + getComputedStyle(e).animationDelay)")
                    assert len(anim) == 2 and all(a.split('|')[0] == 'titilar' for a in anim) and anim[0] != anim[1], f'luces: {anim}'
                    franja = await pg.evaluate("getComputedStyle(document.getElementById('app'), '::before').backgroundImage")
                    assert 'repeating-linear-gradient' in franja, f'franja: {franja}'
                txt = await pg.inner_text('body')
                if rol == 'none':
                    assert 'Entrar' in txt, txt
                    await pg.click('#crear'); await pg.wait_for_timeout(400)
                    assert await pg.locator('[name=supervisor] option').count() == 9, 'no salen los 8 supervisores'
                    await pg.select_option('[name=supervisor]', 'Oscar Pedrozo')
                    await pg.fill('[name=nombre]', 'Tecnico Nuevo'); await pg.fill('[name=cedula]', '1234567'); await pg.fill('[name=celular]', '3001234567'); await pg.fill('[name=clave]', 'xxxxxx')
                    await pg.click('.btn.pri'); await pg.wait_for_timeout(400)
                    reg = [c for c in await pg.evaluate('window.__llamadas') if c[1] == 'registrar']
                    assert reg and reg[0][2]['p_supervisor_nombre'] == 'Oscar Pedrozo', reg
                    await pg.screenshot(path=f'{OUT}/none-2.png')
                if rol == 'tecnico':
                    assert 'Orden 9468065' in txt and 'William Reina' in txt, txt
                    await pg.click('#nueva'); await pg.wait_for_timeout(300)
                    assert await pg.locator('[data-tipo]').count() == 2, 'no ofrece razonar / gestión'
                    await pg.screenshot(path=f'{OUT}/tecnico-elegir.png')
                    await pg.click('[data-tipo="razon"]'); await pg.wait_for_timeout(300)
                    assert await pg.is_disabled('#enviar')
                    await pg.click('#razon'); await pg.wait_for_timeout(300)
                    n = await pg.locator('button[data-ofs]').count(); assert n == 25, n
                    await pg.screenshot(path=f'{OUT}/tecnico-razon.png')
                    await pg.click('button[data-ofs="CLIENTE NO ATIENDE"]'); await pg.wait_for_timeout(300)
                    assert 'Cliente no atiende' in await pg.inner_text('body')
                    await pg.screenshot(path=f'{OUT}/tecnico-nueva.png')
                if rol == 'tecnico-gestion':
                    assert 'Gestión' in txt, 'el técnico no ve su gestión marcada'
                    await pg.click('#nueva'); await pg.wait_for_timeout(300)
                    await pg.click('[data-tipo="gestion"]'); await pg.wait_for_timeout(300)
                    assert await pg.locator('#sop').count() == 0, 'gestión no debe pedir captura'
                    await pg.fill('[name=cuenta]', '61408236'); await pg.fill('[name=orden]', '9700001')
                    await pg.click('#razon'); await pg.wait_for_timeout(200); await pg.click('button[data-ofs="CLIENTE NO ATIENDE"]'); await pg.wait_for_timeout(300)
                    assert await pg.is_disabled('#enviar')
                    await pg.set_input_files('#foto', files=[{'name': 'f.png', 'mimeType': 'image/png', 'buffer': PNG}])
                    await pg.wait_for_selector('.soporte.listo', timeout=5000); await pg.wait_for_timeout(200)
                    assert not await pg.is_disabled('#enviar'), 'con la foto basta para gestión: ' + await pg.inner_text('.pie') + ' | ' + await pg.inner_text('#e')
                    await pg.screenshot(path=f'{OUT}/tecnico-gestion.png')
                    await pg.click('#enviar'); await pg.wait_for_timeout(500)
                    ins = [c for c in await pg.evaluate('window.__llamadas') if c[0] == 'insert']
                    assert ins and ins[-1][2]['tipo'] == 'gestion' and ins[-1][2]['soporte_path'] is None, ins
                if rol == 'backoffice':
                    assert 'Orden 9600001' in txt and 'Por autorizar (3)' in txt, txt
                    await pg.click('[data-abrir="5"]'); await pg.wait_for_timeout(500)
                    t = await pg.inner_text('body'); assert 'Cliente atiende' in t and 'Autorizar razón' in t, t
                    await pg.screenshot(path=f'{OUT}/backoffice-gestion.png')
                    await pg.click('[data-resp="no"]'); await pg.wait_for_timeout(400)
                    r = [c for c in await pg.evaluate('window.__llamadas') if c[1] == 'responder']
                    assert r and r[-1][2]['p_autorizar'] is False, r
                if rol == 'supervisor':
                    # Desde el 26/12/2026 también responde las gestiones (como el back office).
                    assert 'Orden 9600001' in txt, 'el supervisor no ve la gestión'
                    await pg.click('[data-abrir="5"]'); await pg.wait_for_timeout(500)
                    t = await pg.inner_text('#lista')
                    assert 'Cliente atiende' in t and 'Autorizar razón' in t and 'Solo lectura' not in t, t
                    assert any(c[1] == 'tomar' and c[2] == {'p_id': 5} for c in await pg.evaluate('window.__llamadas')), 'no tomó la gestión'
                    await pg.screenshot(path=f'{OUT}/supervisor-gestion.png')
                    await pg.click('[data-cerrar]'); await pg.wait_for_timeout(300)
                    assert await pg.locator('.tarjeta.activa').count() == 0, 'Volver no cerró la gestión'
                if rol in ('supervisor', 'admin'):
                    assert 'Orden 9509421' in txt and 'Por autorizar (3)' in txt, txt
                    grupos = await pg.locator('.grupo-sup').all_inner_texts()
                    assert any('Darwin Suárez' in g for g in grupos) and any('William Reina' in g for g in grupos), grupos
                    assert 'Supervisor: William Reina' in txt, 'la tarjeta no dice el supervisor'
                    await pg.click('[data-sup="Darwin Suárez"]'); await pg.wait_for_timeout(200)
                    t2 = await pg.inner_text('#lista'); assert 'Orden 9800001' in t2 and 'Orden 9509421' not in t2, t2
                    await pg.screenshot(path=f'{OUT}/{rol}-filtro-sup.png')
                    await pg.click('[data-sup="todos"]'); await pg.wait_for_timeout(200)
                    await pg.click('[data-abrir="1"]'); await pg.wait_for_timeout(500)
                    await pg.click('[data-cerrar]'); await pg.wait_for_timeout(300)
                    assert await pg.locator('.tarjeta.activa').count() == 0, 'Volver no cerró la solicitud'
                    assert any(c[1] == 'soltar' and c[2] == {'p_id': 1} for c in await pg.evaluate('window.__llamadas')), 'no la soltó'
                    await pg.click('[data-abrir="1"]'); await pg.wait_for_timeout(500)
                    await pg.screenshot(path=f'{OUT}/{rol}-detalle.png')
                    await pg.click('[data-resp="no"]'); await pg.wait_for_timeout(200)
                    assert 'Escribe por qué' in await pg.inner_text('body')
                    # La cola se refresca cada 15 s: lo que se está escribiendo no se puede borrar.
                    await pg.click('#coment'); await pg.keyboard.type('Cliente no estaba')
                    await pg.evaluate("document.getElementById('q').dispatchEvent(new Event('input'))"); await pg.wait_for_timeout(200)
                    await pg.keyboard.type(' en casa')
                    v = await pg.evaluate("[document.getElementById('coment')?.value, document.activeElement?.id]")
                    assert v == ['Cliente no estaba en casa', 'coment'], f'se borró el comentario al refrescar: {v}'
                    await pg.click('[data-resp="si"]'); await pg.wait_for_timeout(500)
                    assert 'Autorizaste la orden 9509421' in await pg.inner_text('body')
                    await pg.click('[data-tab="hist"]'); await pg.wait_for_timeout(500)
                    assert await pg.locator('[data-f="semana"]').count() == 0 and await pg.locator('[data-f="aut"]').count() == 1, 'pestañas del historial'
                    await pg.click('[data-f="aut"]'); await pg.wait_for_timeout(500)
                    ta = await pg.inner_text('#lista')
                    assert 'Orden 9100001' in ta and 'autorizadas' in ta, 'Total autorizadas no trae las viejas: ' + ta[:300]
                    assert 'Orden 9800001' not in ta, 'Total autorizadas trae pendientes'
                    assert await pg.locator('#lista .tarjeta.compacta').count() >= 2, 'no es compacta'
                    await pg.fill('#q', '9100001'); await pg.wait_for_timeout(200)
                    assert 'Orden 9468065' not in await pg.inner_text('#lista'), 'el buscador no filtra en Total autorizadas'
                    await pg.screenshot(path=f'{OUT}/{rol}-total.png')
                    await pg.fill('#q', ''); await pg.click('[data-f="hoy"]'); await pg.wait_for_timeout(500)
                    await pg.screenshot(path=f'{OUT}/{rol}-hist.png')
                    assert 'Autorizó' in await pg.inner_text('body')
                    gh = await pg.locator('#lista .grupo-sup').all_inner_texts()
                    assert any('William Reina' in g for g in gh) and any('Darwin Suárez' in g for g in gh), f'historial sin grupos: {gh}'
                    await pg.click('[data-sup="Darwin Suárez"]'); await pg.wait_for_timeout(200)
                    th = await pg.inner_text('#lista'); assert 'Orden 9800001' in th and 'Orden 9468065' not in th, th
                    await pg.click('[data-sup="todos"]'); await pg.wait_for_timeout(200)
                    await pg.click('[data-evidencia="2"]'); await pg.wait_for_timeout(500)
                    ev = pg.locator('[data-caja-evidencia="2"]')
                    assert await ev.locator('a').count() == 2 and 'Escuchar grabación' in await ev.inner_text(), await ev.inner_html()
                    await pg.click('[data-evidencia="7"]'); await pg.wait_for_timeout(500)
                    assert 'ya no está guardada' in await pg.locator('[data-caja-evidencia="7"]').inner_text()
                    await pg.screenshot(path=f'{OUT}/{rol}-evidencia.png')
                    await pg.click('[data-f="sin"]'); await pg.wait_for_timeout(400)
                    t = await pg.inner_text('#lista'); assert '3 órdenes razonadas' in t and 'Autorizadas en la app: 1' in t and 'Descargar Excel' in t and 'Orden 9512345' not in t, t
                    assert await pg.locator('[data-f="sin"]').inner_text() == 'Razonadas en OFS'
                    await pg.screenshot(path=f'{OUT}/{rol}-sin.png')
                    async with pg.expect_download() as dl:
                        await pg.click('#excel')
                    d = await dl.value; ruta = f'{OUT}/{rol}-sin.xlsx'; await d.save_as(ruta)
                    assert d.suggested_filename.endswith('.xlsx'), d.suggested_filename
                    import openpyxl
                    ws = openpyxl.load_workbook(ruta).active
                    assert ws['A1'].value == 'Fecha' and ws.max_row == 4, [c.value for c in ws[2]]
                    assert [c.value for c in ws[3]][3] == 'Darwin Armando Suarez Silva' and [c.value for c in ws[3]][6:] == ['Sí', 'Autorizada en la app', 'Darwin Suárez'], [c.value for c in ws[3]]
                if rol == 'admin':
                    await pg.click('[data-tab="reg"]'); await pg.wait_for_timeout(500)
                    t = await pg.inner_text('body'); assert 'Pedro Pendiente' in t and 'Pendientes (1)' in t, t
                    for tab in ['cola', 'hist', 'reg', 'salir']:
                        assert await pg.locator(f'[data-tab="{tab}"]').count() == 1, f'falta pestaña {tab} en Registros'
                    await pg.screenshot(path=f'{OUT}/admin-reg.png')
                    assert await pg.locator('#lista .tarjeta.compacta').count() >= 1, 'registros no compactos'
                    await pg.click('[data-v="act"]'); await pg.wait_for_timeout(400)
                    gr = await pg.locator('#lista .grupo-sup').all_inner_texts()
                    assert any('Encargados' in g for g in gr) and any('William Reina' in g for g in gr) and any('Darwin Suárez' in g for g in gr), gr
                    assert await pg.locator('[data-clave]').first.is_hidden(), 'las opciones deben estar ocultas'
                    await pg.click('[data-sup="Darwin Suárez"]'); await pg.wait_for_timeout(200)
                    tr = await pg.inner_text('#lista'); assert 'Pedro Ríos' in tr and 'Juan Andrés Salcedo' not in tr, tr
                    await pg.click('[data-sup="todos"]'); await pg.wait_for_timeout(200)
                    await pg.screenshot(path=f'{OUT}/admin-reg-act.png')
                    # Buscar por nombre o cédula en todos los registros (también pendientes e inactivos), sin perder el foco.
                    await pg.click('#qreg'); await pg.keyboard.type('pedro')
                    await pg.wait_for_timeout(200)
                    tb = await pg.inner_text('#lista')
                    assert 'Pedro Ríos' in tb and 'Pedro Pendiente' in tb and 'Juan Andrés Salcedo' not in tb, tb
                    assert await pg.evaluate("document.activeElement.id") == 'qreg', 'el buscador perdió el foco'
                    await pg.fill('#qreg', '1.110.000.002'); await pg.wait_for_timeout(200)
                    tb = await pg.inner_text('#lista'); assert 'Juan Andrés Salcedo' in tb and 'Pedro' not in tb, tb
                    await pg.screenshot(path=f'{OUT}/admin-reg-buscar.png')
                    await pg.fill('#qreg', 'zzz'); await pg.wait_for_timeout(200)
                    assert 'Nadie con ese nombre o cédula' in await pg.inner_text('#lista')
                    await pg.fill('#qreg', ''); await pg.wait_for_timeout(200)
                    assert 'Pedro Pendiente' not in await pg.inner_text('#lista'), 'sin búsqueda vuelve a la pestaña Activos'
                    await pg.locator('[data-opciones]').first.click(); await pg.wait_for_timeout(200)
                    pg.on('dialog', lambda d: errores.append('usó ventana del navegador: ' + d.message))
                    await pg.click('[data-clave]'); await pg.wait_for_timeout(200)
                    await pg.fill('[data-nueva-clave]', 'abc'); await pg.click('[data-guardar-clave]'); await pg.wait_for_timeout(200)
                    assert 'al menos 6' in await pg.inner_text('body')
                    await pg.fill('[data-nueva-clave]', 'temporal123'); await pg.click('[data-guardar-clave]'); await pg.wait_for_timeout(300)
                    assert 'Contraseña cambiada' in await pg.inner_text('body')
                    assert any(c[1] == 'cambiar_clave' for c in await pg.evaluate('window.__llamadas'))
                    await pg.screenshot(path=f'{OUT}/admin-clave.png')
                    await pg.click('[data-tab="hist"]'); await pg.wait_for_timeout(400)
                    assert '¿Quién autorizó?' in await pg.inner_text('body')
                    await pg.click('[data-tab="reg"]'); await pg.wait_for_timeout(400)
                    await pg.click('#cambiarSup'); await pg.wait_for_timeout(300)
                    await pg.set_input_files('#arch', files=[{'name': 'control.csv', 'mimeType': 'text/csv',
                        'buffer': 'CEDULA;NOMBRE;SUPERVISOR\n1.110.000.002;JUAN;JEISSON RIVAS\n999999;X;OSCAR PEDROZO\n888;Y;FULANO DE TAL\n'.encode()}])
                    await pg.wait_for_timeout(600)
                    t = await pg.inner_text('body')
                    assert 'Juan Andrés Salcedo' in t and 'William Reina → Jeisson Edelber Rivas Segovia' in t and 'FULANO DE TAL' in t, t
                    await pg.screenshot(path=f'{OUT}/admin-sup.png')
                    await pg.click('#aplicar'); await pg.wait_for_timeout(400)
                    assert '1 técnico(s) quedaron' in await pg.inner_text('body')
                    cs = [c for c in await pg.evaluate('window.__llamadas') if c[1] == 'cambiar_supervisores']
                    assert cs[0][2]['p_cambios'] == [{'cedula': '1110000002', 'supervisor': 'Jeisson Edelber Rivas Segovia'}], cs
                    await pg.click('[data-volver]'); await pg.wait_for_timeout(400)
                    await pg.click('#reiniciar'); await pg.wait_for_timeout(300)
                    assert await pg.is_disabled('#borrarTodo')
                    await pg.fill('#confirma', 'borrar todo'); assert await pg.is_disabled('#borrarTodo')
                    await pg.fill('#confirma', 'BORRAR TODO'); assert not await pg.is_disabled('#borrarTodo')
                    await pg.screenshot(path=f'{OUT}/admin-reiniciar.png')
                    await pg.click('#borrarTodo'); await pg.wait_for_timeout(600)
                    t = await pg.inner_text('body'); assert 'La aplicación quedó en cero' in t, t
                    ll = await pg.evaluate('window.__llamadas')
                    assert ['remove', ['t1/a.jpg', 't1/b.jpg']] in [[c[0], c[1]] for c in ll], ll
                    assert any(c[1] == 'reiniciar_app' and c[2] == {'p_confirmacion': 'BORRAR TODO'} for c in ll), ll
                if errores: fallas.append(f'{rol}: {errores}')
                print('OK', rol)
                await ctx.close()
            # Con "reducir animaciones" activado en el celular, las luces igual titilan (Yojan lo pidió).
            ctx = await b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
            pg = await ctx.new_page()
            await pg.route('https://cdn.jsdelivr.net/**', lambda r: r.fulfill(body=FAKE, content_type='application/javascript'))
            await pg.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
            await pg.add_init_script("localStorage.setItem('fake_rol', 'tecnico')")
            await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(700)
            if await pg.evaluate("document.body.classList.contains('navidad')"):
                an = await pg.evaluate("[...document.querySelectorAll('.cab .luces')].map(e => getComputedStyle(e).animationName)")
                assert an == ['titilar', 'titilar'], f'luces con reducir animaciones: {an}'
            print('OK luces con reducir animaciones'); await ctx.close()
            # Computador: más ancho y en columnas; celular sin cambios.
            for rol, ancho, esperado in [('supervisor', 1366, True), ('supervisor', 390, False), ('tecnico', 1366, True)]:
                ctx = await b.new_context(viewport={'width': ancho, 'height': 900})
                pg = await ctx.new_page()
                await pg.route('https://cdn.jsdelivr.net/**', lambda r: r.fulfill(body=FAKE, content_type='application/javascript'))
                await pg.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
                await pg.add_init_script(f"localStorage.setItem('fake_rol', '{rol}')")
                await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(700)
                w = await pg.evaluate("document.getElementById('app').getBoundingClientRect().width")
                wf = await pg.evaluate("parseFloat(getComputedStyle(document.getElementById('app'), '::before').width)")
                assert abs(wf - w) < 2, f'franja de {wf}px y app de {w}px'
                cols = await pg.evaluate("getComputedStyle(document.getElementById('lista')).gridTemplateColumns.split(' ').length")
                if esperado:
                    assert w > 900, f'{rol} {ancho}: app de {w}px'
                    assert cols >= 2, f'{rol} {ancho}: {cols} columnas'
                else:
                    assert w <= 480, f'celular cambió: {w}px'
                await pg.screenshot(path=f'{OUT}/{rol}-{ancho}.png')
                print('OK ancho', rol, ancho)
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()
    if fallas: print('\n'.join(fallas)); sys.exit(1)
    print('PANTALLAS OK')
asyncio.run(main())
