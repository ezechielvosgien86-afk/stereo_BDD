#!/usr/bin/env python3
"""v25-v26 : bandes-annonces vérifiées, carte du dessus qui joue, et règle des 10 s, avec un faux lecteur YouTube strict
(aucun réseau).

    python3 dev/tests/test_trailers.py      (Playwright ; STEREO_CHROME=/chemin/vers/chrome pour un autre Chromium)

Vérifie : la carte du dessus de la pile monte le lecteur avec l'identifiant vérifié de son œuvre ; glisser la carte met
la vidéo en pause (sans la détruire) et elle reprend si la carte revient ; la synchro qui ajoute des cartes ne coupe
jamais la bande-annonce en cours ; un aperçu terminé repart (pas d'écran de fin YouTube) ; règle des 10 s : une vidéo
de 20 s part de 0 (le saut de 14 s n'en laisserait que 6), une vidéo de 8 s n'est jamais affichée (aperçu comme fiche),
une vidéo Steam de moins de 10 s est retirée ; les cartes musique ont « Écouter un extrait » ; la fiche de Parasite joue
la bande-annonce de NEON (plus le film payant de YouTube Movies) ; une œuvre en images seules (YTF) n'ouvre jamais de
lecteur ; aucune donnée de bande-annonce ne pointe vers un identifiant connu comme payant ; v27 : au chargement, aucune
vidéo n'est partagée par deux œuvres, et un doublon injecté est retiré à la seconde œuvre (la première la garde).
"""
import json, os, re, shutil, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_match_stats as T
from playwright.sync_api import sync_playwright

FAKE_YT = """window.__yt={made:[],destroyed:0,dur:{},late:{},seeks:[],paused:[],plays:[],inst:{},end(v){const p=this.inst[v];if(p&&!p.dead)p.o.events.onStateChange({data:0,target:p})}};
window.YT={Player:function(el,o){const f=document.createElement('iframe');f.className='fake-yt';f.dataset.v=o.videoId;el.replaceWith(f);
  this.f=f;this.o=o;window.__yt.made.push(o.videoId);window.__yt.inst[o.videoId]=this;const me=this;
  setTimeout(()=>{if(me.dead)return;try{o.events.onReady({target:me})}catch(e){}setTimeout(()=>{if(me.dead)return;try{o.events.onStateChange({data:1,target:me})}catch(e){}setTimeout(()=>{me.playing=true},100)},30)},30)}};
window.YT.Player.prototype={mute(){},unMute(){},playVideo(){window.__yt.plays.push(this.o.videoId)},pauseVideo(){window.__yt.paused.push(this.o.videoId)},setVolume(){},
  seekTo(t){window.__yt.seeks.push([this.o.videoId,t])},isMuted(){return true},getVolume(){return 0},getPlayerState(){return 1},getIframe(){return this.f},
  getDuration(){if(window.__yt.late[this.o.videoId]&&!this.playing)return 0;const d=window.__yt.dur[this.o.videoId];return d==null?120:d},  /* late : durée connue juste après le début, comme chez YouTube */
  destroy(){if(this.dead)return;this.dead=true;window.__yt.destroyed++;this.f&&this.f.remove()}};"""


def main():
    page = open(os.path.join(T.ROOT, 'stereo-prototype.html'), encoding='utf-8').read()
    YT = json.loads(re.search(r'const YT=(\{.*?\});', page).group(1)); YTF = json.loads(re.search(r'const YTF=(\{.*?\});', page).group(1))
    assert YT['f1'] == 'isOGD_7hNIY', 'Parasite doit jouer la bande-annonce de NEON, pas le film payant'
    assert 'oiF1dHVcqM8' not in page, "l'ancien identifiant payant de Parasite ne doit plus servir"
    assert len(YT) >= 60 and len(YTF) >= 600, (len(YT), len(YTF))
    d = tempfile.mkdtemp(prefix='stereo-trailers-')
    shutil.copy(os.path.join(T.ROOT, 'server.py'), d)
    open(os.path.join(d, 'stereo-prototype.html'), 'w', encoding='utf-8').write(page.replace('window.__cc={S,', 'window.__ev=s=>eval(s);window.__cc={S,', 1))
    port = T.free_port()
    import subprocess
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    errors, ytimg = [], []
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
            ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='fr-FR')
            ctx.add_init_script(FAKE_YT + "try{if(!localStorage.getItem('stereo-tok'))localStorage.setItem('stereo-tok',%s);sessionStorage.setItem('enc-intro','1')}catch(e){}" % json.dumps(cam))

            def route(r):
                if 'i.ytimg.com/vi/' in r.request.url: ytimg.append(r.request.url)
                if r.request.url.startswith('https://www.youtube.com/iframe_api'):  # comme le vrai script : annonce que l'API est prête
                    return r.fulfill(status=200, content_type='text/javascript', body='window.onYouTubeIframeAPIReady&&window.onYouTubeIframeAPIReady()')
                if r.request.resource_type == 'image': return r.fulfill(status=200, content_type='image/png', body=T.PNG)
                return r.abort()
            ctx.route(re.compile(r'^(?!http://127\.0\.0\.1:%d/)' % port), route)
            pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.goto('http://127.0.0.1:%d/' % port)
            pg.wait_for_function('window.__cc && window.__cc.S.me && window.__cc.S.me.first && window.__cc.EMP.some(e => e.real)', timeout=20000)
            pg.evaluate("location.hash = '#swipe'"); pg.wait_for_selector('#swdeck .sw-card')
            # 1. trouver une carte avec une vidéo, vérifier le lecteur monté sur la carte du dessus
            seen_music, played, first = False, [], None
            for _ in range(14):
                pg.wait_for_timeout(1500)
                info = pg.evaluate("""(() => { const c = document.querySelector('#swdeck .sw-card:last-child'); if (!c) return null; const ev = window.__ev, w = ev('work')(c.dataset.w);
                    return {id: w.id, type: w.type, yt: ev('ytOf')(w), steam: !!ev('STEAM')[w.id], vid: !!c.querySelector('.sw-vid'), play: !!c.querySelector('.sw-play'),
                            frame: (c.querySelector('.sw-vid iframe.fake-yt') || {}).dataset?.v || ''} })()""")
                if not info: break
                if first is None: first = info
                if info['type'] in ('music', 'podcast', 'book'):
                    assert info['play'] and not info['vid'], 'carte %s : bouton « Écouter » attendu, pas de vidéo : %r' % (info['type'], info)
                    seen_music = True
                if info['yt'] and not info['steam']:
                    T.until(lambda: pg.evaluate("!!document.querySelector('#swdeck .sw-card:last-child .sw-vid iframe.fake-yt')"), 6, 0.2, 'lecteur sur la carte')
                    v = pg.evaluate("document.querySelector('#swdeck .sw-card:last-child .sw-vid iframe.fake-yt').dataset.v")
                    assert v == info['yt'], 'la carte joue %s au lieu de %s' % (v, info['yt'])
                    if not played:  # première carte vidéo : la synchro ne la coupe pas, et un aperçu terminé repart
                        pg.evaluate("document.querySelector('#swdeck .sw-card:last-child .sw-vid iframe.fake-yt').dataset.mark = 'keep'")
                        d0, m0 = pg.evaluate('[window.__yt.destroyed, window.__yt.made.length]')
                        added = pg.evaluate("""(() => { const ev = window.__ev, s = ev('swToday')(), have = new Set(s.ids.concat(Object.keys(s.v)));
                            const w = Object.keys(ev('YT')).find(k => !have.has(k) && ev('work')(k)); s.ids.splice(s.i + 1, 0, w); ev('swPaint')(); return w })()""")
                        assert pg.evaluate("!!document.querySelector('#swdeck .sw-card:last-child iframe.fake-yt[data-mark=keep]')"), 'la synchro ne doit pas couper la bande-annonce en cours'
                        assert pg.evaluate("document.querySelector('#swdeck .sw-card:nth-last-child(2)').dataset.w") == added, 'la carte ajoutée doit passer juste sous celle du dessus'
                        assert pg.evaluate('[window.__yt.destroyed, window.__yt.made.length]') == [d0, m0], 'la synchro ne doit ni détruire ni recréer de lecteur'
                        k0, p0 = pg.evaluate('[window.__yt.seeks.length, window.__yt.plays.length]')
                        pg.evaluate('window.__yt.end(%s)' % json.dumps(info['yt']))
                        assert pg.evaluate('[window.__yt.seeks.slice(%d), window.__yt.plays.slice(%d)]' % (k0, p0)) == [[[info['yt'], 14]], [info['yt']]], 'un aperçu terminé doit repartir à 14 s'
                        pg.evaluate('window.__yt.end(%s)' % json.dumps(info['yt']))  # deux fins coup sur coup : pas de boucle folle
                        assert pg.evaluate('window.__yt.seeks.length') == k0 + 1, 'une vidéo qui finit aussitôt relancée ne doit pas tourner en boucle'
                    d0, p0 = pg.evaluate('[window.__yt.destroyed, window.__yt.plays.length]')
                    pg.evaluate("(() => { const c = document.querySelector('#swdeck .sw-card:last-child'); c.classList.add('drag'); document.dispatchEvent(new PointerEvent('pointermove', {bubbles: true, buttons: 1})) })()")
                    pg.wait_for_timeout(150)
                    st = pg.evaluate("({vid: !!document.querySelector('#swdeck .sw-card:last-child .sw-vid iframe.fake-yt'), held: !!document.querySelector('#swdeck .sw-vid.held'), paused: window.__yt.paused.slice(-1)[0] || '', d: window.__yt.destroyed})")
                    assert st == {'vid': True, 'held': True, 'paused': info['yt'], 'd': d0}, 'glisser doit mettre la vidéo en pause, pas la couper : %r' % st
                    pg.evaluate("(() => { const c = document.querySelector('#swdeck .sw-card:last-child'); c.classList.remove('drag'); c.dispatchEvent(new PointerEvent('pointerup', {bubbles: true})) })()")
                    pg.wait_for_timeout(700)
                    st = pg.evaluate("({held: !!document.querySelector('#swdeck .sw-vid.held'), plays: window.__yt.plays.slice(%d)})" % p0)
                    assert not st['held'] and info['yt'] in st['plays'], 'la carte revenue au centre doit reprendre sa bande-annonce : %r' % st
                    played.append(info['id'])
                if len(played) >= 2 and seen_music: break
                pg.evaluate("window.__ev('ACT').swno()")
            assert played, 'aucune carte de la pile n’a joué de bande-annonce'
            if first['yt'] and not first['steam']: assert played[0] == first['id'], 'la première carte doit jouer dès l’affichage : %r' % played
            # 1 bis. l'écran « En stéréo ! » joue en fond la bande-annonce d'une œuvre commune, et l'arrête à la fermeture
            pg.evaluate("window.__ev('swRecord')({id: 'e5', sh: ['f2', 'b3']}, 'f2'); window.__ev('swMatchShow')('e5')")
            T.until(lambda: pg.evaluate("(document.querySelector('#swm .swm-vid iframe.fake-yt') || {}).dataset?.v || ''") == YT['f2'], 6, 0.2, 'bande-annonce sur l’écran de match')
            d1 = pg.evaluate('window.__yt.destroyed'); pg.click('#swm [data-act=swmclose].btn'); pg.wait_for_timeout(400)
            assert not pg.evaluate("!!document.querySelector('#swm .swm-vid')") and pg.evaluate('window.__yt.destroyed') > d1, 'la vidéo du match doit s’arrêter à la fermeture'
            # 1 ter. règle des 10 s : 20 s → départ à 0 au lieu de 14 ; 8 s → jamais affichée (aperçu comme fiche)
            films = [k for k in YT if k.startswith('f') and k not in ('f1', 'f2')][:5]
            mid, short, short_big, late_mid, late_short = (YT[k] for k in films)
            assert pg.evaluate("['e6', 'e7', 'e8', 'e9'].every(i => !!window.__ev('emp')(i))"), 'collègues fictifs e6 à e9 attendus'
            pg.evaluate('window.__yt.dur[%s] = 20; window.__yt.dur[%s] = 8; window.__yt.dur[%s] = 8' % (json.dumps(mid), json.dumps(short), json.dumps(short_big)))
            pg.evaluate("window.__ev('swRecord')({id: 'e6', sh: [%s, 'b3']}, %s); window.__ev('swMatchShow')('e6')" % (json.dumps(films[0]), json.dumps(films[0])))
            T.until(lambda: pg.evaluate("!!document.querySelector('#swm .swm-vid .ytw.on')"), 6, 0.2, 'aperçu de 20 s affiché')
            assert [mid, 0] in pg.evaluate('window.__yt.seeks'), 'une vidéo de 20 s doit partir de 0 (le saut de 14 s ne laisserait que 6 s)'
            pg.click('#swm [data-act=swmclose].btn'); pg.wait_for_timeout(400)
            pg.evaluate("window.__ev('swRecord')({id: 'e7', sh: [%s, 'b3']}, %s); window.__ev('swMatchShow')('e7')" % (json.dumps(films[1]), json.dumps(films[1])))
            T.until(lambda: short in pg.evaluate('window.__yt.made'), 6, 0.2, 'lecteur de la vidéo de 8 s créé')
            pg.wait_for_timeout(400)
            st = pg.evaluate("({ytw: !!document.querySelector('#swm .swm-vid .ytw'), cls: (document.querySelector('#swm .swm-vid') || {}).className || '', short: window.__ev('TRSHORT').has(%s)})" % json.dumps(short))
            assert not st['ytw'] and 'has-vid' not in st['cls'] and st['short'], 'une vidéo de 8 s ne doit jamais s’afficher : %r' % st
            pg.click('#swm [data-act=swmclose].btn'); pg.wait_for_timeout(400)
            # durée connue seulement après le début de la lecture (cas réel YouTube) : la règle s'applique avant l'affichage
            pg.evaluate('Object.assign(window.__yt.dur, {%s: 20, %s: 8}); Object.assign(window.__yt.late, {%s: true, %s: true})' % ((json.dumps(late_mid), json.dumps(late_short)) * 2))
            pg.evaluate("window.__ev('swRecord')({id: 'e8', sh: [%s, 'b3']}, %s); window.__ev('swMatchShow')('e8')" % (json.dumps(films[3]), json.dumps(films[3])))
            T.until(lambda: pg.evaluate("!!document.querySelector('#swm .swm-vid .ytw.on')"), 6, 0.2, 'aperçu de 20 s (durée tardive) affiché')
            assert [late_mid, 0] in pg.evaluate('window.__yt.seeks'), 'durée tardive : la vidéo de 20 s doit quand même partir de 0'
            pg.click('#swm [data-act=swmclose].btn'); pg.wait_for_timeout(400)
            pg.evaluate("window.__ev('swRecord')({id: 'e9', sh: [%s, 'b3']}, %s); window.__ev('swMatchShow')('e9')" % (json.dumps(films[4]), json.dumps(films[4])))
            T.until(lambda: late_short in pg.evaluate('window.__yt.made'), 6, 0.2, 'lecteur de la vidéo de 8 s (durée tardive)')
            pg.wait_for_timeout(800)
            st = pg.evaluate("({ytw: !!document.querySelector('#swm .swm-vid .ytw'), cls: (document.querySelector('#swm .swm-vid') || {}).className || '', short: window.__ev('TRSHORT').has(%s)})" % json.dumps(late_short))
            assert not st['ytw'] and 'has-yt' not in st['cls'] and st['short'], 'durée tardive : une vidéo de 8 s ne doit jamais s’afficher, même un instant : %r' % st
            pg.click('#swm [data-act=swmclose].btn'); pg.wait_for_timeout(400)
            pg.evaluate("location.hash = '#home'"); pg.wait_for_timeout(800)
            pg.evaluate("window.__ev('openWork')(%s)" % json.dumps(films[2])); pg.wait_for_selector('#sheet .ms')
            T.until(lambda: short_big in pg.evaluate('window.__yt.made'), 6, 0.2, 'lecteur de fiche pour la vidéo de 8 s')
            pg.wait_for_timeout(400)
            st = pg.evaluate("({ytw: !!document.querySelector('#sheet .ms .ytw'), cls: document.querySelector('#sheet .ms').className})")
            assert not st['ytw'] and 'has-yt' not in st['cls'], 'fiche : une vidéo de 8 s ne doit pas s’afficher : %r' % st
            pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
            st = pg.evaluate("""(() => { const mk = d => { const box = document.createElement('div'); box.className = 'ms has-fr has-vid'; const fr = document.createElement('div'); fr.className = 'ms-fr'; box.append(fr);
                const v = document.createElement('video'); Object.defineProperty(v, 'duration', {value: d}); Object.defineProperty(v, 'readyState', {value: 1}); fr.append(v);
                const tok = {video: v}; window.__ev('trVidFit')(box, tok); return [!!box.querySelector('video'), box.classList.contains('has-vid'), !!tok.video] };
              return [mk(6), mk(45)] })()""")
            assert st == [[False, False, False], [True, True, True]], 'Steam : moins de 10 s retirée, 45 s gardée : %r' % st
            # 2. fiche de Parasite : la bande-annonce de NEON
            pg.evaluate("window.__ev('openWork')('f1')"); pg.wait_for_selector('#sheet .ms')
            T.until(lambda: 'isOGD_7hNIY' in pg.evaluate('window.__yt.made'), 6, 0.2, 'lecteur de la fiche Parasite')
            pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
            # 3. une œuvre en images seules : diaporama, jamais de lecteur
            wid, still = next(iter(YTF.items()))
            n0 = len(pg.evaluate('window.__yt.made'))
            pg.evaluate("window.__ev('openWork')(%s)" % json.dumps(wid)); pg.wait_for_selector('#sheet .ms'); pg.wait_for_timeout(1500)
            assert any('/vi/%s/' % still in u for u in ytimg), 'les images du film (%s) doivent être demandées' % still
            assert len(pg.evaluate('window.__yt.made')) == n0, 'une œuvre en images seules ne doit jamais ouvrir de lecteur'
            # 4. v27, une vidéo = une œuvre : un doublon injecté est retiré aux œuvres suivantes (cœur, puis catalogue), la première la garde
            r = pg.evaluate("""(() => { const ev = window.__ev, Y = ev('YT'), b0 = Y['f3'], x = ev('EXT').find(w => w.yt && !Y[w.id]), x0 = x.yt;
                Y['f3'] = Y['f2']; x.yt = Y['f2'];
                const n = ev('trDedupe')(), out = [ev('TRDUP'), n, ev('ytOf')(ev('work')('f2')), ev('ytOf')(ev('work')('f3')), ev('ytOf')(x)];
                Y['f3'] = b0; x.yt = x0; out.push(ev('trDedupe')()); return out })()""")
            assert r == [0, 2, YT['f2'], '', '', 0], 'une vidéo = une œuvre (0 doublon au chargement, 2 retirés, f2 garde la sienne) : %r' % r
            b.close()
    finally:
        proc.terminate(); proc.wait(); shutil.rmtree(d, ignore_errors=True)
    assert not errors, 'erreurs JavaScript : %s' % errors
    print('test_trailers OK : cartes jouées %s (dont la première) ; glisser = pause puis reprise ; la synchro ne coupe pas la bande-annonce ; '
          'aperçu terminé qui repart ; règle des 10 s (20 s → départ à 0, 8 s jamais affichée, y compris quand YouTube donne la durée en retard ; Steam < 10 s retirée) ; écran de match ; '
          '« Écouter » sur les cartes musique ; Parasite → NEON ; images seules sans lecteur ; une vidéo = une œuvre (doublon injecté retiré) ; 0 erreur JS' % ', '.join(played))


if __name__ == '__main__':
    main()
