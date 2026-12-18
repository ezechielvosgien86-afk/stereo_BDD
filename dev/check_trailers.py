#!/usr/bin/env python3
"""Stereo · vérifie les médias de la page : une vidéo = une œuvre (comme pandas describe), puis les bandes-annonces
YouTube en ligne (oEmbed public, sans clé).

    python3 dev/check_trailers.py               # unicité (hors ligne), puis vérification en ligne
    python3 dev/check_trailers.py --hors-ligne  # unicité seulement, sans Internet

1. Unicité (v27, hors ligne). Pour chaque colonne de médias, les lignes que pandas.DataFrame.describe() donne pour une
   colonne de texte : count (valeurs renseignées), unique (valeurs distinctes), top (la plus fréquente ; à égalité, la
   première rencontrée, comme pandas) et freq (nombre d'apparitions de top). La règle : unique = count, donc freq = 1 :
   une vidéo n'appartient qu'à une œuvre. Quand freq = 1, top n'est que la première valeur du tableau, pas un vrai
   mode. Une valeur vide compte comme absente (ce serait NaN dans pandas).
2. En ligne (v25). Pour chaque identifiant de YT (œuvres cœur), de la colonne yt du catalogue et de YTF (images
   seules), oEmbed dit si la vidéo existe (404/403 : supprimée ou privée), si elle s'intègre (401 : intégration
   interdite par le studio) et qui l'a publiée (« YouTube Movies » : c'est le film payant, il ne se lit pas intégré).
   Le même describe() est donné pour les chaînes qui publient les bandes-annonces. Aucune donnée personnelle n'est
   envoyée : seulement des identifiants de vidéos. Le script ne modifie rien.
La durée minimale de 10 s (v26) est appliquée dans le navigateur par le lecteur officiel : YouTube ne donne pas la durée
d'une vidéo sans clé d'API.
"""
import ast, json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / 'stereo-prototype.html'
UA = 'StereoPrototype/1.0 (student project; trailer check)'


def describe(values):
    """(count, unique, top, freq) comme pandas.Series.describe() sur une colonne de texte ; '' et None = absent."""
    v = [x for x in values if x not in (None, '')]
    if not v: return 0, 0, None, 0
    top, freq = Counter(v).most_common(1)[0]          # à égalité : la première rencontrée, comme pandas
    return len(v), len(set(v)), top, freq


def _norm(s):
    t = re.sub(r'[^a-z0-9]+', '', unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower())
    return t or (s or '').strip().lower()


def media(h):
    """Colonnes de médias de la page, œuvre par œuvre, dans l'ordre du catalogue (cœur, puis catalogue par popularité)."""
    YT = json.loads(re.search(r'const YT=(\{.*?\});', h).group(1))
    YTF = json.loads(re.search(r'const YTF=(\{.*?\});', h).group(1))
    STEAM = json.loads(re.search(r'const STEAM=(\{.*?\});', h).group(1))
    i = h.index('const W=[') + len('const W=')
    W = ast.literal_eval(h[i:h.index(']];', i) + 2])
    i = h.index('const EXTP={')
    EXTP = json.loads(h[i + len('const EXTP='):h.index('};', i) + 1])
    works = [(w[0], w[1], w[2], str(w[4]) if w[4] else '', '') for w in W]
    for typ, txt in EXTP.items():
        for line in txt.split('\n'):
            f = line.split('\t')
            works.append(('x' + f[0], typ, f[1], f[3] if len(f) > 3 else '', f[6] if len(f) > 6 else ''))
    cols = {
        'bandes-annonces': {wid: YT.get(wid) or yt for wid, _, _, _, yt in works if YT.get(wid) or yt},   # = ytOf(w)
        'images seules (YTF)': {wid: YTF[wid] for wid, *_ in works if YTF.get(wid)},
        'Steam': {wid: STEAM[wid][0].split('?')[0] for wid, *_ in works if wid in STEAM},
        'œuvres (titre+année+type)': {wid: '%s|%s|%s' % (_norm(t), y, typ) for wid, typ, t, y, _ in works},
    }
    return cols, YT, YTF, EXTP


def duplicates(cols):
    """[(colonne, valeur, [œuvres])] pour toute valeur présente plus d'une fois, plus les vidéos à la fois bande-annonce et images."""
    out = []
    for name, col in cols.items():
        for v, k in Counter(col.values()).most_common():
            if k < 2: break
            out.append((name, v, [w for w, x in col.items() if x == v]))
    tr, st = cols['bandes-annonces'], cols['images seules (YTF)']
    for v in sorted(set(tr.values()) & set(st.values())):
        out.append(('bande-annonce et images', v, [w for w, x in tr.items() if x == v] + [w for w, x in st.items() if x == v]))
    return out


def report_unique(h):
    cols, YT, YTF, EXTP = media(h)
    print('Stereo · une vidéo = une œuvre (comme pandas describe : count, unique, top, freq)')
    print('  %-27s %6s %7s  %-20s %5s' % ('', 'count', 'unique', 'top', 'freq'))
    for name, col in cols.items():
        c, u, top, f = describe(col.values())
        top = top or ''
        print('  %-27s %6d %7d  %-20s %5d' % (name, c, u, top if len(top) <= 20 else top[:19] + '…', f))
    dups = duplicates(cols)
    if dups:
        print('  DOUBLONS (%d) : la même valeur sert à plusieurs œuvres. Pour les vidéos, la page (trDedupe, v27) la garde à la '
              'première œuvre et la retire aux suivantes ; corrige quand même les données.' % len(dups))
        for name, v, ws in dups[:40]: print('   - [%s] %s → %s' % (name, v, ', '.join(ws)))
    else:
        print('  → unique = count partout (freq = 1) : chaque vidéo appartient à une seule œuvre, et aucune œuvre n’est en double.')
        print('    Avec freq = 1, top n’est que la première valeur rencontrée (pas un vrai mode).')
    return cols, YT, YTF, EXTP, dups


def oembed(vid):
    url = 'https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote('https://www.youtube.com/watch?v=' + vid, safe='')
    for a in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=15) as r:
                j = json.loads(r.read()); return vid, 200, j.get('author_name', ''), j.get('title', '')
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503): time.sleep(2 + 3 * a); continue
            return vid, e.code, '', ''
        except OSError:
            time.sleep(1 + a)
    return vid, 0, '', ''


def main():
    try: sys.stdout.reconfigure(errors='replace')
    except Exception: pass
    h = PAGE.read_text(encoding='utf-8')
    cols, YT, YTF, EXTP, dups = report_unique(h)
    if '--hors-ligne' in sys.argv[1:]:
        return 1 if dups else 0
    rows = [('YT', k, v) for k, v in YT.items()]
    for typ, txt in EXTP.items():
        for line in txt.split('\n'):
            f = line.split('\t')
            if len(f) > 6 and f[6]: rows.append(('catalogue', 'x' + f[0] + ' ' + f[1], f[6]))
    rows += [('YTF', k, v) for k, v in YTF.items()]
    with ThreadPoolExecutor(8) as ex:
        res = {r[0]: r[1:] for r in ex.map(oembed, sorted({v for _, _, v in rows}))}
    print('\nBandes-annonces vérifiées en ligne le %s' % time.strftime('%d/%m/%Y %H:%M'))
    if not any(code for code, _, _ in res.values()):
        print('  YouTube injoignable (pas d’Internet ?) : vérification en ligne sautée.')
        return 1 if dups else 0
    bad = []
    for src, who, vid in rows:
        code, author, title = res[vid]
        if src == 'YTF':
            if code != 200: bad.append((src, who, vid, 'images indisponibles (%s)' % code))
            continue
        if code == 401: bad.append((src, who, vid, 'intégration interdite'))
        elif code != 200: bad.append((src, who, vid, 'introuvable (%s)' % code))
        elif re.match(r'YouTube Movies', author, re.I): bad.append((src, who, vid, 'film payant (YouTube Movies)'))
    playable = sum(1 for src, _, _ in rows if src != 'YTF') - sum(1 for b in bad if b[0] != 'YTF')
    print('  lisibles : %d sur %d · images seules (YTF) : %d' % (playable, sum(1 for s, _, _ in rows if s != 'YTF'), len(YTF)))
    c, u, top, f = describe(res[v][1] for s, _, v in rows if s != 'YTF' and res[v][0] == 200)
    if c: print('  chaînes qui les publient (describe) : count %d, unique %d, top « %s », freq %d' % (c, u, top, f))
    if bad:
        print('  à corriger (%d) :' % len(bad))
        for src, who, vid, why in bad[:60]: print('   - [%s] %s : %s → %s' % (src, who, vid, why))
        if len(bad) > 60: print('   … et %d autres' % (len(bad) - 60))
    else:
        print('  rien à corriger.')
    return 1 if (bad or dups) else 0


if __name__ == '__main__':
    sys.exit(main())
