#!/usr/bin/env python3
"""v29 : l'API du café (POST /api/meets, POST /api/meets/<id>). Bibliothèque standard, serveur jetable dans une copie.

    python3 dev/tests/test_meets.py

Vérifie : une proposition sans texte d'Anna à Ben ; une seule proposition ouverte par paire (la deuxième renvoie la
même) ; elle n'apparaît que chez Anna et Ben, jamais chez Chloé ; seule la personne invitée accepte (Anna : 403,
Chloé : 404) ; identifiants, destinataire et réponse invalides refusés (400) ; l'acceptation remonte chez Anna ;
supprimer son compte efface ses cafés ; la base de démo n'est jamais touchée.
"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_match_stats as T


def code(fn):
    try: fn(); return 200
    except urllib.error.HTTPError as e: return e.code


def main():
    d = tempfile.mkdtemp(prefix='stereo-meets-')
    shutil.copy(os.path.join(T.ROOT, 'server.py'), d)
    port = T.free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        def up():
            try: return T.api(port, 'GET', '/health').get('ok')
            except OSError: return False
        T.until(up, 10, 0.1, 'serveur')
        anna, aid = T.account(port, 'anna.a@mediawan.com', {'first': 'Anna', 'last': 'A', 'job': 'J', 'label': 'Palomar', 'country': 'IT'}, ['f1', 'f2'])
        ben, bid = T.account(port, 'ben.b@mediawan.com', {'first': 'Ben', 'last': 'B', 'job': 'J', 'label': 'See-Saw Films', 'country': 'GB'}, ['f1', 'f3'])
        chloe, cid = T.account(port, 'chloe.c@mediawan.com', {'first': 'Chloé', 'last': 'C', 'job': 'J', 'label': 'Mediawan Group', 'country': 'FR'}, ['s1'])
        r = T.api(port, 'POST', '/meets', {'to': bid, 'kind': 'cafe', 'work': 'f1'}, anna); mid = r['id']
        assert r['ok'] and mid.startswith('m') and not r.get('dup'), r
        r2 = T.api(port, 'POST', '/meets', {'to': aid, 'kind': 'cafe'}, ben)
        assert r2['id'] == mid and r2.get('dup'), 'une seule proposition ouverte par paire, dans les deux sens : %r' % r2
        sa, sb, sc = (T.api(port, 'GET', '/state', None, t) for t in (anna, ben, chloe))
        exp = {'id': mid, 'from': aid, 'to': bid, 'kind': 'cafe', 'work': 'f1', 'st': 'sent'}
        for s in (sa, sb): assert [{k: m[k] for k in exp} for m in s['meets']] == [exp], s['meets']
        assert sc['meets'] == [], 'Chloé ne doit rien voir : %r' % sc['meets']
        assert 'text' not in sb['meets'][0] and 'note' not in sb['meets'][0], 'un café ne porte aucun texte'
        assert code(lambda: T.api(port, 'POST', '/meets/' + mid, {'st': 'yes'}, anna)) == 403, 'seule la personne invitée accepte'
        assert code(lambda: T.api(port, 'POST', '/meets/' + mid, {'st': 'yes'}, chloe)) == 404, 'un tiers ne voit pas ce café'
        bad = [lambda: T.api(port, 'POST', '/meets', {'to': aid}, anna),            # à soi-même
               lambda: T.api(port, 'POST', '/meets', {'to': 'x9'}, anna),           # identifiant mal formé
               lambda: T.api(port, 'POST', '/meets', {'to': 'u999'}, anna),         # compte inconnu
               lambda: T.api(port, 'POST', '/meets/' + mid, {'st': 'maybe'}, ben),  # réponse inconnue
               lambda: T.api(port, 'POST', '/meets/zz', {'st': 'yes'}, ben)]
        assert [code(f) for f in bad] == [400] * 5, [code(f) for f in bad]
        T.api(port, 'POST', '/meets/' + mid, {'st': 'yes'}, ben)
        m = T.api(port, 'GET', '/state', None, anna)['meets'][0]
        assert m['st'] == 'yes' and m['t2'], 'l’acceptation doit remonter chez Anna : %r' % m
        assert T.api(port, 'POST', '/meets', {'to': bid}, anna)['id'] == mid, 'un café accepté reste le café de la paire'
        T.api(port, 'DELETE', '/account', None, ben)
        assert T.api(port, 'GET', '/state', None, anna)['meets'] == [], 'supprimer son compte efface ses cafés'
    finally:
        proc.terminate(); proc.wait(); shutil.rmtree(d, ignore_errors=True)
    print('test_meets OK : proposition sans texte, une par paire, visible des deux seuls intéressés, acceptée par la seule personne invitée, '
          'entrées invalides refusées (400), acceptation remontée, effacée avec le compte')


if __name__ == '__main__':
    main()
