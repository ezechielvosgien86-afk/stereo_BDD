#!/bin/bash
# Double-cliquez pour lancer Stereo sur ce Mac (serveur local, rien n'est publié sur Internet).
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
  python3 server.py "$@"
else
  echo "Python 3 est nécessaire : https://www.python.org/downloads/ (puis relancez ce fichier)."
  read -r -p "Appuyez sur Entrée pour fermer…"
fi
