#!/usr/bin/env python3
"""v28 : vecteurs de goûts aidés par describe() (unique, top, freq). Playwright, hors ligne, copie temporaire de la page.

    python3 dev/tests/test_vectors.py      (STEREO_CHROME=/chemin/vers/chrome pour un autre Chromium)

Vérifie :
1. les hypothèses du réglage : describe() de la colonne « genre » des J'aime des collègues fictifs donne unique 31 et
   top screen:drama, présent dans plus de 40 % des profils (sinon, revoir VTOP) ;
2. le cosinus pondère (drame compté à moitié, une dimension par média valant 0,5 × ses genres) mais vecFrom et vecOf
   restent bruts : aucune clé « :* » dans les profils, les réglages de confidentialité ni les « genres en commun » ;
3. la qualité : sur les familles de goût cachées des collègues fictifs, les 5 voisins proposés en partagent une au moins
   79 % du temps (76,3 % avec le cosinus brut de v27) ;
4. la pile du jour passe par le même cosinus et donne 15 œuvres distinctes ;
5. la visite guidée cite les pourcentages que calcule la simulation (SIM), en anglais et en français, avec les espaces
   insécables.
"""
import os, re, shutil, sys, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CHECK = r"""() => {
  const ev = window.__ev, EMP = ev('EMP'), ENTRIES = ev('ENTRIES'), LIKED = ev('LIKED'), FOLLOWS = ev('FOLLOWS'), work = ev('work'), wdims = ev('wdims');
  const vecOf = ev('vecOf'), vecFrom = ev('vecFrom'), cosine = ev('cosine'), tasteVec = ev('tasteVec'), suggest = ev('suggest');
  const out = {};
  // 1. describe() sur (personne, œuvre aimée, genre), mêmes ensembles que vecOf
  const by = new Map(EMP.map(e => [e.id, new Set()])); for (const x of ENTRIES) if ((x.rating >= 4 || x.fav) && x.vis !== 'me' && by.has(x.emp)) by.get(x.emp).add(x.work);
  const cnt = new Map(), df = new Map(); let N = 0;
  for (const s of by.values()) { const ks = new Set(); for (const id of s) { const w = work(id); if (w) for (const k of wdims(w)) { cnt.set(k, (cnt.get(k) || 0) + 1); ks.add(k) } } if (ks.size) { N++; for (const k of ks) df.set(k, (df.get(k) || 0) + 1) } }
  let top = null, freq = 0; for (const [k, c] of cnt) if (c > freq) { top = k; freq = c }
  out.describe = { unique: cnt.size, top, freq, share: df.get(top) / N, over40: [...df].filter(([, c]) => c / N > .4).map(([k]) => k) };
  // 2. pondération dans le cosinus seulement
  const e = EMP.find(p => vecOf(p.id).v.has('screen:drama') && vecOf(p.id).v.size > 1), raw = vecOf(e.id), tv = tasteVec(raw);
  let scr = 0; for (const [k, x] of raw.v) if (k.startsWith('screen:')) scr += x;
  out.weights = { drama: tv.v.get('screen:drama') / raw.v.get('screen:drama'), screenSection: tv.v.get('screen:*') / scr };
  out.rawKeysClean = EMP.every(p => [...vecOf(p.id).v.keys()].every(k => !k.endsWith(':*')));
  out.gsClean = EMP.slice(0, 40).every(p => suggest(p, .5, 6).every(s => (s.gs || []).every(k => !k.endsWith(':*'))));
  // 3. qualité sur les familles cachées (score de suggest : 0,75 cosinus + 0,25 Jaccard des œuvres aimées)
  const CL = new Map(EMP.map(p => [p.id, new Set(p.cl)])), share = (a, b) => [...CL.get(a)].some(c => CL.get(b).has(c));
  const J = (a, b) => { const A = LIKED.get(a), B = LIKED.get(b); let i = 0; for (const w of A) if (B.has(w)) i++; return i / ((A.size + B.size - i) || 1) };
  const rawCos = (a, b) => { if (!a.n || !b.n) return 0; let d = 0; for (const [k, x] of a.v) { const y = b.v.get(k); if (y) d += x * y } return d / (a.n * b.n) };
  const p5 = cos => { let s = 0; for (const a of EMP) { const l = EMP.filter(b => b !== a).map(b => [b.id, .75 * cos(vecOf(a.id), vecOf(b.id)) + .25 * J(a.id, b.id)]).sort((p, q) => q[1] - p[1] || (p[0] < q[0] ? -1 : 1)); s += l.slice(0, 5).filter(([b]) => share(a.id, b)).length / 5 } return s / EMP.length };
  out.p5 = { v28: p5(cosine), v27: p5(rawCos) };
  // 5. SIM, comme dans vInsights, et le texte de la visite
  const t0 = performance.now(), f = (a, b) => FOLLOWS.has(a + '>' + b), run = bo => { let tt = 0, c = 0; for (const u of EMP) for (const s of suggest(u, bo, 5, f)) { tt++; if (s.dc) c++ } return c / tt };
  const org = [...FOLLOWS].filter(k => { const [a, b] = k.split('>'); return ev('emp')(a).country !== ev('emp')(b).country }).length / FOLLOWS.size;
  out.sim = [org, run(0), run(.5)].map(x => Math.round(100 * x)); out.simMs = performance.now() - t0;
  const step = ev('TOUR').find(s => s.r === 'discover'); out.tour = { en: step.en.b, fr: step.fr.b };
  // 4. la pile du jour d'une nouvelle venue
  const S = ev('S'); S.uid = 'vec-test'; S.me = { first: 'Vec', last: 'Test', job: 'J', label: 'Mediawan Group', country: 'FR', email: 'vec.test@mediawan.com' };
  S.myEntries = ['f1', 'f3', 's1', 'b1'].filter(id => work(id)).map((w, i) => ({ id: 'vt' + i, work: w, status: 'done', rating: 5, note: '', vis: 'all', t: Date.now(), fav: true }));
  S.myFollows = []; S.sw = null; ev('SWL=null');
  const deck = ev('swBuild')(15); out.deck = { n: deck.length, distinct: new Set(deck).size, allWorks: deck.every(id => !!work(id)), sameCosine: ev('swBuild').toString().includes('cosine(mv,vecFrom([id]))') };
  const pp = ev('privacyPanel')(); out.privacyClean = !/:\*|undefined/.test(pp);
  return out;
}"""


def main():
    d = tempfile.mkdtemp(prefix='stereo-vectors-')
    try:
        h = open(os.path.join(ROOT, 'stereo-prototype.html'), encoding='utf-8').read()
        assert h.count('window.__cc={S,') == 1
        open(os.path.join(d, 'page.html'), 'w', encoding='utf-8').write(h.replace('window.__cc={S,', 'window.__ev=s=>eval(s);window.__cc={S,', 1))
        errors = []
        with sync_playwright() as p:
            exe = os.environ.get('STEREO_CHROME')
            b = p.chromium.launch(**({'executable_path': exe} if exe else {}))
            pg = b.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.route(re.compile(r'^(?!file:)'), lambda r: r.abort())          # hors ligne : aucune requête externe
            pg.goto('file://' + os.path.join(d, 'page.html'))
            pg.wait_for_function('!!(window.__cc && window.__ev)', polling=200, timeout=30000)
            r = pg.evaluate(CHECK); b.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    D = r['describe']
    assert D['unique'] == 31 and D['top'] == 'screen:drama' and D['share'] > .4 and D['over40'] == ['screen:drama'], 'hypothèses du réglage : %r' % D
    assert abs(r['weights']['drama'] - .5) < 1e-9 and abs(r['weights']['screenSection'] - .5) < 1e-9, 'pondération : %r' % r['weights']
    assert r['rawKeysClean'] and r['gsClean'] and r['privacyClean'], 'clés « :* » visibles : %r' % {k: r[k] for k in ('rawKeysClean', 'gsClean', 'privacyClean')}
    assert r['p5']['v28'] >= .79 and r['p5']['v28'] > r['p5']['v27'] + .02, 'qualité des voisins : %r' % r['p5']
    assert r['deck'] == {'n': 15, 'distinct': 15, 'allWorks': True, 'sameCosine': True}, 'pile : %r' % r['deck']
    o, a, c = r['sim']
    assert '%d%% of organic follows to %d%% of suggestions, and %d%% with' % (o, a, c) in r['tour']['en'], 'visite (EN) ≠ SIM %r : %s' % (r['sim'], r['tour']['en'])
    assert '%d %% des abonnements spontanés à %d %% des suggestions, et %d %% avec' % (o, a, c) in r['tour']['fr'], 'visite (FR) ≠ SIM %r : %s' % (r['sim'], r['tour']['fr'])
    assert not errors, 'erreurs JavaScript : %s' % errors
    print('test_vectors OK : describe (unique %d, top %s, freq %d, dans %d %% des profils) ; drame ×0,5 et une dimension par média dans le cosinus seulement ; '
          'P@5 sur les familles cachées %.1f %% (v27 : %.1f %%) ; pile de 15 œuvres par le même cosinus ; visite = SIM (%d %% / %d %% / %d %%, calculée en %d ms) ; 0 erreur JS'
          % (D['unique'], D['top'], D['freq'], round(100 * D['share']), 100 * r['p5']['v28'], 100 * r['p5']['v27'], o, a, c, r['simMs']))


if __name__ == '__main__':
    main()
