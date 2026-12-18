#!/usr/bin/env python3
"""v27 : une vidéo = une œuvre, mesuré comme pandas describe (count, unique, top, freq). Bibliothèque standard, sans réseau.

    python3 dev/tests/test_unique.py

Vérifie sur la page livrée que les bandes-annonces jouées (YT puis colonne yt du catalogue, comme ytOf), les images seules
(YTF), les flux Steam et les œuvres (titre normalisé + année + type) ont chacun unique = count, donc freq = 1 pour top,
et qu'aucune vidéo ne sert à la fois de bande-annonce à une œuvre et d'images à une autre. Vérifie aussi que describe()
de dev/check_trailers.py donne les mêmes lignes que pandas (égalités : la première valeur rencontrée), et qu'il repère un
doublon injecté dans une copie de la page.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # dev/
import check_trailers as C


def main():
    h = open(C.PAGE, encoding='utf-8').read()
    cols = C.media(h)[0]
    lines = []
    for name, col in cols.items():
        c, u, top, f = C.describe(col.values())
        assert c > 0 and c == u and f == 1, '%s : count %d, unique %d, top %s, freq %d' % (name, c, u, top, f)
        lines.append('%s %d/%d' % (name, u, c))
    assert len(cols['bandes-annonces']) >= 250 and len(cols['œuvres (titre+année+type)']) == 6974, {k: len(v) for k, v in cols.items()}
    assert not C.duplicates(cols), C.duplicates(cols)
    # mêmes lignes que pandas.Series.describe() (vides = absents, ce que pandas noterait NaN)
    assert C.describe(['b', 'a', 'a', 'b', 'c']) == (5, 3, 'b', 2)
    assert C.describe(['c', 'b', 'a', 'b', 'c', 'a']) == (6, 3, 'c', 2)
    assert C.describe(['x', '', None, 'y']) == (2, 2, 'x', 1)
    assert C.describe([]) == (0, 0, None, 0)
    # un doublon injecté dans une copie est repéré, avec les deux œuvres concernées
    YT = C.media(h)[1]; a, b = 'f2', 'f3'
    m = re.search(r'const YT=(\{.*?\});', h)
    one = m.group(1).replace('"%s":"%s"' % (b, YT[b]), '"%s":"%s"' % (b, YT[a]))   # dans la table YT seulement
    assert one != m.group(1)
    bad = h[:m.start(1)] + one + h[m.end(1):]
    d = C.duplicates(C.media(bad)[0])
    assert ('bandes-annonces', YT[a], [a, b]) in d, d
    print('test_unique OK : unique = count et freq = 1 pour %s ; aucune vidéo à la fois bande-annonce et images ; '
          'describe() = pandas ; doublon injecté repéré' % ', '.join(lines))


if __name__ == '__main__':
    main()
