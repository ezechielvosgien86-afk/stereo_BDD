#!/usr/bin/env python3
"""Stereo · chiffres des tests utilisateurs, lus dans stereo.db sans jamais l'écrire.

    python3 dev/stats.py                          # lit stereo.db à côté de server.py
    python3 dev/stats.py --depuis 2026-11-30      # seulement les comptes créés depuis cette date
    python3 dev/stats.py --exclure tom.baker@mediawan.com,camille.durand@mediawan.com
    python3 dev/stats.py --json                   # les mêmes chiffres en JSON

Bibliothèque standard seulement. La base est ouverte en lecture seule : le script peut tourner pendant que
server.py tourne. Il n'affiche que des agrégats : aucun e-mail, aucun nom, aucune ligne par personne.
Les matchs « En stéréo ! » ne sont mesurés que pour les comptes utilisés avec la page v23 ou plus récente
(avant, la page ne les envoyait pas au serveur).
"""
import argparse, json, math, re, sqlite3, statistics, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STACK = 15          # cartes de la première pile du jour (v21)
SIM_MATCH = 0.83    # dev/tests/sim_swipe.py, 27 nov. 2026 : match dès la 1re pile
SIM_ORGANIC = 0.31  # simulation intégrée (SIM) : abonnements spontanés transfrontaliers
TARGET = 0.40       # objectif phare de l'équipe : abonnements transfrontaliers
FALLBACK = [('FR', 70), ('US', 22), ('GB', 15), ('IT', 7), ('DE', 6), ('ES', 5), ('BE', 4), ('FI', 4), ('AU', 4),
            ('NL', 3), ('CA', 3), ('CI', 3), ('MX', 2), ('TR', 2), ('CN', 2)]


def fictitious_countries(page):
    """Pays des 152 collègues fictifs. La page crée e0, e1… pays par pays, dans l'ordre du tableau COUNTRIES."""
    rows, src = FALLBACK, 'table de secours (page introuvable)'
    try:
        h = page.read_text(encoding='utf-8')
        i = h.index('const COUNTRIES=['); j = h.index('];', i)
        q = r"""(?:'[^']*'|"[^"]*")"""
        found = re.findall(r"\[\s*'([A-Z]{2})'\s*,\s*" + q + r"\s*,\s*" + q + r"\s*,\s*(\d+)\s*,", h[i:j])
        if found:
            rows, src = [(c, int(n)) for c, n in found], page.name
    except (OSError, ValueError):
        pass
    out, n = {}, 0
    for code, count in rows:
        for _ in range(count):
            out['e%d' % n] = code
            n += 1
    return out, src


def wilson(x, n, z=1.96):
    """Intervalle de confiance à 95 % d'une proportion x/n (Wilson : fiable même pour de petits n)."""
    if not n:
        return None
    p = x / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def share(x, n):
    return {'x': x, 'n': n, 'p': round(x / n, 4) if n else None, 'ic95': wilson(x, n)}


def compute(con, since_ms=None, exclude=(), fict=None):
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    rows = lambda t, cols: con.execute('SELECT %s FROM %s' % (cols, t)).fetchall() if t in tables else []
    users = con.execute("SELECT id, email, country, created, prefs FROM users WHERE first IS NOT NULL AND first != ''").fetchall()
    testers = [u for u in users if (since_ms is None or (u['created'] or 0) >= since_ms) and (u['email'] or '').lower() not in exclude]
    ids = {u['id'] for u in testers}
    country = dict(fict)
    country.update({'u%d' % u['id']: (u['country'] or '').upper() for u in users})

    sw = {}
    for r in rows('swipes', 'user, work, v, t'):
        if r['user'] in ids: sw.setdefault(r['user'], []).append((r['t'], r['v']))
    fol = [(r['src'], r['dst']) for r in rows('follows', 'src, dst') if r['src'] in ids]
    per = lambda t, col='user': sum(1 for r in rows(t, col) if r[col] in ids)
    extra_posts = {r['user'] for r in rows('posts', 'user, fav') if r['user'] in ids and not r['fav']}
    actors = set(sw) | {s for s, _ in fol} | extra_posts
    for t, col in (('likes', 'user'), ('reacts', 'user'), ('comments', 'user'), ('recos', 'src')):
        actors |= {r[col] for r in rows(t, col) if r[col] in ids}

    # swipe
    counts = [len(sw.get(i, [])) for i in ids]
    verdicts = [v for L in sw.values() for _, v in L]
    swipe = {'testeurs_ayant_swipe': len(sw), 'swipes': len(verdicts),
             'mediane_par_testeur': statistics.median([c for c in counts if c]) if sw else 0,
             'pile_complete': share(sum(1 for c in counts if c >= STACK), len(ids)),
             'jaime': share(verdicts.count('like'), len(verdicts)), 'pas_pour_moi': share(verdicts.count('no'), len(verdicts)),
             'a_voir': share(verdicts.count('later'), len(verdicts))}

    # matchs « En stéréo ! » (envoyés par la page v23 dans les réglages du compte)
    measured, ok, evaluable, first_like, estimated = 0, 0, 0, [], 0
    allm, real_m, inc_m, followed = 0, 0, 0, 0
    follows_set = set(fol)
    for u in testers:
        try: st = (json.loads(u['prefs']) if u['prefs'] else {}).get('swStat')
        except (ValueError, AttributeError): st = None
        if not isinstance(st, dict): continue
        measured += 1
        ms = [m for m in st.get('m') or [] if isinstance(m, list) and len(m) >= 5]
        mine = sorted(sw.get(u['id'], []))
        for m in ms:
            if not isinstance(m[2], (int, float)) or m[2] < 0:  # match antérieur à v23 : rang estimé par l'horodatage
                m[2] = sum(1 for t, _ in mine if t <= m[1] + 2000)
                m[3] = sum(1 for t, v in mine if t <= m[1] + 2000 and v == 'like'); estimated += 1
            allm += 1; real_m += str(m[0]).startswith('u'); inc_m += bool(m[4]); followed += (u['id'], m[0]) in follows_set
        early = [m for m in ms if m[2] <= STACK]
        if early:
            ok += 1; evaluable += 1
            first_like.append(min(early, key=lambda m: m[1])[3])
        elif len(mine) >= STACK:
            evaluable += 1
    matchs = {'testeurs_mesures': measured, 'testeurs_non_mesures': len(testers) - measured,
              'match_des_la_1re_pile': share(ok, evaluable), 'simulation': SIM_MATCH,
              'mediane_jaime_du_1er_match': statistics.median(first_like) if first_like else None,
              'matchs': allm, 'avec_vrais_comptes': real_m, 'recus': inc_m, 'rangs_estimes': estimated,
              'suivis_dun_abonnement': share(followed, allm)}

    # abonnements transfrontaliers : observé, et ce que donnerait un abonnement au hasard parmi les profils
    targets = list(country.items())
    cross, known, rnd = 0, 0, []
    for src, dst in fol:
        mine, theirs = country.get('u%d' % src, ''), country.get(dst, '')
        if not mine or not theirs: continue
        known += 1; cross += theirs != mine
        pool = [c for k, c in targets if k != 'u%d' % src and c]
        rnd.append(sum(1 for c in pool if c != mine) / len(pool))
    abo = {'abonnements': len(fol), 'vers_vrais_comptes': sum(1 for _, d in fol if d.startswith('u')),
           'transfrontaliers': share(cross, known), 'si_au_hasard': round(sum(rnd) / len(rnd), 4) if rnd else None,
           'simulation_spontanee': SIM_ORGANIC, 'objectif': TARGET}

    times = [t for L in sw.values() for t, _ in L]
    return {'testeurs': len(testers), 'actifs': len(actors & ids), 'comptes_exclus': len(users) - len(testers),
            'periode': [min(times), max(times)] if times else None, 'swipe': swipe, 'matchs': matchs, 'abonnements': abo,
            'social': {'jaime': per('likes'), 'reactions': per('reacts'), 'commentaires': per('comments'),
                       'recommandations': per('recos', 'src'), 'signalements': per('reports')}}


def pct(s):
    if not s or s['p'] is None: return 'n/a (aucune donnée)'
    lo, hi = s['ic95']
    return '%d %% (%d/%d ; IC 95 %% : %d–%d %%)' % (round(s['p'] * 100), s['x'], s['n'], round(lo * 100), round(hi * 100))


def report(r, db, src):
    day = lambda ms: datetime.fromtimestamp(ms / 1000).strftime('%d/%m %H:%M')
    sw, m, a = r['swipe'], r['matchs'], r['abonnements']
    num = lambda x: ('%g' % x).replace('.', ',')
    L = ['Stereo · chiffres des tests (lecture seule de %s)' % db, '',
         'Testeurs : %d comptes avec un profil, dont %d actifs (au moins un swipe, abonnement, J’aime, réaction, commentaire ou recommandation).' % (r['testeurs'], r['actifs'])]
    if r['comptes_exclus']: L.append('  %d compte(s) écarté(s) par --depuis ou --exclure.' % r['comptes_exclus'])
    if r['periode']: L.append('  Swipes du %s au %s.' % (day(r['periode'][0]), day(r['periode'][1])))
    L += ['', 'Swipe : %d swipes par %d testeurs (médiane : %s par testeur).' % (sw['swipes'], sw['testeurs_ayant_swipe'], num(sw['mediane_par_testeur'])),
          '  Pile du jour terminée (%d cartes) : %s' % (STACK, pct(sw['pile_complete'])),
          '  J’aime : %s · Pas pour moi : %s · À voir : %s' % (pct(sw['jaime']), pct(sw['pas_pour_moi']), pct(sw['a_voir'])),
          '', 'Matchs « En stéréo ! » (mesurés pour %d testeur(s))' % m['testeurs_mesures']]
    if m['testeurs_non_mesures']: L.append('  %d testeur(s) sans mesure : page antérieure à v23.' % m['testeurs_non_mesures'])
    L += ['  Match dès la 1re pile : %s. Simulation : %d %%.' % (pct(m['match_des_la_1re_pile']), round(m['simulation'] * 100)),
          '  (Parmi les testeurs qui ont eu un match dans leurs %d premières cartes ou qui les ont toutes swipées.)' % STACK]
    if m['mediane_jaime_du_1er_match'] is not None: L.append('  Premier match au %se J’aime (médiane ; simulation : 5e).' % num(m['mediane_jaime_du_1er_match']))
    L += ['  %d match(s), dont %d avec un vrai compte et %d reçu(s) d’un autre testeur.' % (m['matchs'], m['avec_vrais_comptes'], m['recus']),
          '  Matchs suivis d’un abonnement : %s' % pct(m['suivis_dun_abonnement'])]
    if m['rangs_estimes']: L.append('  %d rang(s) estimé(s) par l’horodatage (matchs antérieurs à v23).' % m['rangs_estimes'])
    L += ['', 'Abonnements : %d, dont %d vers de vrais comptes.' % (a['abonnements'], a['vers_vrais_comptes']),
          '  Transfrontaliers : %s' % pct(a['transfrontaliers'])]
    if a['si_au_hasard'] is not None:
        L.append('  Repères : %d %% si l’on suivait au hasard · %d %% en spontané (simulation) · objectif %d %%.' % (
            round(a['si_au_hasard'] * 100), round(a['simulation_spontanee'] * 100), round(a['objectif'] * 100)))
        L.append('  Les testeurs ne sont pas des salariés de Mediawan : ce chiffre mesure l’effet de l’interface, pas l’objectif (à valider en pilote).')
    s = r['social']
    L += ['', 'Social : %d J’aime · %d réactions · %d commentaires · %d recommandations · %d signalements.' % (
        s['jaime'], s['reactions'], s['commentaires'], s['recommandations'], s['signalements']),
          '', 'Pays des collègues fictifs lus dans : %s. IC 95 %% : intervalle de Wilson ; les abonnements d’un même testeur ne sont pas indépendants, l’intervalle est donc optimiste.' % src]
    nb = lambda x: re.sub(r' ([:;?!%»])', '\u00a0\\1', x).replace('« ', '«\u00a0')
    return '\n'.join(nb(x) for x in L)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Chiffres des tests utilisateurs de Stereo (lecture seule).')
    ap.add_argument('--db', default=str(ROOT / 'stereo.db'), help='base SQLite (défaut : stereo.db du dossier)')
    ap.add_argument('--page', default=str(ROOT / 'stereo-prototype.html'), help='page (pays des collègues fictifs)')
    ap.add_argument('--depuis', help='AAAA-MM-JJ : ne compter que les comptes créés depuis cette date')
    ap.add_argument('--exclure', default='', help='e-mails à écarter, séparés par des virgules (comptes de démo)')
    ap.add_argument('--json', action='store_true', help='sortie JSON')
    o = ap.parse_args(argv)
    try: sys.stdout.reconfigure(errors='replace')
    except Exception: pass
    db = Path(o.db).resolve()
    if not db.is_file():
        sys.exit('Base introuvable : %s' % db)
    con = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    since = datetime.strptime(o.depuis, '%Y-%m-%d').timestamp() * 1000 if o.depuis else None
    fict, src = fictitious_countries(Path(o.page))
    r = compute(con, since, {e.strip().lower() for e in o.exclure.split(',') if e.strip()}, fict)
    con.close()
    print(json.dumps(r, ensure_ascii=False, indent=1) if o.json else report(r, db, src))
    return r


if __name__ == '__main__':
    main()
