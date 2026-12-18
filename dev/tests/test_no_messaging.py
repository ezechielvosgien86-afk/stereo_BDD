#!/usr/bin/env python3
"""v25 : la messagerie a disparu (le brief l'exclut), de la page comme du serveur.

    python3 dev/tests/test_no_messaging.py      (bibliothèque standard seulement, jamais le vrai stereo.db)

Page : aucun code de messagerie (vue, fonctions dm…, bouton « Message », route #messages, styles .dm-…).
Serveur : POST /api/messages répond 404 ; /api/state ne renvoie aucun message ; une vieille table messages vide
est supprimée au démarrage, une table qui contient encore des lignes est laissée intacte.
"""
import json, os, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def api(port, m, p, b=None, tok=None):
    r = urllib.request.Request('http://127.0.0.1:%d/api%s' % (port, p), method=m, data=json.dumps(b).encode() if b is not None else None,
                               headers={'Content-Type': 'application/json', **({'Authorization': 'Bearer ' + tok} if tok else {})})
    try:
        with urllib.request.urlopen(r, timeout=5) as x: return x.status, json.loads(x.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def serve(d):
    port = free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try: api(port, 'GET', '/health'); return port, proc
        except OSError: time.sleep(0.1)
    raise AssertionError('le serveur ne démarre pas')


def tables(db):
    con = sqlite3.connect(db); t = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}; con.close(); return t


def main():
    h = open(os.path.join(ROOT, 'stereo-prototype.html'), encoding='utf-8').read()
    for bad in ['function vMessages', 'function dmS', 'function dmSend', 'function msgToggle', 'function srvMsgs', 'S.msgOn?', 'href="#messages"',
                'data-act="dmto"', 'class="dm-', '.dm-bub', "'/messages'", 'dmActs()']:
        assert bad not in h, 'reste de messagerie dans la page : %r' % bad
    assert not re.search(r'\bfunction dm[A-Z]', h), 'une fonction dm… subsiste'
    assert h.count('const KIND=') == 1, 'le contrôle de bienveillance des commentaires doit rester'

    d = tempfile.mkdtemp(prefix='stereo-nomsg-')
    try:
        for f in ('server.py', 'stereo-prototype.html'): shutil.copy(os.path.join(ROOT, f), d)
        db = os.path.join(d, 'stereo.db')
        # 1. ancienne base avec une table messages VIDE → supprimée au démarrage
        con = sqlite3.connect(db); con.execute('CREATE TABLE messages(id INTEGER PRIMARY KEY, src INTEGER, dst INTEGER, text TEXT, work TEXT, t REAL)'); con.commit(); con.close()
        port, proc = serve(d)
        try:
            assert 'messages' not in tables(db), 'une table messages vide doit être supprimée'
            code = api(port, 'POST', '/auth/request', {'email': 'lea.martin@mediawan.com'})[1]['code']
            tok = api(port, 'POST', '/auth/verify', {'email': 'lea.martin@mediawan.com', 'code': code})[1]['token']
            st, body = api(port, 'POST', '/messages', {'to': 'u1', 'text': 'Salut'}, tok)
            assert st == 404, 'POST /api/messages doit répondre 404 (reçu %s)' % st
            st, state = api(port, 'GET', '/state', tok=tok)
            assert st == 200 and state.get('messages', []) == [], 'aucun message dans /api/state'
            st, _ = api(port, 'DELETE', '/account', tok=tok)
            assert st == 200, 'la suppression de compte doit marcher sans table messages'
        finally:
            proc.terminate(); proc.wait()
        # 2. ancienne base avec une table messages NON vide → laissée intacte
        os.remove(db)
        con = sqlite3.connect(db); con.execute('CREATE TABLE messages(id INTEGER PRIMARY KEY, src INTEGER, dst INTEGER, text TEXT, work TEXT, t REAL)')
        con.execute("INSERT INTO messages(src, dst, text, t) VALUES(1, 2, 'ancien', 0)"); con.commit(); con.close()
        port, proc = serve(d)
        proc.terminate(); proc.wait()
        assert 'messages' in tables(db), 'une table messages qui contient des lignes ne doit jamais être supprimée'
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print('test_no_messaging OK : aucun code de messagerie dans la page, POST /api/messages → 404, table vide supprimée, table non vide conservée')


if __name__ == '__main__':
    main()
