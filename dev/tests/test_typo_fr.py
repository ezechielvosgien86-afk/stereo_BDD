#!/usr/bin/env python3
"""Typographie française (règle 5 de CLAUDE.md) et séparateurs de milliers, en mode local (file://), Internet coupé.

    python3 dev/tests/test_typo_fr.py      (Playwright ; STEREO_CHROME=/chemin/vers/chrome pour un autre Chromium)

Vérifie après le démarrage de la page : aucun texte français avec une espace ordinaire avant : ; ? ! % » ou après « ;
l'anglais intact ; l'intro affiche « 6 974 » en français et « 6,974 » en anglais.
"""
import os, re, shutil, sys, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = 'window.__ev=s=>eval(s);'


def copy_with_hook(d):
    h = open(os.path.join(ROOT, 'stereo-prototype.html'), encoding='utf-8').read()
    assert h.count('window.__cc={S,') == 1
    p = os.path.join(d, 'stereo-prototype.html')
    open(p, 'w', encoding='utf-8').write(h.replace('window.__cc={S,', HOOK + 'window.__cc={S,'))
    return p


def page_in(browser, path, lang):
    ctx = browser.new_context()
    ctx.add_init_script("try{localStorage.setItem('cc-proto-v1',%r)}catch(e){}" % ('{"lang":"%s"}' % lang))
    ctx.route(re.compile(r'^https?://'), lambda r: r.abort())
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + path)
    pg.wait_for_function('window.__ev && window.__cc')
    return pg, errs


def main():
    d = tempfile.mkdtemp(prefix='stereo-typo-')
    try:
        path = copy_with_hook(d)
        with sync_playwright() as p:
            exe = os.environ.get('STEREO_CHROME')
            browser = p.chromium.launch(**({'executable_path': exe} if exe else {}))
            pg, errs = page_in(browser, path, 'fr')
            r = pg.evaluate(r"""() => {
              const T = window.__ev('T'), SYN = window.__ev('SYN'), out = {bad: [], nbsp: 0, enNbsp: [], n: 0};
              const check = (k, s) => { if (typeof s !== 'string') return; out.n++;
                for (const m of s.matchAll(/ [:;?!%»]|« /g)) out.bad.push(k + ' ' + JSON.stringify(s.slice(Math.max(0, m.index - 12), m.index + 3)));
                out.nbsp += (s.match(/\u00a0/g) || []).length };
              for (const [k, v] of Object.entries(T.fr)) (Array.isArray(v) ? v : [v]).forEach((s, i) => check('T.fr.' + k + (Array.isArray(v) ? '[' + i + ']' : ''), s));
              for (const [k, v] of Object.entries(SYN)) check('SYN.' + k, v[1]);
              for (const [k, v] of Object.entries(T.en)) if (typeof v === 'string' && v.includes('\u00a0')) out.enNbsp.push(k);
              for (const [k, v] of Object.entries(SYN)) if (v[0].includes('\u00a0')) out.enNbsp.push('SYN.' + k);
              out.soundOnEn = T.en.soundOn; out.soundOnFr = T.fr.soundOn; out.matchT = T.fr.matchT; out.m14 = SYN.m14[1];
              return out }""")
            assert r['n'] > 540, 'trop peu de textes français vérifiés : %d' % r['n']  # 567 en v25 (textes de messagerie retirés)
            assert not r['bad'], '%d espace(s) ordinaire(s) dans le français, par exemple : %s' % (len(r['bad']), r['bad'][:5])
            assert r['nbsp'] >= 100, 'espaces insécables attendues : %d' % r['nbsp']
            assert not r['enNbsp'], "l'anglais ne doit pas changer : %s" % r['enNbsp'][:5]
            assert r['soundOnEn'] == 'Sound on: previews play audio' and r['soundOnFr'].startswith('Son activé\u00a0: ')
            assert r['matchT'] == 'En stéréo\u00a0!', repr(r['matchT'])
            assert 'Do I Wanna Know?' in r['m14'] and 'R U Mine?' in r['m14'], 'les titres anglais gardent leur ponctuation'
            pg.wait_for_function("document.querySelector('.i-stats b') && /974/.test(document.querySelector('.i-stats b').textContent)", timeout=8000)
            fr_stats = pg.inner_text('.i-stats')
            assert re.search('6[\u202f\u00a0]974', fr_stats), "l'intro doit afficher 6 974 : %r" % fr_stats
            tag = pg.inner_text('.i-tag')
            assert ' :' not in tag and ' !' not in tag and ' ?' not in tag, tag
            assert not errs, errs
            pe, errs_en = page_in(browser, path, 'en')
            pe.wait_for_function("document.querySelector('.i-stats b') && /974/.test(document.querySelector('.i-stats b').textContent)", timeout=8000)
            en_stats = pe.inner_text('.i-stats')
            assert '6,974' in en_stats, "l'intro doit afficher 6,974 en anglais : %r" % en_stats
            assert not errs_en, errs_en
            browser.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print('test_typo_fr OK : %d textes français, %d espaces insécables, anglais intact, intro « %s » / « %s »' % (
        r['n'], r['nbsp'], re.search('6.974', fr_stats).group(0), '6,974'))


if __name__ == '__main__':
    main()
