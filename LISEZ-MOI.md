# Stereo · prototype avec serveur local

Stereo tourne sur **ton ordinateur** : un petit serveur Python (`server.py`) sert l’appli et enregistre tout dans une base SQLite (`stereo.db`, créée au premier lancement). Rien n’est publié sur Internet : par défaut, le serveur n’écoute que sur cet ordinateur (127.0.0.1). Aucune installation : Python 3 et sa bibliothèque standard suffisent.

## Lancer (Mac)

**Méthode sûre (Terminal)**
1. Dézippe le dossier `stereo-local` (par exemple dans Téléchargements).
2. Ouvre **Terminal**, tape `cd ` (avec l’espace), glisse le dossier `stereo-local` dans la fenêtre, puis Entrée.
3. Tape `python3 server.py` puis Entrée. Chrome (ou ton navigateur par défaut) s’ouvre sur **http://localhost:8765**.

**Double-clic** : `Lancer Stereo.command`. La première fois, macOS peut bloquer un script téléchargé : Réglages Système → Confidentialité et sécurité → « Ouvrir quand même », puis relance.

Windows : double-clic sur `Lancer Stereo (Windows).bat` (Python 3 depuis python.org, case « Add to PATH » cochée).

**Mettre à jour (v30, 3 déc.)** : dézippe par-dessus ton dossier `stereo-local` sans toucher à `stereo.db` (le zip n’en contient pas : les comptes et les données des tests restent). Le dossier `app/` (icônes de l’appli) doit être à côté de `server.py`. Puis **arrête et relance le serveur** : `server.py` a changé (il sert maintenant l’appli ; la table des cafés de la v29 se crée toute seule au démarrage, sans rien effacer). Les testeurs n’ont qu’à recharger la page. N’utilise pas `--reset` pour une mise à jour.

## Sur un téléphone (même Wi-Fi)

1. Double-clic sur `Lancer Stereo (Wi-Fi).command` (Windows : `Lancer Stereo Wi-Fi (Windows).bat`), ou `python3 server.py --lan` dans le Terminal.
2. La fenêtre affiche une adresse du type `http://192.168.1.23:8765/` (ligne « On the same Wi-Fi »).
3. Si macOS demande d’autoriser `python3` à accepter les connexions entrantes : **Autoriser** (Windows : autoriser les réseaux privés).
4. Sur le téléphone, connecté au **même Wi-Fi**, tape cette adresse dans Safari ou Chrome. Chaque téléphone a son propre compte.

Si la page ne s’ouvre pas :
- Le Wi-Fi de l’école empêche souvent les appareils de se voir entre eux : active le **partage de connexion** du téléphone, connecte le Mac dessus, relance le lanceur et ouvre la nouvelle adresse affichée (du type `172.20.10.x`). À essayer une fois avant les tests.
- Si tu avais refusé l’accès à `python3` : Réglages Système → Réseau → Coupe-feu → Options, puis autorise `python3`.
- L’adresse change avec le réseau : relis-la dans la fenêtre.

Le lanceur Wi-Fi empêche le Mac de se mettre en veille tant qu’il tourne (garde l’écran ouvert). Tant que la fenêtre est ouverte, tout appareil du Wi-Fi peut ouvrir Stereo (jamais Internet) : ferme-la ou fais Ctrl+C à la fin. Sur iPhone, les bandes-annonces démarrent sans le son : touche le haut-parleur, ou celui du lecteur dans la fiche.

Pour arrêter : ferme la fenêtre du Terminal ou fais Ctrl+C.

## Installer Stereo comme une appli (v30)

Stereo s’installe comme une appli : une icône sur l’écran d’accueil, en plein écran, sans les barres du navigateur, comme Tinder ou Hinge. Ce n’est pas une appli de l’App Store : rien n’est publié, l’appli parle au serveur de ton Mac comme la page. Le serveur doit donc tourner (lanceur Wi-Fi pour un téléphone). Dans l’appli, la touche **Installer l’appli** du profil (ou le bandeau de l’accueil sur téléphone) affiche les étapes de l’appareil utilisé.

- **iPhone (Safari)** : lance `Lancer Stereo (Wi-Fi).command` et ouvre sur l’iPhone l’adresse qui finit par **.local** (ligne « iPhone, to install the app ») : elle reste la même sur n’importe quel Wi-Fi, alors que l’adresse en chiffres change avec le réseau. Puis **Partager** (sur iOS 26 : « ⋯ », puis Partager) → **Sur l’écran d’accueil** → **Ajouter**. Ouvre Stereo depuis son icône et reconnecte-toi une fois : l’appli a sa propre session (le code s’affiche à l’écran).
- **Android (Chrome)** : menu ⋮ → **Installer l’application** ou **Ajouter à l’écran d’accueil**. En Wi-Fi local, Android ouvre ce raccourci dans Chrome : le vrai plein écran demande une connexion `https`, que le prototype local n’a pas.
- **Mac** : dans Chrome, l’icône d’installation à droite de la barre d’adresse (ou « Installer Stereo » dans le menu ⋮) ; dans Safari, Fichier → **Ajouter au Dock**. L’appli s’ouvre alors dans sa propre fenêtre, avec son icône dans le Dock (lance d’abord le serveur).
- Garde le port **8765** : l’adresse enregistrée dans l’appli le contient. Une seule fenêtre du serveur à la fois.
- L’appli charge toujours la dernière version de la page : rien à réinstaller après une mise à jour.

Pour la démo, une variante plus « appli » : Tom sur ton iPhone avec Stereo installée (via le partage de connexion de ce téléphone), Camille sur le Mac. L’invitation au café et le rendez-vous arrivent sur le téléphone, et plus besoin de fenêtre privée pour Tom. À essayer une fois avant.

## Se connecter

- Au premier lancement, un écran d’intro « Stereo » s’affiche : clique « Entrer dans la salle → » au centre, ou « Passer l’intro » en haut à droite. Si le navigateur est en français, l’appli s’ouvre en français ; sinon, le bouton **FR** la traduit (et **EN** revient à l’anglais).
- N’importe quelle adresse en **@mediawan.com** (fictive, ex. `lea.martin@mediawan.com`). Le prototype n’envoie pas d’e-mail : le code à 6 chiffres s’affiche à l’écran **et** dans la fenêtre du Terminal, et il est déjà rempli : touche simplement « Se connecter ». En production, ce serait le SSO de Mediawan (Microsoft Entra ID).
- Nouveau compte : profil (prénom, nom, poste, société, pays, langue), puis 4 œuvres favorites (elles deviennent tes premières publications). Compte existant : tu arrives directement sur l’accueil, avec tout ce que tu avais fait.
- Le bouton « Utiliser un compte démo » crée ou rouvre le compte Camille Durand (France, Mediawan Group).

## Nouveau : le swipe (retour du jury d’On the Grill 1)

- **La pile du jour** : à l’ouverture, une fois par jour, Stereo propose 15 œuvres, une carte à la fois. La carte du dessus joue sa bande-annonce sans le son au bout d’une seconde, comme une vidéo de profil (touche le haut-parleur pour le son). Une bande-annonce dure toujours au moins 10 s : rien ne la coupe tant que tu ne swipes pas, et si tu commences à glisser la carte puis la relâches au centre, la vidéo reprend où elle en était ; les cartes musique, podcast et livre ont un bouton ▶ pour écouter un extrait de 30 s. Glisser à droite = **J’aime**, à gauche = **Pas pour moi**, en haut = **À voir**. Les boutons ✕ 🔖 ♥ et les flèches du clavier ← ↑ → marchent aussi.
- Chaque J’aime nourrit le vecteur de goûts : les suggestions s’affinent dès la première minute.
- **« En stéréo ! »** : dès que tu aimes 2 œuvres qu’un collègue d’un **autre label ou d’un autre pays** aime aussi, c’est un match. Il s’affiche chez vous deux (environ 3 secondes plus tard chez l’autre), avec en premier le bouton **Proposer un café de 15 min**, puis Suivre, et, en fond, la bande-annonce d’une œuvre que vous aimez tous les deux.
- **Ton duo du jour** (nouveau, 3 déc.) : chaque jour, Stereo choisit le collègue d’un autre label ou d’un autre pays dont les goûts sont les plus proches des tiens, calculés sur tes genres préférés (les vrais comptes passent en premier). Son bandeau est en haut de la pile et de l’accueil, avec son rang (« plus proche que 78 % des collègues »). Touche-le, puis **Swiper ses coups de cœur** : ses œuvres aimées passent en tête de ta pile, avec un ruban rose. Deux J’aime en commun et c’est le match avec lui.
- **Le café** : un geste, sans texte (le brief exclut la messagerie). L’autre reçoit « … vous propose un café » et accepte en un clic ; vous voyez alors tous les deux « C’est un rendez-vous ! », une question pour briser la glace tirée de vos œuvres communes et, entre vrais comptes seulement, l’adresse e-mail de l’autre. Les collègues fictifs acceptent tout seuls au bout de 3 secondes et n’ont jamais d’adresse (un nom inventé @mediawan.com pourrait être celui d’un vrai salarié).
- On swipe des **œuvres**, jamais des personnes : personne n’est rejeté, et le duo n’a pas de bouton pour l’écarter. Les swipes ne sont jamais publiés ; seuls les J’aime publics servent à calculer les matchs et le duo.
- L’onglet **Swipe** du menu affiche le nombre de cartes restantes. Les cafés proposés et acceptés arrivent aussi dans les notifications.

## Démo à deux comptes (le moment fort du pitch)

- **Sur un seul ordi** : une fenêtre Chrome normale (Camille, à gauche) + une fenêtre de navigation privée (Tom, à droite). Chaque fenêtre = un compte différent. Pour Tom, par exemple `tom.baker@mediawan.com`, pays Royaume-Uni.
- **Sur deux ordis / un téléphone, même Wi-Fi** : double-clic sur `Lancer Stereo (Wi-Fi).command`, ou `python3 server.py --lan` (voir « Sur un téléphone » plus haut). Le Terminal affiche une adresse du type `http://192.168.x.x:8765` à ouvrir sur l’autre appareil. Attention : tout appareil de ce réseau peut alors l’ouvrir (le réseau local, jamais Internet). Seule la page est servie, jamais la base ni les autres fichiers du dossier. Sur le Wi-Fi de l’école, préfère le partage de connexion de ton téléphone.
- **Scénario du swipe (On the Grill 2)** : crée d’abord le compte de Tom (fenêtre privée), puis Camille (« Utiliser un compte démo ») : la pile de Camille contient alors les favoris de Tom. Pendant la démo, Camille montre son duo du jour (Tom, en haut de sa pile), touche « Swiper les coups de cœur de Tom », aime les cartes au ruban rose → « En stéréo ! » avec Tom → **Proposer un café de 15 min** → quelques secondes plus tard, chez Tom, l’écran devient « Camille vous propose un café » → Tom accepte → « C’est un rendez-vous ! » s’affiche chez les deux, avec l’adresse de l’autre. Variante courte : Camille aime simplement les cartes « Aimé par Tom ». Choisis 4 favoris différents pour Tom et pour Camille (sinon le match peut s’afficher dès la connexion), et ne swipe avec aucun des deux avant la démo. Si un collègue fictif « matche » avant Tom, clique « Continuer à swiper ». Après chaque répétition, repars de zéro (voir plus bas) : un match déjà vu ne se rejoue pas.
- Scénario d’On the Grill 1 : Tom ouvre le profil de Camille → s’abonne → aime (double-tap) et commente sa dernière publication → Camille reçoit la notification en ~3 secondes (pastille, toast) → elle s’abonne en retour → Accueil, onglet « Tout le groupe », sur la publication d’un autre collègue (pas une de Tom), elle touche l’avion en papier (Recommander), choisit Tom, Envoyer → Tom reçoit la recommandation en ~3 secondes (toast et notification, puis la carte « Recommandé pour vous » en haut de son onglet Abonnements) → Camille ouvre Profil puis Paramètres pour montrer les genres utilisés et le bouton pour les désactiver.
- Pas de messagerie : le brief l’exclut. Partager une œuvre, c’est Recommander (un geste, aucun texte).

## Le son des bandes-annonces

- Lance toujours Stereo avec `Lancer Stereo` : dans un fichier ouvert en double-clic, YouTube bloque les vidéos (seules les images de la bande-annonce s’affichent, sans son).
- Les navigateurs démarrent les vidéos en muet. Si le bouton **Activer le son** apparaît sur une bande-annonce, clique dessus : le son part tout de suite. Le haut-parleur en haut à droite coupe ou remet le son partout.
- Chrome : après ce premier clic, le son marche partout. Safari est plus strict : si une bande-annonce YouTube reste muette, ouvre sa fiche et utilise le haut-parleur de la vidéo, ou fais la démo dans Chrome.
- Toutes les bandes-annonces ont été vérifiées le 29 nov. puis le 2 déc. : 259 vidéos officielles qui se lisent dans Stereo, plus 182 jeux avec leur bande-annonce Steam. Pour 700 films dont YouTube ne propose que le film payant, Stereo montre des images du film. Avant la finale, `python3 dev/check_trailers.py` (avec Internet) dit si l’une d’elles a disparu. Une vidéo de moins de 10 s n’est jamais montrée comme bande-annonce : Stereo garde alors les images du film. Chaque vidéo n’appartient qu’à une seule œuvre : `python3 dev/check_trailers.py --hors-ligne` affiche, sans Internet, le même tableau que `pandas.DataFrame.describe()` (count, unique, top, freq) ; la règle est unique = count, donc freq = 1.

## Ce qui est réel, ce qui est simulé

| Réel (dans `stereo.db`, partagé entre tous les navigateurs) | Simulé (généré par la page) |
|---|---|
| Comptes et profils | Les 152 collègues fictifs de 15 pays et leur activité |
| Publications, notes et visibilité (tous / abonnés / moi) | Quelques J’aime et commentaires de ces collègues sur tes publications, qui arrivent au fil des minutes |
| J’aime, réactions, commentaires, signalements | Certains collègues fictifs s’abonnent à toi en retour |
| Abonnements, recommandations, swipes et matchs « en stéréo » | Les J’aime des collègues fictifs, qui peuvent aussi matcher avec toi |
| Cafés proposés et acceptés entre vrais comptes | Les collègues fictifs acceptent ton café tout seuls, sans adresse |
| Tes listes et réglages de confidentialité | |

La visibilité est appliquée côté serveur : une publication « moi seul » ne quitte jamais le serveur, une publication « abonnés » n’est envoyée qu’aux abonnés.

## Après les tests : les chiffres

- `python3 dev/stats.py` lit `stereo.db` sans le modifier (même pendant que le serveur tourne) et n’affiche que des agrégats, sans e-mail ni nom : testeurs, pile du jour terminée, match dès la première pile, matchs suivis d’un abonnement, abonnements transfrontaliers. Chaque pourcentage est donné avec son intervalle de confiance à 95 %.
- Pour ne compter que les tests, sans les répétitions de démo : `python3 dev/stats.py --depuis 2026-11-30 --exclure camille.durand@mediawan.com,tom.baker@mediawan.com`. `--json` donne les mêmes chiffres en JSON.
- Les matchs ne sont comptés que si les testeurs utilisent cette version de la page (v23) : mets-la en place avant le premier test.
- **Avant tout `--reset`** (par exemple pour préparer la démo du 4 déc.) : lance `dev/stats.py` et copie `stereo.db` ailleurs, sinon les données des tests sont perdues.

## Utile

- Nouvelle version : utilise ce dossier en entier, pas seulement la page (le nouveau `server.py` enregistre les swipes).
- Repartir de zéro : `python3 server.py --reset` (efface `stereo.db` : sauvegarde-le d’abord si tu as besoin des chiffres des tests), puis recharge les deux fenêtres : la pile du jour est reconstruite.
- Port occupé : le serveur prend automatiquement le suivant (8766, 8767…) et l’affiche.
- Le fichier `stereo-prototype.html` s’ouvre aussi seul (double-clic) : tout marche, mais en local, sans comptes partagés et sans vidéos YouTube.
- Les affiches, résumés, extraits audio et bandes-annonces se chargent depuis Wikipédia, Apple et YouTube : il faut Internet pour les voir, pas pour le reste.
- L’API est documentée en tête de `server.py`.
