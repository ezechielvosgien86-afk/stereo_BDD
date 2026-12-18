#!/usr/bin/env python3
"""Stereo · banc d'essai de la vectorisation des goûts (v28). Playwright, hors ligne, copie temporaire de la page.

    python3 dev/bench_vectors.py                    # population de la page, 300 nouveaux venus simulés
    python3 dev/bench_vectors.py --graine 20261128  # une autre population tirée par le même modèle (hors échantillon)
    python3 dev/bench_vectors.py --nouveaux 1000    # plus de nouveaux venus pour la pile (plus lent)

Vérité terrain : chaque collègue fictif a 2 ou 3 familles de goût cachées (e.cl) qui ont généré ses J'aime. Une bonne
vectorisation rapproche les personnes qui partagent une famille. Pour chaque variante :
- describe() de la colonne « genre » (count, unique, top, freq) et part des profils qui contiennent chaque genre ;
- score de suggest (0,75 cosinus + 0,25 Jaccard) : ρ de Spearman avec le Jaccard des familles, P@5 (part des 5
  collègues suggérés qui partagent une famille), NDCG@10 ;
- SIM : part des suggestions transfrontalières, sans bonus puis avec (les chiffres du pitch) ;
- pile du jour de nouveaux venus aux goûts cachés tirés comme ceux des collègues : part des cartes conformes à leurs
  goûts, et match dès la 1re pile en aimant 1 carte sur 2 (protocole du « 83 % »).
Les écarts avec « v27 (brut) » sont appariés (mêmes personnes, mêmes nouveaux venus) ; IC 95 % par bootstrap.
"""
import argparse, os, random, re, shutil, sys, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BENCH = r"""(cfg) => {
  const ev = window.__ev;
  const EMP = ev('EMP'), ENTRIES = ev('ENTRIES'), WORKS = ev('WORKS'), CL = ev('CL'), COUNTRIES = ev('COUNTRIES'), POP = ev('POP');
  const wdims = ev('wdims'), work = ev('work'), LIKED = ev('LIKED'), FOLLOWS = ev('FOLLOWS'), mulberry32 = ev('mulberry32');
  const pageVecFrom = ev('vecFrom'), pageCos = ev('cosine'), pageSw = ev('swBuild');
  const rawCos = (a, b) => { if (!a.n || !b.n) return 0; let d = 0; for (const [k, x] of a.v) { const y = b.v.get(k); if (y) d += x * y } return d / (a.n * b.n) };
  const byE = new Map(EMP.map(e => [e.id, new Set()]));
  for (const x of ENTRIES) if ((x.rating >= 4 || x.fav) && x.vis !== 'me' && byE.has(x.emp)) byE.get(x.emp).add(x.work);
  const tfOf = (ids, mute) => { const v = new Map(); for (const id of ids) { const w = work(id); if (!w) continue; const d = wdims(w).filter(k => !(mute && mute.includes(k))); for (const k of d) v.set(k, (v.get(k) || 0) + 1 / d.length) } return v };
  const TF = new Map([...byE].map(([id, s]) => [id, tfOf(s)]));
  const rows = []; for (const s of byE.values()) for (const wid of s) { const w = work(wid); if (w) for (const k of wdims(w)) rows.push(k) }
  const cnt = new Map(); for (const k of rows) cnt.set(k, (cnt.get(k) || 0) + 1);
  let top = null, freq = 0; for (const [k, c] of cnt) if (c > freq) { top = k; freq = c }
  const N = [...TF.values()].filter(v => v.size).length, df = new Map();
  for (const v of TF.values()) for (const k of v.keys()) df.set(k, (df.get(k) || 0) + 1);
  const idf = k => Math.log((1 + N) / (1 + (df.get(k) || 0))) + 1;
  const sizes = [...TF.values()].filter(v => v.size).map(v => v.size), mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  const mk = f => tf => { const v = new Map(); let n = 0; for (const [k, x] of tf) { const y = f(k, x); if (y > 0) { v.set(k, y); n += y * y } } return { v, n: Math.sqrt(n) } };
  const mu = new Map(); for (const tf of TF.values()) { let n = 0; for (const x of tf.values()) n += x * x; n = Math.sqrt(n) || 1; for (const [k, x] of tf) mu.set(k, (mu.get(k) || 0) + x / n / N) }
  const centered = tf => { let n0 = 0; for (const x of tf.values()) n0 += x * x; n0 = Math.sqrt(n0); const v = new Map(); let n = 0; if (!n0) return { v, n: 0 };
    for (const k of new Set([...tf.keys(), ...mu.keys()])) { const y = (tf.get(k) || 0) / n0 - (mu.get(k) || 0); if (y) { v.set(k, y); n += y * y } } return { v, n: Math.sqrt(n) } };
  const withSections = inner => tf => { const t = new Map(tf); for (const [k, x] of tf) { const s = k.split(':')[0] + ':*'; t.set(s, (t.get(s) || 0) + .5 * x) } return inner(t) };
  const VARS = {
    'v27 (brut)': mk((k, x) => x),
    'v28 (page)': null,
    'tf × idf': mk((k, x) => x * idf(k)),
    'tf, top amorti': mk((k, x) => ((df.get(k) || 0) / N > .4 ? .5 * x : x)),
    'tf + sections': withSections(mk((k, x) => x)),
    'centré (cos ajusté)': centered,
  };
  const CLS = new Map(EMP.map(e => [e.id, new Set(e.cl)])), ids = EMP.map(e => e.id);
  const shared = (a, b) => { let c = 0; for (const x of CLS.get(a)) if (CLS.get(b).has(x)) c++; return c };
  const jac = (a, b) => { const s = shared(a, b); return s / (CLS.get(a).size + CLS.get(b).size - s) };
  const Jw = (a, b) => { const A = LIKED.get(a), B = LIKED.get(b); let i = 0; for (const w of A) if (B.has(w)) i++; return i / ((A.size + B.size - i) || 1) };
  const rankdata = a => { const idx = a.map((x, i) => [x, i]).sort((p, q) => p[0] - q[0]); const r = new Array(a.length); let i = 0; while (i < idx.length) { let j = i; while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j++; const avg = (i + j) / 2 + 1; for (let k = i; k <= j; k++) r[idx[k][1]] = avg; i = j + 1 } return r };
  const pearson = (x, y) => { const n = x.length; let mx = 0, my = 0; for (let i = 0; i < n; i++) { mx += x[i]; my += y[i] } mx /= n; my /= n; let sxy = 0, sxx = 0, syy = 0; for (let i = 0; i < n; i++) { const a = x[i] - mx, b = y[i] - my; sxy += a * b; sxx += a * a; syy += b * b } return sxy / Math.sqrt(sxx * syy) };
  const evaluate = score => {
    const xs = [], gs = [], L = new Map(ids.map(i => [i, []]));
    for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) { const a = ids[i], b = ids[j], s = score(a, b); xs.push(s); gs.push(jac(a, b)); L.get(a).push([b, s]); L.get(b).push([a, s]) }
    const P5 = [], ND = []; let base = 0;
    for (const a of ids) {
      const l = L.get(a).sort((p, q) => q[1] - p[1] || (p[0] < q[0] ? -1 : 1));
      P5.push(l.slice(0, 5).filter(([b]) => shared(a, b) > 0).length / 5); base += l.filter(([b]) => shared(a, b) > 0).length / l.length;
      const g = l.map(([b]) => shared(a, b)), dcg = g.slice(0, 10).reduce((s, x, i) => s + (2 ** x - 1) / Math.log2(i + 2), 0);
      const ideal = [...g].sort((p, q) => q - p).slice(0, 10).reduce((s, x, i) => s + (2 ** x - 1) / Math.log2(i + 2), 0); ND.push(ideal ? dcg / ideal : 0)
    }
    return { rho: pearson(rankdata(xs), rankdata(gs)), p5: mean(P5), ndcg: mean(ND), base: base / ids.length, P5, ND };
  };
  const S = ev('S');
  const simSwipe = n => {
    const PR = [], M = [], likesAt = [];
    for (let u = 0; u < n; u++) {
      const rng = mulberry32(5000 + u);
      const cw = COUNTRIES.map(c => c[3]); let x = rng() * cw.reduce((a, b) => a + b, 0), ci = 0; for (; ci < cw.length - 1; ci++) { x -= cw[ci]; if (x <= 0) break } const C = COUNTRIES[ci];
      const labs = C[5]; let y = rng() * labs.reduce((a, l) => a + l[1], 0), li = 0; for (; li < labs.length - 1; li++) { y -= labs[li][1]; if (y <= 0) break } const lab = labs[li][0];
      const cl = []; if (lab.includes('Kids')) cl.push('family'); if (lab.includes('Podcast')) cl.push('audio'); if (lab.includes('Digital')) cl.push('creators');
      const want = 2 + Math.floor(rng() * 2); while (cl.length < want) { const c = CL[Math.floor(rng() * CL.length)]; if (!cl.includes(c)) cl.push(c) }
      const ws = WORKS.map(w => { let a = .15; for (const c of w.cl) if (cl.includes(c)) a += 1; if (w.lang === C[4]) a += .6; a *= POP[w.type]; if (w.mw) a += .1; if (w.mw && w.mw === lab) a += 1.5; return a });
      const favs = new Set(); while (favs.size < 4) { let z = rng() * ws.reduce((a, b) => a + b, 0), i = 0; for (; i < ws.length - 1; i++) { z -= ws[i]; if (z <= 0) break } favs.add(WORKS[i].id) }
      S.uid = 'bench' + u; S.me = { first: 'Bench', last: String(u), job: 'J', label: lab, country: C[0], email: 'bench' + u + '@mediawan.com' };
      S.myEntries = [...favs].map((w, i) => ({ id: 'b' + u + '_' + i, work: w, status: 'done', rating: 5, note: '', vis: 'all', t: Date.now(), fav: true }));
      S.myFollows = []; S.sw = null; ev('SWL=null');
      const s = ev('swToday')(), deck = s.ids.slice();
      PR.push(deck.filter(id => (work(id).cl || []).some(c => cl.includes(c))).length / (deck.length || 1));
      let likes = 0, hit = 0;
      for (let i = 0; i < deck.length; i++) {
        const wid = deck[i], like = rng() < .5; s.i = i + 1; s.v[wid] = [like ? 'like' : 'no', Date.now()];
        if (like) { likes++; s.since = (s.since || 0) + 1; const got = ev('swCands')(wid), pick = got.find(g => g.real) || (s.since >= 4 ? got[0] : null); if (pick) { hit = 1; likesAt.push(likes); break } }
      }
      M.push(hit);
    }
    likesAt.sort((a, b) => a - b);
    return { match: mean(M), medianLikes: likesAt.length ? likesAt[Math.floor((likesAt.length - 1) / 2)] : null, deck: mean(PR), PR, M };
  };
  const sims = () => { const f = (a, b) => FOLLOWS.has(a + '>' + b), run = bo => { let tt = 0, c = 0; for (const u of EMP) for (const s of ev('suggest')(u, bo, 5, f)) { tt++; if (s.dc) c++ } return c / tt }; return [run(0), run(.5)] };
  /* la pile compare les œuvres avec le cosinus depuis v28 ; une page plus ancienne avait un poids plat par genre */
  const swSrc = pageSw.toString(), OLD = 'let sim=0;if(mv.n){const d=wdims(w);for(const k of d)sim+=(mv.v.get(k)||0)/mv.n/Math.sqrt(d.length||1)}';
  if (!swSrc.includes('cosine(mv,vecFrom([id]))')) { if (!swSrc.includes(OLD)) throw new Error('swBuild inconnue'); window.__sbv = swSrc.replace(OLD, 'let sim=0;if(mv.n)sim=cosine(mv,vecFrom([id]));') }
  ev('save=function(){}');
  const out = { describe: { count: rows.length, unique: cnt.size, top, freq, N, share: (df.get(top) || 0) / N, uniqMean: mean(sizes) }, variants: {} };
  for (const [name, f] of Object.entries(VARS)) {
    window.__pv = pageVecFrom; window.__pc = pageCos; window.__ps = pageSw; window.__rc = rawCos;
    if (f) { window.__vf = (ids, mute) => f(tfOf(ids, mute)); ev('vecFrom=function(ids,mute){return window.__vf(ids,mute)};cosine=window.__rc'); if (window.__sbv) ev('swBuild=' + window.__sbv) }
    else ev('vecFrom=window.__pv;cosine=window.__pc;swBuild=window.__ps');
    ev('VEC=null;SIM=null;SWL=null');
    const V = new Map([...TF].map(([id, tf]) => [id, f ? f(tf) : mk((k, x) => x)(tf)])), cos = (a, b) => ev('cosine')(V.get(a), V.get(b));
    out.variants[name] = { q: evaluate((a, b) => .75 * cos(a, b) + .25 * Jw(a, b)), sim: sims(), sw: simSwipe(cfg.users) };
  }
  ev('vecFrom=window.__pv;cosine=window.__pc;swBuild=window.__ps;VEC=null;SIM=null;SWL=null');
  /* slide « méthode » du deck : effet du bonus λ = μ sur la page telle quelle (suggest, 5 suggestions, abonnements
     existants exclus comme dans SIM) ; proximité = Jaccard moyen des familles cachées entre la personne et ses suggestions */
  { const f = (a, b) => FOLLOWS.has(a + '>' + b), jc = (A, B) => { let s = 0; for (const x of A) if (B.has(x)) s++; return s / (A.size + B.size - s) };
    let rs = 0, rn = 0; for (const a of EMP) for (const b of EMP) if (a !== b) { rs += jc(CLS.get(a.id), CLS.get(b.id)); rn++ }
    out.bonus = { random: rs / rn, lam: [0, .25, .5, 1].map(bo => { let tt = 0, c = 0, px = 0; for (const u of EMP) for (const r of ev('suggest')(u, bo, 5, f)) { tt++; if (r.dc) c++; px += jc(CLS.get(u.id), CLS.get(r.v.id)) } return [bo, c / tt, px / tt] }) } }
  /* v29 · duo du jour (page telle quelle) : mêmes nouveaux venus, 15 premières cartes, 1 carte aimée sur 2.
     « avec le duo » = la personne touche « Swiper les coups de cœur » de son duo avant de commencer. */
  if (typeof ev('duoToday') === 'function') {
    const duo = (n, useDuo) => { let M = 0, MD = 0, P = 0; const L = [];
      for (let u = 0; u < n; u++) {
        const rng = mulberry32(5000 + u);
        const cw = COUNTRIES.map(c => c[3]); let x = rng() * cw.reduce((a, b) => a + b, 0), ci = 0; for (; ci < cw.length - 1; ci++) { x -= cw[ci]; if (x <= 0) break } const C = COUNTRIES[ci];
        const labs = C[5]; let y = rng() * labs.reduce((a, l) => a + l[1], 0), li = 0; for (; li < labs.length - 1; li++) { y -= labs[li][1]; if (y <= 0) break } const lab = labs[li][0];
        const cl = []; if (lab.includes('Kids')) cl.push('family'); if (lab.includes('Podcast')) cl.push('audio'); if (lab.includes('Digital')) cl.push('creators');
        const want = 2 + Math.floor(rng() * 2); while (cl.length < want) { const c = CL[Math.floor(rng() * CL.length)]; if (!cl.includes(c)) cl.push(c) }
        const ws = WORKS.map(w => { let a = .15; for (const c of w.cl) if (cl.includes(c)) a += 1; if (w.lang === C[4]) a += .6; a *= POP[w.type]; if (w.mw) a += .1; if (w.mw && w.mw === lab) a += 1.5; return a });
        const favs = new Set(); while (favs.size < 4) { let z = rng() * ws.reduce((a, b) => a + b, 0), i = 0; for (; i < ws.length - 1; i++) { z -= ws[i]; if (z <= 0) break } favs.add(WORKS[i].id) }
        S.uid = 'duo' + u; S.me = { first: 'Duo', last: String(u), job: 'J', label: lab, country: C[0], email: 'duo' + u + '@mediawan.com' };
        S.myEntries = [...favs].map((w, i) => ({ id: 'd' + u + '_' + i, work: w, status: 'done', rating: 5, note: '', vis: 'all', t: Date.now(), fav: true }));
        S.myFollows = []; S.sw = null; S.duo = null; ev('SWL=null');
        const s = ev('swToday')(), D = ev('duoToday')(); if (D) P += D.pct || 0;
        if (useDuo && D) { const seen = new Set(Object.keys(s.v)), mine = new Set(S.myEntries.map(e => e.work)); const add = [...(LIKED.get(D.id) || [])].filter(w => !mine.has(w) && !seen.has(w) && work(w)).slice(0, 5);
          s.ids = s.ids.slice(0, s.i).concat(add, s.ids.slice(s.i).filter(w => !add.includes(w))); s.duoW = { id: D.id, w: add } }
        let likes = 0;
        for (let i = 0; i < Math.min(15, s.ids.length); i++) { const wid = s.ids[i], like = rng() < .5; s.i = i + 1; s.v[wid] = [like ? 'like' : 'no', Date.now()];
          if (like) { likes++; s.since = (s.since || 0) + 1; const got = ev('swCands')(wid), pick = got.find(g => g.real) || (s.since >= 4 ? got[0] : null);
            if (pick) { M++; if (D && pick.id === D.id) MD++; L.push(likes); break } } }
      }
      L.sort((a, b) => a - b); return { match: M / n, withDuo: MD / n, median: L.length ? L[Math.floor((L.length - 1) / 2)] : null, pct: P / n } };
    out.duo = { off: duo(cfg.users, false), on: duo(cfg.users, true) } }
  return out;
}"""


def ci(d, B=2000, seed=7):
    r = random.Random(seed); n = len(d); bs = sorted(sum(d[r.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(d) / n, bs[int(.025 * B)], bs[int(.975 * B) - 1]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--nouveaux', type=int, default=300, help='nouveaux venus simulés pour la pile (défaut 300)')
    ap.add_argument('--graine', type=int, help='autre graine du générateur de collègues fictifs (population hors échantillon)')
    a = ap.parse_args()
    try: sys.stdout.reconfigure(errors='replace')
    except Exception: pass
    h = open(os.path.join(ROOT, 'stereo-prototype.html'), encoding='utf-8').read()
    if a.graine is not None:
        assert h.count('const R=mulberry32(20261127);') == 1
        h = h.replace('const R=mulberry32(20261127);', 'const R=mulberry32(%d);' % a.graine)
    d = tempfile.mkdtemp(prefix='stereo-bench-')
    try:
        open(os.path.join(d, 'page.html'), 'w', encoding='utf-8').write(h.replace('window.__cc={S,', 'window.__ev=s=>eval(s);window.__cc={S,', 1))
        errors = []
        with sync_playwright() as p:
            exe = os.environ.get('STEREO_CHROME')
            b = p.chromium.launch(**({'executable_path': exe} if exe else {}))
            pg = b.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.route(re.compile(r'^(?!file:)'), lambda r: r.abort())
            pg.goto('file://' + os.path.join(d, 'page.html'))
            pg.wait_for_function('!!(window.__cc && window.__ev)', polling=200, timeout=30000)
            R = pg.evaluate(BENCH, {'users': a.nouveaux}); b.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    D = R['describe']
    print('Stereo · vectorisation des goûts%s' % ('' if a.graine is None else ' (population hors échantillon, graine %d)' % a.graine))
    print('describe() de la colonne « genre » des J’aime des %d collègues : count %d, unique %d, top %s, freq %d (%.0f %% des lignes, dans %.0f %% des profils) ; %.1f genres distincts par profil'
          % (D['N'], D['count'], D['unique'], D['top'], D['freq'], 100 * D['freq'] / D['count'], 100 * D['share'], D['uniqMean']))
    B0 = R['variants']['v27 (brut)']; f = lambda t: '%+.1f [%+.1f ; %+.1f]' % tuple(100 * x for x in t)
    print('\n%-20s %5s %6s %6s  %-10s %-6s %-6s | %-22s %-22s %-22s %s' % ('vectorisation', 'ρ', 'P@5', 'NDCG', 'SIM 0/0,5', 'cartes', 'match', 'ΔP@5 (points)', 'ΔNDCG@10', 'Δcartes à son goût', 'Δmatch 1re pile'))
    for name, r in R['variants'].items():
        q, sw = r['q'], r['sw']
        dd = lambda x, y: [u - v for u, v in zip(x, y)]
        print('%-20s %5.3f %6.3f %6.3f  %2.0f / %2.0f %%  %5.1f %% %5.1f %% | %-22s %-22s %-22s %s' % (name, q['rho'], q['p5'], q['ndcg'], 100 * r['sim'][0], 100 * r['sim'][1], 100 * sw['deck'], 100 * sw['match'],
              f(ci(dd(q['P5'], B0['q']['P5']))), f(ci(dd(q['ND'], B0['q']['ND']))), f(ci(dd(sw['PR'], B0['sw']['PR']))), f(ci(dd(sw['M'], B0['sw']['M'])))))
    print('\nP@5 au hasard : %.3f · %d nouveaux venus simulés · écarts appariés avec « v27 (brut) », IC 95 %% bootstrap' % (B0['q']['base'], a.nouveaux))
    fr = lambda x, d=0: ('%.*f' % (d, x)).replace('.', ',')
    print('Slide « méthode » (page telle quelle), part des suggestions qui traversent une frontière et proximité des goûts cachés : '
          + ' · '.join('λ = μ = %s → %s %% (%s)' % (fr(bo, 2 if bo % .5 else 1 if bo % 1 else 0), fr(100 * x), fr(px, 2)) for bo, x, px in R['bonus']['lam'])
          + ' · proximité au hasard %s' % fr(R['bonus']['random'], 2))
    if R.get('duo'):
        o, n = R['duo']['off'], R['duo']['on']
        print('Duo du jour (v29, %d nouveaux venus, 15 premières cartes, 1 aimée sur 2) : sans toucher au duo, match %s %% (dont avec le duo %s %%, médiane %s J’aime) ; '
              'en swipant d’abord ses coups de cœur, match %s %% (dont avec le duo %s %%, médiane %s J’aime) ; duo plus proche que %s %% des collègues en moyenne'
              % (a.nouveaux, fr(100 * o['match']), fr(100 * o['withDuo']), o['median'], fr(100 * n['match']), fr(100 * n['withDuo']), n['median'], fr(n['pct'])))
    if errors: print('erreurs JavaScript :', errors); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
