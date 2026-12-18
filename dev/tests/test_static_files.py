#!/usr/bin/env python3
"""server.py ne sert que la page et, depuis v30, les fichiers de l'appli installable (app/*.png, app/*.webmanifest) :
jamais stereo.db, server.py, les notes ni les tests, quelle que soit la casse.

Lance server.py dans un dossier jetable (jamais le vrai stereo.db), bibliothèque standard seulement :
    python3 dev/tests/test_static_files.py

Pourquoi la casse : macOS et Windows ouvrent « stereo.DB » comme stereo.db. Avant v23, GET /stereo.DB renvoyait
toute la base (e-mails, jetons de session, publications privées, swipes) à n'importe quel appareil du Wi-Fi en --lan.
"""
import json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def get(port, path, host=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path), headers={'Host': host} if host else {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main():
    d = tempfile.mkdtemp(prefix='stereo-static-')
    shutil.copy(os.path.join(ROOT, 'server.py'), d)
    page = b'<!doctype html><title>page</title>'
    open(os.path.join(d, 'stereo-prototype.html'), 'wb').write(page)
    for n in ('CLAUDE.md', 'LISEZ-MOI.md', 'Lancer Stereo.command', 'stereo.db-journal'):
        open(os.path.join(d, n), 'w').write('x')
    os.makedirs(os.path.join(d, 'app'))
    man = b'{"name": "Stereo", "start_url": "/"}'
    png = b'\x89PNG\r\n\x1a\n' + b'x' * 20
    open(os.path.join(d, 'app', 'manifest.webmanifest'), 'wb').write(man)
    open(os.path.join(d, 'app', 'icon-180.png'), 'wb').write(png)
    for n in ('notes.txt', 'stereo.db', 'page.html'):
        open(os.path.join(d, 'app', n), 'w').write('x')
    os.makedirs(os.path.join(d, 'dev', 'tests'))
    open(os.path.join(d, 'dev', 'tests', 'notes.txt'), 'w').write('x')
    port = free_port()
    proc = subprocess.Popen([sys.executable, 'server.py', '--no-browser'], cwd=d, env=dict(os.environ, STEREO_PORT=str(port)),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                if get(port, '/api/health')[0] == 200: break
            except OSError:
                pass
            time.sleep(0.1)
        # sur un disque sensible à la casse (Linux), on reproduit macOS/Windows : stereo.DB désigne la même base
        if not os.path.exists(os.path.join(d, 'stereo.DB')):
            try: os.symlink('stereo.db', os.path.join(d, 'stereo.DB'))
            except OSError: shutil.copy(os.path.join(d, 'stereo.db'), os.path.join(d, 'stereo.DB'))

        for path in ('/', '/stereo-prototype.html'):
            code, body = get(port, path)
            assert code == 200 and body == page, '%s devrait servir la page (%s)' % (path, code)
        code, body = get(port, '/api/health')
        assert code == 200 and json.loads(body)['ok'] is True, "l'API doit toujours répondre"
        # v30 : les fichiers de l'appli, avec leur type, et rien d'autre dans app/
        for path, body0, ctype in (('/app/manifest.webmanifest', man, 'application/manifest+json'), ('/app/icon-180.png', png, 'image/png')):
            req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path))
            with urllib.request.urlopen(req, timeout=5) as r:
                assert r.status == 200 and r.read() == body0 and r.headers['Content-Type'].startswith(ctype), '%s doit être servi en %s' % (path, ctype)

        refused = ['/stereo.db', '/stereo.DB', '/Stereo.Db', '/stereo.db.', '/stereo.db%20', '/stereo.db::$DATA', '/stereo.db-journal',
                   '/server.py', '/server.PY', '/CLAUDE.md', '/LISEZ-MOI.md', '/Lancer%20Stereo.command', '/dev/tests/notes.txt',
                   '/dev/tests/test_static_files.py', '/../etc/passwd', '/%2e%2e/etc/passwd', '/index.html', '/STEREO-PROTOTYPE.HTML',
                   '/app/notes.txt', '/app/stereo.db', '/app/page.html', '/app/../stereo.db', '/app/%2e%2e/stereo.db', '/app/..%2fstereo.db',
                   '/app/ICON-180.PNG', '/app/icon-180.png.', '/app/icon-180.png%20', '/app/icon-180.png::$DATA', '/app/', '/app/absent.png',
                   '/app/sub/icon-180.png', '/app//icon-180.png']
        for path in refused:
            code, body = get(port, path)
            assert code == 404, '%s ne doit pas être servi (reçu %s, %d octets)' % (path, code, len(body))
            assert not body.startswith(b'SQLite format 3'), '%s a renvoyé la base !' % path

        code, _ = get(port, '/', host='evil.example')
        assert code == 403, 'le contrôle de l\'en-tête Host doit refuser un nom inconnu (reçu %s)' % code
    finally:
        proc.terminate(); proc.wait(); shutil.rmtree(d, ignore_errors=True)
    print('test_static_files OK : seule la page est servie (%d chemins refusés), API et contrôle Host intacts' % len(refused))


if __name__ == '__main__':
    main()
