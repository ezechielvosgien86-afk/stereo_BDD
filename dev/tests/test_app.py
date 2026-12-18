#!/usr/bin/env python3
"""v30 : Stereo s'installe comme une appli (icône sur l'écran d'accueil, plein écran), sans rien mettre en ligne.

    python3 dev/tests/test_app.py      (STEREO_CHROME=/chemin/vers/chrome pour un autre Chromium)

Sur un serveur jetable (copie du dossier, jamais le vrai stereo.db) :
1. le manifeste se lit sans erreur et Chrome juge l'appli installable (seule réserve : la fenêtre de test est privée) ;
   icônes 192 et 512 aux bonnes dimensions, icône « maskable », démarrage sur « / » en plein écran ;
2. chaque écran de lancement iPhone a exactement la taille annoncée par sa media query ;
3. sur un ordinateur : lien « Installer l'appli » dans la colonne de droite, fiche avec les étapes ordinateur ;
4. sur un iPhone dans Safari : bandeau juste sous le duo, fiche avec les 3 étapes iOS, « Masquer » tient après un
   rechargement, bouton dans le profil ;
5. dans l'appli installée (iPhone 14, barre d'accueil de 34 px simulée) : plein écran (viewport-fit=cover), barre du bas
   au-dessus de la barre d'accueil, plus aucune invitation à installer, la fiche dit « Vous êtes dans l'appli » ;
6. la pile tient sur l'écran : carte et boutons ✕ ♥ au-dessus de la barre du bas, de 647 à 873 px de haut
   (Safari barre déployée ou repliée, appli installée, Android) ;
7. aucune erreur JavaScript.
"""
import json, os, re, shutil, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_match_stats as T
from playwright.sync_api import sync_playwright

IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
ANDROID = 'Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36'


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    assert head[:8] == b'\x89PNG\r\n\x1a\n', '%s n’est pas un PNG' % path
    return struct.unpack('>II', head[16:24])


def main():
    d = tempfile.mkdtemp(prefix='stereo-app-')
    shutil.copy(os.path.join(T.ROOT, 'server.py'), d)
    shutil.copytree(os.path.join(T.ROOT, 'app'), os.path.join(d, 'app'))
    page = open(os.path.join(T.ROOT, 'stereo-prototype.html'), encoding='utf-8').read()
    open(os.path.join(d, 'stereo-prototype.html'), 'w', encoding='utf-8').write(page.replace('window.__cc={S,', 'window.__ev=s=>eval(s);window.__cc={S,', 1))
    # 2. écrans de lancement : taille du PNG = largeur × densité, hauteur × densité de la media query
    splash = re.findall(r'<link rel="apple-touch-startup-image" media="screen and \(device-width:(\d+)px\) and \(device-height:(\d+)px\) and \(-webkit-device-pixel-ratio:(\d)\) and \(orientation:portrait\)" href="/app/([a-z0-9-]+\.png)">', page)
    assert len(splash) >= 10, 'écrans de lancement iPhone : %d' % len(splash)
    for w, h, r, f in splash:
        assert png_size(os.path.join(d, 'app', f)) == (int(w) * int(r), int(h) * int(r)), f
    port = T.free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    errors = []
    try:
        def up():
            try: return T.api(port, 'GET', '/health').get('ok')
            except OSError: return False
        T.until(up, 10, 0.1, 'serveur')
        T.account(port, 'tom.baker@mediawan.com', {'first': 'Tom', 'last': 'Baker', 'job': 'Producer', 'label': 'See-Saw Films', 'country': 'GB'}, T.TOM_FAVS)
        cam, _ = T.account(port, 'camille.durand@mediawan.com', {'first': 'Camille', 'last': 'Durand', 'job': 'J', 'label': 'Mediawan Group', 'country': 'FR'}, T.CAMILLE_FAVS)
        with sync_playwright() as p:
            exe = os.environ.get('STEREO_CHROME')
            b = p.chromium.launch(**({'executable_path': exe} if exe else {}))

            def open_as(vp, ua=None, app=False, bottom=0):
                kw = dict(viewport=vp, locale='fr-FR', device_scale_factor=1)
                if ua: kw.update(user_agent=ua, is_mobile=True, has_touch=True)
                ctx = b.new_context(**kw)
                ctx.add_init_script("try{if(!localStorage.getItem('stereo-tok'))localStorage.setItem('stereo-tok',%s);sessionStorage.setItem('enc-intro','1')}catch(e){}" % json.dumps(cam))
                if app:  # ouvert depuis l'écran d'accueil d'un iPhone
                    ctx.add_init_script("Object.defineProperty(Navigator.prototype,'standalone',{get:()=>true,configurable:true})")
                ctx.route(re.compile(r'^(?!http://127\.0\.0\.1:%d/)' % port), lambda r: r.fulfill(status=200, content_type='image/png', body=T.PNG) if r.request.resource_type == 'image' else r.abort())
                pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
                cdp = ctx.new_cdp_session(pg)
                if bottom: cdp.send('Emulation.setSafeAreaInsetsOverride', {'insets': {'top': 0, 'bottom': bottom, 'left': 0, 'right': 0}})
                pg.goto('http://127.0.0.1:%d/' % port)
                pg.wait_for_function('!!(window.__cc && window.__cc.S.me && window.__cc.S.me.first && window.__cc.EMP.some(e => e.real))', polling=200, timeout=30000)
                return ctx, pg, cdp

            def go(pg, view):
                pg.evaluate("location.hash = '#%s'" % view)
                pg.wait_for_function("window.__ev('S').view === %s" % json.dumps('person' if view == 'profile' else view), polling=200, timeout=10000)
                pg.wait_for_timeout(500)

            # 1 et 3. ordinateur
            ctx, pg, cdp = open_as({'width': 1280, 'height': 800})
            man = cdp.send('Page.getAppManifest')
            assert man['url'].endswith('/app/manifest.webmanifest') and not man.get('errors'), man.get('errors')
            m = json.loads(man['data'])
            assert m['start_url'] == '/' and m['display'] == 'standalone' and m['short_name'] == 'Stereo', m
            sizes = {(i['sizes'], i.get('purpose', 'any')) for i in m['icons']}
            assert {('192x192', 'any'), ('512x512', 'any'), ('512x512', 'maskable')} <= sizes, sizes
            for i in m['icons']:
                n = int(i['sizes'].split('x')[0])
                assert png_size(os.path.join(d, i['src'].lstrip('/'))) == (n, n), i
            try:
                errs = {e['errorId'] for e in cdp.send('Page.getInstallabilityErrors')['installabilityErrors']}
                assert errs <= {'in-incognito'}, 'Chrome ne juge pas l’appli installable : %s' % errs
            except Exception as e:
                if 'installabilityErrors' in str(e) or 'installable' in str(e): raise
            go(pg, 'home')
            assert pg.evaluate("!!document.querySelector('.rail [data-act=inst]')"), 'lien « Installer l’appli » dans la colonne de droite'
            assert not pg.evaluate("!!document.querySelector('.inst-ban')"), 'pas de bandeau sur un ordinateur'
            pg.click('.rail [data-act=inst]'); pg.wait_for_selector('#sheet .inst')
            desk = pg.evaluate("[document.querySelector('#sheet .inst h2').textContent, document.querySelector('#sheet .inst > .inst-steps').textContent, document.querySelectorAll('#sheet .inst-more .inst-steps').length]")
            assert desk[0] == 'Stereo en appli' and 'Chrome ou Edge' in desk[1] and desk[2] == 3, desk
            ctx.close()

            # 4. iPhone dans Safari (barre déployée : 664 px de haut)
            ctx, pg, _ = open_as({'width': 390, 'height': 664}, IPHONE)
            go(pg, 'home')
            top = pg.evaluate("[...document.querySelector('#main').children].slice(0, 2).map(e => e.classList[0])")
            assert top == ['duo', 'inst-ban'], 'bandeau juste sous le duo : %r' % top
            pg.click('#main .inst-ban [data-act=inst]'); pg.wait_for_selector('#sheet .inst')
            steps = pg.evaluate("[...document.querySelectorAll('#sheet .inst > .inst-steps li')].map(l => l.textContent.trim())")
            assert len(steps) == 3 and steps[0].startswith('Touchez Partager') and 'Sur l’écran d’accueil' in steps[1], steps
            pg.evaluate("document.querySelector('#modal .close').click()")
            pg.click('#main .inst-ban [data-act=instx]')
            pg.reload(); pg.wait_for_function('!!(window.__cc && window.__cc.S.me && window.__cc.S.me.first)', polling=200, timeout=30000)
            go(pg, 'home')
            assert not pg.evaluate("!!document.querySelector('.inst-ban')"), '« Masquer » doit tenir après un rechargement'
            go(pg, 'profile')
            assert pg.evaluate("(document.querySelector('.prof-b [data-act=inst]') || {}).textContent") == 'Installer l’appli'
            ctx.close()

            # 5. appli installée sur un iPhone 14 : 844 px moins la barre d'état opaque (47), barre d'accueil de 34 px
            ctx, pg, _ = open_as({'width': 390, 'height': 797}, IPHONE, app=True, bottom=34)
            go(pg, 'swipe'); pg.wait_for_selector('#swdeck .sw-card')
            a = pg.evaluate("""(() => { const nav = document.querySelector('nav.side').getBoundingClientRect();
                return {app: document.documentElement.classList.contains('app'), vp: document.querySelector('meta[name=viewport]').content,
                        gap: Math.round(innerHeight - nav.bottom), inst: document.querySelectorAll('[data-act=inst], .inst-ban').length} })()""")
            assert a['app'] and 'viewport-fit=cover' in a['vp'], a
            assert a['gap'] >= 34, 'la barre du bas doit rester au-dessus de la barre d’accueil : %r' % a
            assert a['inst'] == 0, 'plus d’invitation à installer dans l’appli : %r' % a
            pg.evaluate("window.__ev('instSheet')()"); pg.wait_for_selector('#sheet .inst-ok')
            assert pg.evaluate("document.querySelector('#sheet .inst-ok').textContent") == 'Vous êtes dans l’appli.'
            ctx.close()

            # 6. la pile tient sur l'écran
            fits = []
            for name, w, h, ua, app, bottom in [('iPhone SE, appli', 375, 647, IPHONE, True, 0), ('iPhone 14, Safari', 390, 664, IPHONE, False, 0),
                                                ('iPhone 14, Safari barre repliée', 390, 745, IPHONE, False, 0), ('iPhone 14, appli', 390, 797, IPHONE, True, 34),
                                                ('iPhone Pro Max, Safari', 430, 740, IPHONE, False, 0), ('iPhone Pro Max, appli', 430, 873, IPHONE, True, 34),
                                                ('Android, Chrome', 412, 780, ANDROID, False, 0)]:
                ctx, pg, _ = open_as({'width': w, 'height': h}, ua, app=app, bottom=bottom)
                go(pg, 'swipe'); pg.wait_for_selector('#swdeck .sw-card'); pg.wait_for_timeout(300)
                r = pg.evaluate("""(() => { const nav = document.querySelector('nav.side').getBoundingClientRect().top;
                    const btn = Math.max(...[...document.querySelectorAll('#swbtns .sw-b')].map(x => x.getBoundingClientRect().bottom));
                    return {card: Math.round(document.querySelector('#swdeck').getBoundingClientRect().height), over: Math.round(btn - nav)} })()""")
                assert r['over'] <= 0 and r['card'] >= 200, '%s : carte %d px, boutons cachés de %d px' % (name, r['card'], r['over'])
                fits.append('%s %d px' % (name.split(',')[1].strip() if 'iPhone 14' in name else name, r['card']))
                ctx.close()
            b.close()
    finally:
        proc.terminate(); proc.wait(); shutil.rmtree(d, ignore_errors=True)
    assert not errors, 'erreurs JavaScript : %s' % errors
    print('test_app OK : manifeste sans erreur et installable, icônes et %d écrans de lancement aux bonnes tailles, guide par appareil, '
          '« Masquer » mémorisé, appli en plein écran au-dessus de la barre d’accueil, pile qui tient sur 7 écrans de téléphone, 0 erreur JS' % len(splash))


if __name__ == '__main__':
    main()
