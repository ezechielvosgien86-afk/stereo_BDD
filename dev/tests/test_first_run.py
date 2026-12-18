#!/usr/bin/env python3
"""v24 : premier lancement d'un testeur sur téléphone (390 px, navigateur en français), en mode serveur.

    python3 dev/tests/test_first_run.py      (Playwright ; STEREO_CHROME=/chemin/vers/chrome pour un autre Chromium)

Vérifie : la page s'ouvre en français ; l'exemple d'e-mail est en français ; le code affiché est déjà rempli ;
un toucher sur un favori ne reconstruit pas la grille ; l'invitation à la visite ne couvre pas la pile du jour ;
Tendances écrit « 31 % » ; le bouton de fermeture des fiches s'appelle « Fermer » ; le bandeau tient sur une ligne.
Un navigateur anglais reste en anglais, et un choix de langue déjà enregistré n'est jamais changé.
Serveur jetable (jamais le vrai stereo.db), Internet coupé, images remplacées.
"""
import json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PNG = bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010804000000b51c0c020000000b4944415478da636460000000060002308130cf0000000049454e44ae426082')


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def api(port, m, p, b=None, tok=None):
    r = urllib.request.Request('http://127.0.0.1:%d/api%s' % (port, p), method=m, data=json.dumps(b).encode() if b is not None else None,
                               headers={'Content-Type': 'application/json', **({'Authorization': 'Bearer ' + tok} if tok else {})})
    with urllib.request.urlopen(r, timeout=5) as x: return json.loads(x.read() or b'{}')


def new_page(browser, port, locale, errors, init=''):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale=locale)
    if init: ctx.add_init_script(init)
    ctx.route(re.compile(r'^(?!http://127\.0\.0\.1:%d/)' % port), lambda r: r.fulfill(status=200, content_type='image/png', body=PNG) if r.request.resource_type == 'image' else r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append('%s: %s' % (locale, e)))
    pg.goto('http://127.0.0.1:%d/' % port); pg.wait_for_function('window.__cc')
    return ctx, pg


def main():
    d = tempfile.mkdtemp(prefix='stereo-first-')
    for f in ('server.py', 'stereo-prototype.html'): shutil.copy(os.path.join(ROOT, f), d)
    port = free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    errors = []
    try:
        for _ in range(100):
            try: api(port, 'GET', '/health'); break
            except OSError: time.sleep(0.1)
        code = api(port, 'POST', '/auth/request', {'email': 'tom.baker@mediawan.com'})['code']
        tok = api(port, 'POST', '/auth/verify', {'email': 'tom.baker@mediawan.com', 'code': code})['token']
        api(port, 'PUT', '/me', {'first': 'Tom', 'last': 'Baker', 'job': 'Producer', 'label': 'See-Saw Films', 'country': 'GB'}, tok)
        with sync_playwright() as p:
            exe = os.environ.get('STEREO_CHROME')
            browser = p.chromium.launch(**({'executable_path': exe} if exe else {}))
            # un navigateur anglais reste en anglais ; une langue déjà choisie n'est jamais changée
            c1, en = new_page(browser, port, 'en-US', errors)
            assert en.evaluate('window.__cc.S.lang') == 'en', 'navigateur anglais : la page doit rester en anglais'
            c1.close()
            c2, kept = new_page(browser, port, 'fr-FR', errors, "try{localStorage.setItem('cc-proto-v1','{\"lang\":\"en\"}')}catch(e){}")
            assert kept.evaluate('window.__cc.S.lang') == 'en', 'un choix de langue enregistré ne doit pas changer'
            c2.close()

            ctx, pg = new_page(browser, port, 'fr-FR', errors)
            assert pg.evaluate('window.__cc.S.lang') == 'fr' and pg.evaluate('document.documentElement.lang') == 'fr', 'navigateur français : la page doit s’ouvrir en français'
            pg.wait_for_selector('#intro [data-act=enter]'); pg.click('#intro [data-act=enter]')
            pg.wait_for_selector('#em'); assert pg.get_attribute('#em', 'placeholder') == 'prenom.nom@mediawan.com'
            assert pg.get_attribute('#modal .close[data-act=close]', 'aria-label') == 'Fermer', 'bouton de fermeture des fiches'
            proto = pg.evaluate("""(() => { const p = document.querySelector('#proto'), r = document.createRange(); r.selectNodeContents(p);
                return {t: p.textContent, lines: new Set([...r.getClientRects()].map(x => Math.round(x.top))).size, cut: p.scrollWidth > p.clientWidth + 1} })()""")
            assert proto['t'].startswith('Prototype étudiant') and proto['lines'] == 1 and not proto['cut'], 'bandeau sur une ligne, entier : %r' % proto
            pg.fill('#em', 'lea.martin@mediawan.com'); pg.press('#em', 'Enter')
            pg.wait_for_selector('#cd')
            assert pg.input_value('#cd') == pg.evaluate('window.__cc.S.auth.code'), 'le code affiché doit être déjà rempli'
            pg.press('#cd', 'Enter')
            pg.wait_for_selector('#f-prof'); pg.fill('#pf3', 'Chargée de production'); pg.click('#f-prof button')
            pg.wait_for_selector('#favg [data-act=favpick]')
            pg.evaluate("document.querySelector('#favg').dataset.keep = '1'")
            first = pg.locator('#favg [data-act=favpick]').first; wid = first.get_attribute('data-id')
            first.click()
            st = pg.evaluate("""(() => { const c = document.querySelector('#app .login .card'); const b = document.querySelector('#favg [data-act=favpick][data-id="%s"]');
                return {keep: document.querySelector('#favg').dataset.keep, sel: b.classList.contains('sel'), pressed: b.getAttribute('aria-pressed'), strip: c.querySelectorAll('.favsel [data-act=favpick]').length,
                        count: c.querySelector('.xsearch').previousElementSibling.textContent, go: c.querySelector('.btn[data-act=favdone]:not(.ghost)').disabled, picks: window.__cc.S.favPick.length} })()""" % wid)
            assert st == {'keep': '1', 'sel': True, 'pressed': 'true', 'strip': 1, 'count': '1 sur 4', 'go': False, 'picks': 1}, 'toucher sur un favori : %r' % st
            pg.click('#app .favsel [data-act=favpick]')  # désélection depuis la bande
            st2 = pg.evaluate("[document.querySelectorAll('#app .favsel').length, document.querySelector('#favg [data-act=favpick]').classList.contains('sel'), document.querySelector('#app .btn[data-act=favdone]:not(.ghost)').disabled, document.querySelector('#favg').dataset.keep]")
            assert st2 == [0, False, True, '1'], 'désélection : %r' % st2
            for i in range(5): pg.locator('#favg [data-act=favpick]').nth(i).click()
            assert pg.evaluate('window.__cc.S.favPick.length') == 4, 'jamais plus de 4 favoris'
            pg.locator('[data-act=favdone]').first.click()
            pg.wait_for_selector('#intro [data-act=moodhome]', timeout=10000); pg.click('#intro [data-act=moodhome]')
            pg.wait_for_function("location.hash === '#swipe' && document.querySelector('#swdeck .sw-card')", timeout=10000)
            pg.wait_for_timeout(3500)
            assert not pg.is_visible('#t-inv'), "l'invitation ne doit pas couvrir la pile du jour"
            pg.evaluate("location.hash = '#home'")
            pg.wait_for_selector('#t-inv', timeout=5000)
            # mesurer après l'animation d'entrée (invin, 0,5 s, glisse depuis le bas) : pendant, le bas est encore décalé
            pg.wait_for_function("document.querySelector('#t-inv').getAnimations().every(a => a.playState === 'finished')", timeout=5000)
            inv = pg.evaluate("""(() => { const r = document.querySelector('#t-inv').getBoundingClientRect(), b = document.querySelector('#t-inv .btn'), n = document.querySelector('nav.side').getBoundingClientRect();
                return {bottom: Math.round(r.bottom), navTop: Math.round(n.top), cut: b.scrollWidth > b.clientWidth + 1, left: Math.round(r.left), right: Math.round(innerWidth - r.right)} })()""")
            assert inv['bottom'] <= inv['navTop'] and not inv['cut'], 'invitation au-dessus de la barre, bouton entier : %r' % inv
            pg.evaluate("location.hash = '#insights'"); pg.wait_for_timeout(900)
            big = pg.inner_text('#app')
            assert re.search('[0-9] %', big) and not re.search('[0-9]%', big), 'Tendances : « 31 % » avec espace insécable'
            ctx.close(); browser.close()
    finally:
        proc.terminate(); proc.wait(); shutil.rmtree(d, ignore_errors=True)
    assert not errors, 'erreurs JavaScript : %s' % errors
    print('test_first_run OK : français détecté, code prérempli, favoris sans reconstruction, invitation hors de la pile, « 31 % », « Fermer », bandeau sur une ligne, 0 erreur JS')


if __name__ == '__main__':
    main()
