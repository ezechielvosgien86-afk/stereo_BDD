#!/usr/bin/env python3
"""v29 : duo du jour, coups de cœur en tête de pile, match, café et rendez-vous, sur téléphone émulé (Playwright).

    python3 dev/tests/test_duo.py      (STEREO_CHROME=/chemin/vers/chrome pour un autre Chromium)

Deux vrais comptes sur un serveur jetable (Tom puis Camille, comme la démo) :
1. la pile de Camille montre les 3 étapes et son duo du jour, choisi par les vecteurs de goûts : Tom, vrai compte d'un
   autre pays, avec son rang (« plus proche que N % des collègues ») ; aucun bouton pour écarter une personne ;
2. la fiche du duo propose « Swiper les coups de cœur de Tom » : ses œuvres aimées passent en tête de pile, avec le ruban ;
3. les aimer donne le match avec Tom, dont l'écran propose d'abord un café ;
4. le café part au serveur ; chez Tom, l'invitation remplace l'écran du match ; il accepte ;
5. les deux voient « C'est un rendez-vous ! » avec une question tirée de leurs œuvres communes et l'adresse de l'autre ;
6. chez un collègue fictif, le café est accepté tout seul, sans aucune adresse ; les notifications montrent les cafés.
Les boutons ✕ et ♥ restent au-dessus de la barre du bas (390 × 844).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_match_stats as T
from playwright.sync_api import sync_playwright


def main():
    d = tempfile.mkdtemp(prefix='stereo-duo-')
    shutil.copy(os.path.join(T.ROOT, 'server.py'), d)
    page = open(os.path.join(T.ROOT, 'stereo-prototype.html'), encoding='utf-8').read()
    open(os.path.join(d, 'stereo-prototype.html'), 'w', encoding='utf-8').write(page.replace('window.__cc={S,', 'window.__ev=s=>eval(s);window.__cc={S,', 1))
    port = T.free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    errors = []
    try:
        def up():
            try: return T.api(port, 'GET', '/health').get('ok')
            except OSError: return False
        T.until(up, 10, 0.1, 'serveur')
        tom, tid = T.account(port, 'tom.baker@mediawan.com', {'first': 'Tom', 'last': 'Baker', 'job': 'Producer', 'label': 'See-Saw Films', 'country': 'GB'}, T.TOM_FAVS)
        cam, cid = T.account(port, 'camille.durand@mediawan.com', {'first': 'Camille', 'last': 'Durand', 'job': 'J', 'label': 'Mediawan Group', 'country': 'FR'}, T.CAMILLE_FAVS)
        with sync_playwright() as p:
            exe = os.environ.get('STEREO_CHROME')
            b = p.chromium.launch(**({'executable_path': exe} if exe else {}))
            def open_as(tok):
                ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='fr-FR')
                ctx.add_init_script("try{if(!localStorage.getItem('stereo-tok'))localStorage.setItem('stereo-tok',%s);sessionStorage.setItem('enc-intro','1')}catch(e){}" % json.dumps(tok))
                ctx.route(re.compile(r'^(?!http://127\.0\.0\.1:%d/)' % port), lambda r: r.fulfill(status=200, content_type='image/png', body=T.PNG) if r.request.resource_type == 'image' else r.abort())
                pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e))); pg.goto('http://127.0.0.1:%d/' % port)
                pg.wait_for_function('!!(window.__cc && window.__cc.S.me && window.__cc.S.me.first && window.__cc.EMP.some(e => e.real))', polling=200, timeout=30000)
                return pg
            pt = open_as(tom); pc = open_as(cam)
            # 1. la pile, ses étapes et le duo
            pc.evaluate("location.hash = '#swipe'"); pc.wait_for_selector('#swdeck .sw-card'); pc.wait_for_timeout(700)
            st = pc.evaluate("""(() => { const ev = window.__ev, D = ev('S').duo, p = ev('emp')(D.id), duo = document.querySelector('#main .duo');
                const nav = document.querySelector('nav.side').getBoundingClientRect().top, btn = Math.max(...[...document.querySelectorAll('#swbtns .sw-b')].map(x => x.getBoundingClientRect().bottom));
                return {steps: [...document.querySelectorAll('.sw-steps li')].map(x => x.textContent), id: D.id, real: !!p.real, country: p.country, pct: D.pct,
                        line: duo && duo.querySelector('.duo-s').textContent, acts: duo ? [...duo.querySelectorAll('[data-act]')].length : -1, btnBottom: Math.round(btn), navTop: Math.round(nav)} })()""")
            assert st['steps'] == ['1Swipez', '2Match', '3Café'], 'étapes : %r' % st['steps']
            assert st['id'] == tid and st['real'] and st['country'] == 'GB', 'le duo de Camille doit être Tom (vrai compte, autre pays) : %r' % st
            assert isinstance(st['pct'], int) and 0 <= st['pct'] <= 99 and ('%d %%' % st['pct']) in st['line'], 'rang du duo : %r' % st
            assert st['acts'] == 0, 'le bandeau du duo ouvre sa fiche, rien d’autre (aucune personne écartée)'
            assert st['btnBottom'] <= st['navTop'], 'les boutons ✕ ♥ doivent rester au-dessus de la barre du bas : %r' % st
            # 2. fiche du duo → ses coups de cœur en tête de pile
            pc.click('#main .duo'); pc.wait_for_selector('#sheet .duo-sheet [data-act=duogo]'); pc.click('#sheet [data-act=duogo]'); pc.wait_for_timeout(800)
            top = pc.evaluate("(() => { const c = document.querySelector('#swdeck .sw-card:last-child'); return {w: c.dataset.w, rib: (c.querySelector('.sw-duo') || {}).textContent || ''} })()")
            tomliked = pc.evaluate("[...window.__ev('LIKED').get(%s)]" % json.dumps(tid))
            assert top['w'] in tomliked and top['rib'] == 'Coup de cœur de Tom · votre duo', 'tête de pile : %r' % top
            # 3. les aimer donne le match avec Tom, café en premier
            for _ in range(5):
                if pc.evaluate("!!document.querySelector('#swm:not([hidden]) .swm-c')"): break
                pc.evaluate("window.__ev('ACT').swlike()"); pc.wait_for_timeout(700)
            m = pc.evaluate("(() => { const el = document.querySelector('#swm:not([hidden])'); if (!el) return null; const b = el.querySelector('.swm-b .btn'); return {pid: el.dataset.pid, first: b && b.dataset.act, pct: !!el.querySelector('.duo-pct')} })()")
            assert m and m['pid'] == tid and m['first'] == 'meetask' and m['pct'], 'match avec Tom, café en premier : %r' % m
            # 4. le café part au serveur ; chez Tom, l'invitation remplace l'écran du match ; il accepte
            pc.click('#swm [data-act=meetask]')
            T.until(lambda: T.api(port, 'GET', '/state', None, tom)['meets'], 8, 0.2, 'café enregistré')
            pt.wait_for_function("!!document.querySelector('#swm:not([hidden]) [data-act=meetyes]')", polling=200, timeout=15000)
            assert pt.evaluate("document.querySelector('#swm .swm-h').textContent").startswith('Camille vous propose un café')
            pt.click('#swm [data-act=meetyes]')
            # 5. rendez-vous des deux côtés, avec l'adresse de l'autre et une question tirée des œuvres communes
            for x in (pt, pc): x.wait_for_function("!!document.querySelector('#swm:not([hidden]) .swm-ice')", polling=200, timeout=15000)
            rt, rc = (x.evaluate("(() => { const el = document.querySelector('#swm'); return {h: el.querySelector('.swm-h').textContent, mail: (el.querySelector('a[href^=mailto]') || {}).href || '', ice: el.querySelector('.swm-ice').textContent} })()") for x in (pt, pc))
            assert rt['h'] == rc['h'] == 'C’est un rendez-vous !', (rt, rc)
            assert rt['mail'].startswith('mailto:camille.durand%40mediawan.com') and rc['mail'].startswith('mailto:tom.baker%40mediawan.com'), (rt['mail'], rc['mail'])
            assert rc['ice'].startswith('Pour briser la glace'), rc
            assert T.api(port, 'GET', '/state', None, cam)['meets'][0]['st'] == 'yes'
            # 6. collègue fictif : accepté tout seul, jamais d'adresse ; notifications
            pc.evaluate("document.querySelector('#swm [data-act=swmclose].btn').click()")
            pc.wait_for_function("document.querySelector('#swm').hidden", polling=100, timeout=5000); pc.wait_for_timeout(300)
            fict = pc.evaluate("(() => { const ev = window.__ev; const e = ev('EMP').find(x => !x.real && ev('swCross')(ev('meObj')(), x)); ev('swRecord')({id: e.id, sh: ['f2', 'b3']}, 'f2'); ev('ACT').meetask(e.id); return e.id })()")
            try:  # attente par minuterie, pas par image : une page en arrière-plan peut ne plus recevoir d'images (requestAnimationFrame)
                pc.wait_for_function("!!document.querySelector('#swm:not([hidden]) .meet-fict')", polling=200, timeout=15000)
            except Exception:
                print('état au moment de l’échec :', pc.evaluate("""(() => { const ev = window.__ev, el = document.querySelector('#swm');
                    return JSON.stringify({swm: el && {hidden: el.hidden, cls: el.className, ds: Object.assign({}, el.dataset), h: (el.querySelector('.swm-h') || {}).textContent},
                                           file: ev('MEETQ'), cafes: ev('S').meets, vus: ev('S').meetSeen}) })()"""))
                raise
            f = pc.evaluate("(() => { const el = document.querySelector('#swm'); return {pid: el.dataset.pid, mail: !!el.querySelector('a[href^=mailto]'), st: window.__ev('meetOf')(el.dataset.pid).st} })()")
            assert f == {'pid': fict, 'mail': False, 'st': 'yes'}, 'collègue fictif : %r' % f
            pc.evaluate("document.querySelector('#swm [data-act=swmclose].btn').click(); location.hash = '#notifs'"); pc.wait_for_timeout(900)
            assert pc.evaluate("document.querySelectorAll('#app .nt [data-act=meetopen]').length") == 2, 'deux cafés dans les notifications'
            b.close()
    finally:
        proc.terminate(); proc.wait(); shutil.rmtree(d, ignore_errors=True)
    assert not errors, 'erreurs JavaScript : %s' % errors
    print('test_duo OK : 3 étapes, duo = Tom (vrai compte, autre pays, rang %d %%), ses coups de cœur en tête de pile, match avec café en premier, '
          'invitation chez Tom, rendez-vous des deux côtés avec l’adresse de l’autre, collègue fictif sans adresse, notifications, boutons au-dessus de la barre, 0 erreur JS' % st['pct'])


if __name__ == '__main__':
    main()
