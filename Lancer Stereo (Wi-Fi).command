#!/bin/bash
# Double-cliquez pour ouvrir Stereo aux téléphones et ordinateurs du même Wi-Fi (réseau local seulement, jamais Internet).
# Sur le téléphone, tapez l'adresse « On the same Wi-Fi » affichée ci-dessous. Fermez cette fenêtre ou faites Ctrl+C pour arrêter.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 est nécessaire : https://www.python.org/downloads/ (puis relancez ce fichier)."
  read -r -p "Appuyez sur Entrée pour fermer…"
  exit 1
fi
echo ""
echo "  Stereo · mode Wi-Fi"
echo "  1. Le téléphone doit être sur le même Wi-Fi que ce Mac (sur le Wi-Fi de l'école, préférez le partage de connexion du téléphone)."
echo "  2. Sur le téléphone, tapez l'adresse « On the same Wi-Fi » qui s'affiche juste en dessous."
echo "  3. Si macOS demande d'autoriser python3 à accepter les connexions entrantes : Autoriser."
echo "  4. Pour en faire une appli sur iPhone : ouvrez l'adresse en .local, puis Partager → Sur l'écran d'accueil."
echo "  Tant que cette fenêtre est ouverte, tout appareil de ce réseau peut ouvrir Stereo. Le Mac reste éveillé (gardez l'écran ouvert)."
if command -v caffeinate >/dev/null 2>&1; then
  caffeinate -i -s python3 server.py --lan "$@"   # empêche la veille du Mac tant que le serveur tourne
else
  python3 server.py --lan "$@"
fi
