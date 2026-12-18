#!/usr/bin/env python3
"""dev/stats.py compte juste : scénario connu construit par la vraie API d'un serveur jetable.

    python3 dev/tests/test_stats.py        (bibliothèque standard seulement, jamais le vrai stereo.db)
"""
import hashlib, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'dev'))
import stats  # noqa: E402


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


class Api:
    def __init__(self, port): self.port = port; self.tok = None

    def call(self, method, path, body=None):
        req = urllib.request.Request('http://127.0.0.1:%d/api%s' % (self.port, path), method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={'Content-Type': 'application/json', **({'Authorization': 'Bearer ' + self.tok} if self.tok else {})})
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read() or b'{}')

    def login(self, email, profile=None):
        code = self.call('POST', '/auth/request', {'email': email})['code']
        j = self.call('POST', '/auth/verify', {'email': email, 'code': code}); self.tok = j['token']
        if profile: self.call('PUT', '/me', profile)
        return int(j['user']['id'][1:])


def main():
    d = tempfile.mkdtemp(prefix='stereo-stats-')
    shutil.copy(os.path.join(ROOT, 'server.py'), d)
    shutil.copy(os.path.join(ROOT, 'stereo-prototype.html'), d)
    port = free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try: urllib.request.urlopen('http://127.0.0.1:%d/api/health' % port, timeout=1); break
            except OSError: time.sleep(0.1)
        now = time.time() * 1000
        A, B, C, D = Api(port), Api(port), Api(port), Api(port)
        b_id = B.login('ben.smith@mediawan.com', {'first': 'Ben', 'last': 'Smith', 'job': 'Producer', 'label': 'See-Saw Films', 'country': 'GB'})
        A.login('alice.martin@mediawan.com', {'first': 'Alice', 'last': 'Martin', 'job': 'Analyst', 'label': 'Mediawan Group', 'country': 'FR'})
        C.login('camille.durand@mediawan.com', {'first': 'Camille', 'last': 'Durand', 'job': 'Demo', 'label': 'Mediawan Group', 'country': 'FR'})
        D.login('dora.nofirst@mediawan.com')  # jamais de profil : pas un testeur
        for w in ('f1', 'f4', 'f5', 'b1'): A.call('POST', '/posts', {'work': w, 'status': 'done', 'rating': 5, 'vis': 'all', 'fav': True})
        post = B.call('POST', '/posts', {'work': 'g1', 'status': 'done', 'rating': 4, 'vis': 'all'})['post']['id']
        A.call('POST', '/likes', {'post': post}); A.call('POST', '/comments', {'post': post, 'text': 'Super choix'})
        for i, v in enumerate(['like'] * 8 + ['no'] * 5 + ['later'] * 2): A.call('POST', '/swipes', {'work': 'x%d' % i, 'v': v, 'pub': True})
        for i, v in enumerate(['like'] * 3 + ['no'] * 3): B.call('POST', '/swipes', {'work': 'y%d' % i, 'v': v, 'pub': True})
        for i in range(2): C.call('POST', '/swipes', {'work': 'z%d' % i, 'v': 'like', 'pub': True})
        for t in ('e75', 'e3', 'u%d' % b_id, 'e80'): A.call('POST', '/follows', {'target': t})  # US, FR, GB, US
        B.call('POST', '/follows', {'target': 'e0'}); C.call('POST', '/follows', {'target': 'e100'})
        A.call('PUT', '/me/prefs', {'prefs': {'lists': [], 'swStat': {'v': 1, 'm': [['e80', now, 9, 5, 0]]}}})
        B.call('PUT', '/me/prefs', {'prefs': {'swStat': {'v': 1, 'm': []}}})
        C.call('PUT', '/me/prefs', {'prefs': {'swStat': {'v': 1, 'm': [['e90', now, 1, 1, 0]]}}})
    finally:
        proc.terminate(); proc.wait()
    try:
        import io, contextlib

        def quiet(argv):
            with contextlib.redirect_stdout(io.StringIO()):
                return stats.main(argv)
        db = os.path.join(d, 'stereo.db'); h0 = hashlib.sha256(open(db, 'rb').read()).hexdigest()
        r = quiet(['--db', db, '--page', os.path.join(d, 'stereo-prototype.html'), '--exclure', 'camille.durand@mediawan.com', '--json'])
        assert hashlib.sha256(open(db, 'rb').read()).hexdigest() == h0, 'la base ne doit jamais être modifiée'
        sw, m, a, s = r['swipe'], r['matchs'], r['abonnements'], r['social']
        exp = [(r['testeurs'], 2), (r['actifs'], 2), (r['comptes_exclus'], 1),
               (sw['swipes'], 21), (sw['testeurs_ayant_swipe'], 2), (sw['mediane_par_testeur'], 10.5),
               ((sw['pile_complete']['x'], sw['pile_complete']['n']), (1, 2)), ((sw['jaime']['x'], sw['a_voir']['x']), (11, 2)),
               (m['testeurs_mesures'], 2), ((m['match_des_la_1re_pile']['x'], m['match_des_la_1re_pile']['n']), (1, 1)),
               (m['mediane_jaime_du_1er_match'], 5), (m['matchs'], 1), (m['avec_vrais_comptes'], 0),
               ((m['suivis_dun_abonnement']['x'], m['suivis_dun_abonnement']['n']), (1, 1)),
               (a['abonnements'], 5), (a['vers_vrais_comptes'], 1), ((a['transfrontaliers']['x'], a['transfrontaliers']['n']), (4, 5)),
               (a['si_au_hasard'], round((4 * 83 / 154 + 139 / 154) / 5, 4)), ((s['jaime'], s['commentaires']), (1, 1))]
        for got, want in exp:
            assert got == want, 'obtenu %r, attendu %r' % (got, want)
        lo, hi = a['transfrontaliers']['ic95']; assert 0.37 < lo < 0.38 and 0.96 < hi < 0.97, (lo, hi)  # Wilson 4/5
        later = quiet(['--db', db, '--page', os.path.join(d, 'stereo-prototype.html'), '--depuis', '2100-01-01', '--json'])
        assert later['testeurs'] == 0 and later['comptes_exclus'] == 3
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            stats.main(['--db', db, '--page', os.path.join(d, 'stereo-prototype.html'), '--exclure', 'camille.durand@mediawan.com'])
        txt = buf.getvalue()
        assert 'Match dès la 1re pile\u00a0: 100\u00a0% (1/1' in txt and 'Transfrontaliers\u00a0: 80\u00a0% (4/5' in txt, txt
        assert '@' not in txt, 'aucun e-mail ne doit apparaître'
        if os.environ.get('STEREO_SHOW'): print(txt)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print('test_stats OK : 2 testeurs, 21 swipes, match dès la 1re pile 1/1, abonnements transfrontaliers 4/5 (hasard 61 %), base intacte')


if __name__ == '__main__':
    main()
