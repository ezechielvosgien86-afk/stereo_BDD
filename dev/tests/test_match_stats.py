#!/usr/bin/env python3
"""v23 de bout en bout, en mode serveur : un match « En stéréo ! » part dans les réglages du compte avec son rang,
l'autre testeur le reçoit, et dev/stats.py le compte. Sert aussi de non-régression (swipe, match, Suivre, synchro).

    python3 dev/tests/test_match_stats.py      (Playwright ; STEREO_CHROME=/chemin/vers/chrome pour un autre Chromium)

Serveur jetable dans un dossier temporaire (jamais le vrai stereo.db), Internet coupé, images remplacées.
Scénario de la démo : Tom (Royaume-Uni) d'abord, puis Camille (France) qui aime ses cartes jusqu'au match.
"""
import base64, json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'dev'))
import stats  # noqa: E402

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=')
TOM_FAVS, CAMILLE_FAVS = ['f2', 'b3', 'g4', 'm5'], ['f8', 's6', 'b9', 'p3']


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def api(port, method, path, body=None, tok=None):
    req = urllib.request.Request('http://127.0.0.1:%d/api%s' % (port, path), method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json', **({'Authorization': 'Bearer ' + tok} if tok else {})})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read() or b'{}')


def account(port, email, profile, favs):
    code = api(port, 'POST', '/auth/request', {'email': email})['code']
    j = api(port, 'POST', '/auth/verify', {'email': email, 'code': code}); tok = j['token']
    api(port, 'PUT', '/me', profile, tok)
    for w in favs: api(port, 'POST', '/posts', {'work': w, 'status': 'done', 'rating': 5, 'vis': 'all', 'fav': True}, tok)
    return tok, j['user']['id']


def until(fn, timeout=15, step=0.25, what=''):
    t0 = time.time()
    while time.time() - t0 < timeout:
        v = fn()
        if v: return v
        time.sleep(step)
    raise AssertionError('délai dépassé : ' + what)


def swstat(port, tok):
    return (api(port, 'GET', '/state', tok=tok)['me'].get('prefs') or {}).get('swStat') or {}


def open_page(browser, port, tok, errors, name):
    ctx = browser.new_context(viewport={'width': 1280, 'height': 860})
    ctx.add_init_script("""try{if(!localStorage.getItem('stereo-tok'))localStorage.setItem('stereo-tok',%s);
      if(!localStorage.getItem('cc-proto-v1'))localStorage.setItem('cc-proto-v1','{"lang":"fr"}');sessionStorage.setItem('enc-intro','1')}catch(e){}""" % json.dumps(tok))

    def route(r):  # Internet coupé : images neutres, le reste refusé
        if r.request.resource_type == 'image': return r.fulfill(status=200, content_type='image/png', body=PNG)
        return r.abort()
    # Seules les URL externes passent par Python : avec l'API synchrone, une requête interceptée attend que le test
    # rappelle Playwright, et un appel à l'API locale resterait suspendu pendant les attentes du test.
    ctx.route(re.compile(r'^(?!http://127\.0\.0\.1:%d/)' % port), route)
    page = ctx.new_page()
    page.on('pageerror', lambda e: errors.append('%s: %s' % (name, e)))
    page.goto('http://127.0.0.1:%d/' % port)
    page.wait_for_function('window.__cc && window.__cc.S.me && window.__cc.S.me.first && window.__cc.EMP.some(e => e.real)', timeout=20000)
    return page


def main():
    d = tempfile.mkdtemp(prefix='stereo-e2e-')
    for f in ('server.py', 'stereo-prototype.html'): shutil.copy(os.path.join(ROOT, f), d)
    port = free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    errors = []
    try:
        def up():
            try: return api(port, 'GET', '/health').get('ok')
            except OSError: return False
        until(up, 10, 0.1, 'serveur')
        tom, tom_id = account(port, 'tom.baker@mediawan.com', {'first': 'Tom', 'last': 'Baker', 'job': 'Producer', 'label': 'See-Saw Films', 'country': 'GB'}, TOM_FAVS)
        cam, cam_id = account(port, 'camille.durand@mediawan.com', {'first': 'Camille', 'last': 'Durand', 'job': 'Junior Data Analyst', 'label': 'Mediawan Group', 'country': 'FR'}, CAMILLE_FAVS)
        with sync_playwright() as p:
            exe = os.environ.get('STEREO_CHROME')
            browser = p.chromium.launch(**({'executable_path': exe} if exe else {}))
            pt = open_page(browser, port, tom, errors, 'Tom')  # Tom est en ligne, comme dans la démo (deux fenêtres)
            pc = open_page(browser, port, cam, errors, 'Camille')
            pc.evaluate("location.hash = '#swipe'")
            pc.wait_for_selector('#swdeck .sw-card', timeout=10000)
            assert pc.evaluate('window.__cc.S.sw.ids.some(w => %s.includes(w))' % json.dumps(TOM_FAVS)), 'la pile de Camille doit contenir les favoris de Tom'
            likes = 0
            for _ in range(15):
                pc.wait_for_function("!document.querySelector('#swdeck .sw-card.out')", timeout=5000)
                pc.keyboard.press('ArrowRight'); likes += 1
                try:
                    pc.wait_for_selector('#swm.on', timeout=1800); break
                except Exception:
                    pass
            assert pc.is_visible('#swm.on'), 'aucun match après %d J’aime' % likes
            title = pc.inner_text('#swm')
            assert 'En stéréo\u00a0!' in title, 'titre du match sans espace insécable : %r' % title[:80]
            m = pc.evaluate('window.__cc.S.sw.m')
            assert tom_id in m, 'le premier match doit être Tom (vrais comptes d’abord) : %r' % list(m)
            assert m[tom_id]['k'] == likes and m[tom_id]['n'] == likes, 'rang du match : %r après %d J’aime' % (m[tom_id], likes)
            pc.click('#swm [data-act=swmfol]')
            st = until(lambda: (lambda s: s if any(r[0] == tom_id for r in s.get('m', [])) else None)(swstat(port, cam)), 15, 0.5, 'swStat de Camille sur le serveur')
            row = next(r for r in st['m'] if r[0] == tom_id)
            assert row[2] == likes and row[3] == likes and row[4] == 0, row
            try:
                until(lambda: [cam_id, tom_id] in [f[:2] for f in api(port, 'GET', '/state', tok=cam)['follows']], 10, 0.5, 'abonnement Camille → Tom')
            except AssertionError:
                raise AssertionError('abonnement Camille → Tom absent : bouton %r, S.myFollows %r, serveur %r' % (
                    pc.inner_text('#swm [data-act=swmfol]'), pc.evaluate('window.__cc.S.myFollows'), api(port, 'GET', '/state', tok=cam)['follows']))

            pt.wait_for_selector('#swm.on', timeout=15000)  # environ 3 s plus tard chez Tom
            assert 'Camille' in pt.inner_text('#swm'), 'Tom doit voir « En stéréo ! » avec Camille'
            st_t = until(lambda: (lambda s: s if any(r[0] == cam_id for r in s.get('m', [])) else None)(swstat(port, tom)), 15, 0.5, 'swStat de Tom')
            row_t = next(r for r in st_t['m'] if r[0] == cam_id)
            assert row_t[2] == 0 and row_t[4] == 1, 'match reçu par Tom avant tout swipe : %r' % row_t
            browser.close()
    finally:
        proc.terminate(); proc.wait()
    try:
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            r = stats.main(['--db', os.path.join(d, 'stereo.db'), '--page', os.path.join(d, 'stereo-prototype.html'), '--json'])
        mm = r['matchs']
        assert r['testeurs'] == 2 and mm['testeurs_mesures'] == 2, r
        assert (mm['match_des_la_1re_pile']['x'], mm['match_des_la_1re_pile']['n']) == (2, 2), mm
        assert mm['matchs'] == 2 and mm['avec_vrais_comptes'] == 2 and mm['recus'] == 1, mm
        assert (mm['suivis_dun_abonnement']['x'], mm['suivis_dun_abonnement']['n']) == (1, 2), mm
        assert r['swipe']['swipes'] == likes, r['swipe']
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert not errors, 'erreurs JavaScript : %s' % errors
    print('test_match_stats OK : match Camille–Tom au %de J’aime, reçu chez Tom, compté par stats.py (2/2 dès la 1re pile), 0 erreur JS' % likes)


if __name__ == '__main__':
    main()
