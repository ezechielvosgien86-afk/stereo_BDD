# Stereo · passation pour Claude Code

Ce fichier résume tout le travail fait avec Claude (claude.ai) entre le 24 et le 28 novembre 2026, puis avec Claude Code du 29 novembre au 3 décembre (v23 à v30), pour qu'un agent de code reprenne le projet sans rien casser. Lis-le en entier avant de modifier quoi que ce soit.

## 1. Le projet en bref

- **Cadre :** Business Deep Dive 4 d'Albert School (bachelor data & business) avec **Mediawan**, cas « Culture Club ». Équipe de 5. Ézéchiel Vosgien présente la partie 5 (front-end et back-end, démo).
- **Produit :** **Stereo**, un réseau social interne pour les salariés de Mediawan. Il relie les équipes par leurs goûts : ce qu'on regarde, lit, joue et écoute.
- **Brief (points imposés) :** deux fils, abonnements avec suggestions fondées sur des goûts communs, réactions et notes, profils, listes, catalogue d'œuvres rempli automatiquement depuis le titre. **Pas de messagerie.** Accès limité aux adresses e-mail Mediawan. Anglais et français d'abord. Objectif 3 du brief : présenter clairement en anglais au jury et tenir compte de ses retours entre les deux On the Grill.
- **Dates :** On the Grill 1 le 27 nov. 2026 (fait) · tests utilisateurs du 30 nov. au 3 déc. · **On the Grill 2 le vendredi 4 déc.** · finale chez Mediawan le 11 déc.
- **Grille de la soutenance intermédiaire :** cadrage du problème 20 · contexte 15 · données et sources 20 · approche et premier design 20 (alternatives envisagées) · plan et première preuve de concept 15 (rôles dans l'équipe) · présentation et questions 10.
- **Retour du jury à On the Grill 1 :** « un fil façon Instagram, on va juste scroller » → il faut forcer l'interaction. Réponse : le **swipe d'œuvres avec match** (v21, section 7).

## 2. Règles non négociables

1. **Rien en ligne.** Le serveur écoute sur `127.0.0.1` seulement. `--lan` ouvre au réseau local (même Wi-Fi), jamais à Internet. Pas de ngrok, de tunnel, de déploiement cloud ni de port ouvert sur la box. C'est une demande explicite d'Ézéchiel.
2. **Pas de messagerie** (brief). Partager une œuvre = « Recommander », un geste sans texte. Toute la messagerie a été retirée en v25 (page et serveur) : ne la réintroduis pas. Le café (v29) n'en est pas une : une proposition en un geste, sans texte ; seule l'acceptation montre les deux adresses e-mail, et seulement entre vrais comptes. Un collègue fictif n'a jamais d'adresse : un nom inventé @mediawan.com pourrait être celui d'un vrai salarié.
3. **Accès Mediawan uniquement :** le serveur n'accepte que `…@mediawan.com` et ses sous-domaines (regex `EMAIL_RE`). Le code à usage unique s'affiche à l'écran : le prototype n'envoie aucun e-mail.
4. **Vie privée :**
   - Chaque publication a sa visibilité (tous, abonnés, moi), appliquée côté serveur.
   - Les managers ne voient aucune donnée individuelle. Les Tendances (Insights) masquent tout groupe de moins de 10 personnes (`const K=10` dans `vInsights`).
   - Les swipes ne sont jamais publiés.
   - Les suggestions sont calculées en interne : aucune IA externe, seuls des titres d'œuvres partent vers des catalogues publics.
5. **Deux langues partout :** toute chaîne visible existe dans `T.en` et `T.fr`. Le français suit la typographie française : espace insécable avant `: ; ? ! %` et `»`, et après `«`. Tu peux écrire les textes avec des espaces ordinaires : `frTypoAll()` (v23), appelée au démarrage, les rend insécables dans `T.fr` et dans les synopsis, et `dev/tests/test_typo_fr.py` le vérifie.
6. **Ne casse pas la démo :**
   - Ne lance jamais `python3 server.py --reset` sur le dossier d'Ézéchiel sans le lui demander : ça efface `stereo.db`.
   - Les tests tournent dans des copies temporaires.
7. Pas de vrais identifiants, mots de passe ni clés dans le code ou le dossier. Le serveur ne sert que la page (`/` et `/stereo-prototype.html`) et, depuis v30, les fichiers de l'appli installable dans `app/` (noms en minuscules finissant par `.png` ou `.webmanifest`, motif `APP_RE`) : tout autre fichier du dossier répond 404 (v23).
8. **Esprit Tinder/Hinge, toujours** (demande d'Ézéchiel) : la pile de swipe et le match « En stéréo ! » sont le cœur du produit. Chaque ajout doit servir ce geste : cartes plein écran, vidéo qui joue, match qui fait événement. On swipe des œuvres, jamais des personnes. Le duo du jour (v29) montre une personne, mais rien ne permet de l'écarter : on swipe ses œuvres.
9. **Une bande-annonce dure au moins 10 s** (demande d'Ézéchiel, 1er déc.) : une vidéo de moins de 10 s n'est jamais montrée (les images du film ou l'affiche restent) ; le saut des 14 premières secondes (logos des studios) ne s'applique que s'il reste au moins 10 s après ; rien d'automatique ne coupe une bande-annonce en cours, seul un geste de la personne (swiper, fermer, changer de page, quitter l'appli). Constantes `TRMIN` et `TRSKIP` du bloc v26.
10. **Une vidéo = une œuvre** (demande d'Ézéchiel, 2 déc. : unicité, fréquence et `top` comme `pandas.DataFrame.describe`) : sur chaque colonne de vidéos (bandes-annonces, images seules, Steam), describe() doit donner unique = count, donc freq = 1 pour top. `trDedupe()` (v27) le garantit au chargement ; `dev/check_trailers.py` affiche le tableau et `dev/tests/test_unique.py` le vérifie. Pour de nouvelles données (TMDB), attribue à chaque œuvre sa meilleure vidéo encore libre, dans l'ordre du catalogue.

## 3. Contenu du dossier

| Fichier | Rôle |
| --- | --- |
| `stereo-prototype.html` | Toute l'appli (~1 Mo) : HTML, CSS, JS et données dans un seul fichier. **C'est la source à modifier.** |
| `server.py` | Back-end local : Python 3, bibliothèque standard + SQLite, rien à installer. |
| `Lancer Stereo.command` / `Lancer Stereo (Windows).bat` | Double-clic : lance `server.py` et ouvre le navigateur. |
| `Lancer Stereo (Wi-Fi).command` / `Lancer Stereo Wi-Fi (Windows).bat` | Double-clic : même chose en `--lan`, pour les téléphones du même Wi-Fi, avec les consignes à l'écran. Sur Mac, `caffeinate -i -s` empêche la veille tant que le serveur tourne. |
| `app/` | v30 : l'appli installable. `manifest.webmanifest`, icônes (`icon-180.png` pour l'iPhone, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png` pour Android et les ordinateurs) et 12 écrans de lancement iPhone (`splash-<largeur>x<hauteur>.png`). Dessinés avec Chromium à partir du logo et des couleurs de la page. |
| `LISEZ-MOI.md` | Mode d'emploi pour l'équipe (lancement, comptes, swipe, son, scénarios de démo). |
| `dev/stats.py` | Chiffres des tests utilisateurs, lus dans `stereo.db` en lecture seule (agrégats seulement, section 9). |
| `stereo.db` | Créé au premier lancement. Données réelles de la démo : ne jamais le committer ni le mettre dans un zip. |
| `dev/tests/` | Tests navigateur portables (Playwright, section 11). |
| `CLAUDE.md` | Ce fichier. |

## 4. Lancer et tester vite

```bash
python3 server.py                 # http://localhost:8765, ouvre le navigateur
python3 server.py --no-browser    # sans ouvrir de navigateur
STEREO_PORT=8791 python3 server.py --no-browser
python3 server.py --lan           # aussi joignable sur le Wi-Fi local (jamais Internet) ; = « Lancer Stereo (Wi-Fi) »
python3 server.py --reset         # efface stereo.db (demander avant !)
```

Trois modes, détectés par la page :

- **Mode serveur :** la page est servie par `server.py` (hôte localhost, 127.x, IP privée ou `.local` ; regex `SRVH`). Vrais comptes et synchronisation toutes les 3 s.
- **Mode local :** le fichier est ouvert en double-clic (`file://`). Tout marche dans `localStorage`, sans comptes partagés. YouTube y refuse les vidéos.
- **Mode aperçu :** le lien public claude.ai. La CSP bloque les images et médias externes, donc ni affiches ni bandes-annonces.

## 5. Architecture de la page

- Un seul `<script>` classique (pas de module ES, mode non strict). Tout est dans la même portée de bloc. Les `const` et `let` de haut niveau ne sont **pas** sur `window` : les tests passent par `window.__cc` (exposé par la page) ou par une copie qui ajoute un crochet (section 11).
- **État :** objet `S`, sauvegardé par `save()` dans `localStorage` sous la clé `cc-proto-v1`.
  - Au premier passage (rien d'enregistré, personne de connecté), un navigateur en français ouvre la page en français (v24). Un choix de langue déjà enregistré n'est jamais changé.
  - Clés utiles : `lang`, `me`, `auth`, `myEntries`, `myFollows`, `myReacts`, `lists`, `defVis`, `view`, `tab`, `snd` (son des bandes-annonces), `sound` (son de l'intro), `sw` (pile du swipe). Les anciennes clés de messagerie (`msgOn`, `dm`, `dmRead`) sont effacées au démarrage (v25).
- **Textes :** `T.en` / `T.fr` et `t(clé, {params})`. Les paramètres ne sont pas échappés : passe par `esc()` si la valeur vient d'un utilisateur.
- **Actions :** chaque bouton porte `data-act="nom"` (et `data-id`). Un délégué global de clics appelle `ACT[nom](id, bouton, event)`. Les modules ajoutent leurs actions dans `v21Acts()`, `v22Acts()`, `v24Acts()`, `v25Acts()` et `v29Acts()`, appelées après `Object.assign(ACT,{snd:actSnd,…});igActs();v19Acts();`.
- **Rendu :** `render()` choisit la vue selon `S.view` (`home`, `explore`, `discover`, `lists`, `person`, `insights`, `notifs`, `swipe`), puis `shell(v)`, `afterRender()` et `v19After()`. La navigation passe par le hash (`#home`, `#swipe`, `#explore`, `#notifs`, `#p-<id>`…).
- **Données intégrées :**
  - **Catalogue (6 974 œuvres) :** 157 œuvres « cœur » (`WORKS`, synopsis originaux EN/FR dans `SYN`) et 6 817 issues de Wikidata (`EXT`, un TSV dans la page). `ALLW` les réunit, `WIDX` et `work(id)` y accèdent. Répartition : films 2 225, séries 1 190, livres 1 158, jeux 784, musique 1 314, podcasts 297, plus 4 chaînes YouTube et 2 chaînes Twitch (parmi les 157 œuvres cœur).
  - **Collègues fictifs :** 152 dans `EMP`, sur 15 labels et 15 pays (70 en France, soit 46 %). Ils ont 2 430 publications simulées (`ENTRIES`).
  - **Médias (v25, vérifiés le 29 nov. puis le 2 déc.) :** 259 bandes-annonces YouTube lisibles, toutes contrôlées par oEmbed (65 œuvres cœur dans `YT`, 194 dans la colonne `yt` du TSV), 700 films en images seules (`YTF` : la seule vidéo YouTube est le film payant, on n'en garde que les plans pour le diaporama, jamais de lecteur ; 703 le 29 nov., 3 vidéos devenues privées retirées le 2 déc.), 182 bandes-annonces Steam (`STEAM`), 56 extraits audio Apple de 30 s (`AUD`), plus des recherches iTunes en direct. Avant v25, sur 1 124 identifiants, seuls 166 étaient de vraies bandes-annonces : 702 pointaient vers le film payant de YouTube Movies (Wikidata enregistre souvent celui-là), 126 vers une vidéo supprimée, 47 vers une vidéo interdite d'intégration, 83 vers autre chose. Revérifier avec `python3 dev/check_trailers.py` (Internet requis).
- **Sources publiques en direct :** Wikipédia (résumés, images), Wikidata, Open Library, iTunes Search, MusicBrainz et Cover Art Archive, TVmaze, Steam, l'API IFrame YouTube (`youtube-nocookie`) et hls.js via jsDelivr. TMDB est optionnel, avec une clé fournie par l'utilisateur. Le test réel du 25 nov. trouve le bon titre dans le top 3 pour 91 % de 32 vrais titres (`runLab`).

### Carte du code (cherche ces bannières dans le fichier, dans cet ordre)

`v21 · Swipe` (CSS) · `utilities` · `strings (EN / FR)` · `state` · `fictitious organisation` (données) · `accessors` · `generated poster art` · `feeds & suggestions` · `views` · `Explore` · `login & onboarding` · `modals` · `live public sources` · `"Curtain up" opening and "Tonight" mood picker` · `"Tune in" guided tour` · `media: trailer frames, Steam trailers, 30-second audio previews` · `rest-to-preview card` (aperçu au survol) · `work sheet` (fiche) · `v18 · "Stereo, refait"` · `v19 · a real back end on this computer` (sync : `srvMerge`, `srvOthers`, `srvNews`, `srvAfter`) · `v19 · the social layer` (navigation, commentaires, notifications, profil) · `v21 · Swipe` (JS) · `v22 · Sound that tells the truth` · `v23 · French typography, and numbers for the user tests` · `v24 · first run and polish before the user tests` · `v25 · no messaging, real trailers, a stack that plays` · `v26 · a trailer always lasts at least 10 seconds` · `v27 · one video, one work` · `v28 · taste vectors helped by describe()` · `v29 · fluid first` · `v29 · the duo of the day and the coffee` (puis l'étape de la visite guidée) · `render & routing` · `actions` (le démarrage appelle `frTypoAll()` juste avant `window.__cc`).

### Façon de modifier sans casser

- Pour changer le comportement d'une fonction déclarée, enveloppe-la :
  ```js
  {const o=srvOthers;srvOthers=function(j){o(j);/* ajout */}}
  ```
  Ça marche parce que tout est dans le même script non strict. C'est le motif utilisé par v21 et v22.
- Ajoute les textes avec `Object.assign(T.en,{…});Object.assign(T.fr,{…})`, et les actions dans une fonction `vXXActs()` appelée après les autres.
- `YT` est la table œuvre → identifiant YouTube de l'appli. L'API YouTube est `window.YT` : ne confonds pas les deux.
- Garde le fichier unique et autonome. Pas de dépendances à installer, pas d'étape de build obligatoire.
- Après chaque changement : vérifie la syntaxe (étape 1 de la section 11), puis les tests.

## 6. Back-end (`server.py`)

- **Tables SQLite :** `users` (avec `prefs`), `codes`, `sessions`, `posts`, `likes`, `comments`, `follows`, `reacts`, `recos`, `reports`, `swipes`, `meets` (v29), `meta(version)`. Migrations douces avec `CREATE TABLE IF NOT EXISTS`. Depuis v25, une ancienne table `messages` vide est supprimée au démarrage ; si elle contient encore des lignes, elle est laissée intacte.
- **API (JSON, `Authorization: Bearer <token>`) :**
  - Connexion : `POST /api/auth/request` puis `/api/auth/verify`. Code valable 10 min, 5 essais.
  - État : `GET /api/state?since=v` renvoie tout ou `{same:true}`.
  - Profil : `PUT /api/me` et `/api/me/prefs`.
  - Publications : `POST|DELETE /api/posts`.
  - Interactions : `likes`, `reacts`, `comments`, `follows`, `recos`, `reports`, `swipes`.
  - Café (v29) : `POST /api/meets {to, kind, work}` crée une proposition sans texte (une seule ouverte par paire, la deuxième renvoie la même) ; `POST /api/meets/<id> {st: yes|no}`, où seule la personne invitée peut accepter (403 sinon, 404 pour un tiers). `/api/state` renvoie `meets`, limités aux deux personnes concernées.
  - Session et compte : `POST /api/logout`, `DELETE /api/account` (efface aussi les cafés).
  - Plus de messagerie : `POST /api/messages` répond 404 (v25). `/api/state` garde un champ `messages` toujours vide, seulement pour qu'un onglet ouvert avant la mise à jour ne plante pas ; à retirer après la finale.
- **Synchronisation :** chaque écriture appelle `bump()`, qui incrémente un compteur de version. La page interroge `/api/state?since=` toutes les 3 s.
- **Sécurité :**
  - Contrôle de l'en-tête `Host` contre le DNS rebinding : seuls localhost, 127.0.0.1 et `[::1]` passent, plus les IP et `.local` en mode `--lan`.
  - Visibilité filtrée côté serveur. Les swipes des autres ne sortent que s'ils sont des J'aime publics (`pub=1`).
  - Fichiers servis : liste blanche, la page seulement (v23). Avant, `GET /stereo.DB` renvoyait toute la base sous macOS et Windows, dont les noms de fichiers ignorent la casse : en `--lan`, n'importe quel appareil du Wi-Fi pouvait la télécharger. `dev/tests/test_static_files.py` le vérifie.
- **Réglages (`prefs`) :** renvoyés à leur seul propriétaire. Depuis v23, ils contiennent `swStat` : la liste des matchs du compte, `[id, t, k, n, reçu]`, où `k` et `n` comptent les cartes swipées et aimées au moment du match. C'est ce que lit `dev/stats.py`.

## 7. Fonctionnalités en place

- **Connexion :** e-mail Mediawan, code à l'écran, profil (prénom, poste, label, pays), 4 œuvres favorites. Un écran d'humeur « Ce soir » suit, et une intro animée « Curtain up » existe.
- **Accueil :** onglets Abonnements et Tout le groupe, un bandeau qui défile, des cartes de publication. Double-tap = J'aime, 3 réactions (Super choix, Moi aussi, Inspirant), commentaires avec contrôle de bienveillance, Signaler, Recommander (avion en papier).
- **Explorer :** mosaïque façon Instagram, recherche dans les collègues et les 6 974 œuvres, rangées façon Netflix par média, filtre « Produit par Mediawan ».
- **Fiche d'une œuvre :** scène média (bande-annonce YouTube ou Steam, extrait audio, images de la bande-annonce en secours), résumé, ajout aux listes. Un **aperçu au survol** existe sur ordinateur.
- **Publier :** note, statut, texte, visibilité, favori. Noter, c'est publier.
- **Profils, listes, notifications :** pastilles, toasts. Les collègues fictifs s'abonnent parfois en retour au bout de quelques minutes.
- **Paramètres :** « Ce que les suggestions utilisent de vous » (genres activables ou désactivables), visibilité par défaut, langue, son.
- **Tendances :** agrégats seulement, groupes de 10 personnes minimum. Une simulation intégrée (`SIM`) donne 31 % d'abonnements transfrontaliers spontanés, 74 % de suggestions transfrontalières sans bonus et 99 % avec bonus (75 et 96 % avant v28). La visite guidée cite ces chiffres en dur : `dev/tests/test_vectors.py` vérifie qu'ils restent égaux à `SIM`.
- **Visite guidée** « Tune in », fiche « Sources des données ».
- **v21 · Swipe (« pile du jour ») :**
  - **Pile :** une fois par jour, à l'ouverture, 15 œuvres à trier (10 de plus à la demande). Droite = J'aime, gauche = Pas pour moi, haut = À voir (l'œuvre passe au statut « À voir », en privé). Boutons, glisser et flèches du clavier marchent.
  - **Construction (`swBuild`) :** score = similarité de goût + 0,35·min(nb de fans d'un autre label ou pays ; 5)/5 + 0,25 si Mediawan + bruit déterministe du jour. Les œuvres aimées par de vrais comptes sont intercalées en positions paires, avec au plus 40 % d'un même type. Les J'aime de vrais collègues arrivés en direct s'insèrent dans la pile restante (`swRemote`).
  - **Match « En stéréo ! » :** déclenché au moins 2 œuvres aimées en commun avec un collègue d'un autre label ou d'un autre pays. Les vrais comptes passent en premier. Pour les collègues fictifs, un match au plus toutes les 4 J'aime. L'écran s'affiche chez les deux (environ 3 s plus tard chez l'autre), avec Suivre en un clic. On swipe des œuvres, jamais des personnes.
  - **Vie privée :** les swipes ne sont jamais publiés. Seuls les J'aime publics (visibilité par défaut ≠ « moi ») servent au calcul.
  - Onglet « Swipe » avec badge du nombre restant, bandeau en haut de l'accueil, notifications de match.
- **v22 · Son des bandes-annonces :**
  - Les navigateurs démarrent les vidéos en muet. Le bouton haut-parleur montre l'état réel. Quand le navigateur bloque le son, il devient « Activer le son », et un clic (vrai geste) remet le son sans jamais le couper ailleurs.
  - Correctif unique : si l'ancien bouton avait coupé le son (`S.snd=false`), il revient au premier chargement de v22 (clé `st-snd22`).
  - Le premier clic débloque le lecteur audio partagé (extraits de 30 s dans Safari).
  - Délai avant d'abandonner une vidéo YouTube : 9 s au survol, 15 s dans la fiche.
  - En `file://`, un message explique que YouTube bloque la vidéo.
- **v23 · Typographie et mesure des tests :** espaces insécables dans tout le français visible, séparateur de milliers dans l'intro (« 6 974 »). Chaque match « En stéréo ! » enregistre `k` et `n` et part dans les réglages du compte pour `dev/stats.py`. Rien de nouveau n'est affiché ni publié.
- **v24 · Premier lancement et finitions :** page en français pour un navigateur français ; exemple d'e-mail traduit ; code à usage unique déjà rempli ; un toucher sur un favori ne met à jour que la couverture touchée (171,7 → 2,5 ms par toucher sur un téléphone moyen, au lieu de reconstruire 157 couvertures) ; sur téléphone, l'invitation à la visite attend qu'on quitte la pile du jour puis se place au-dessus de la barre du bas ; « 31 % » dans Tendances ; bouton de fermeture des fiches traduit ; mention « prototype » plus lisible et sur une ligne sur téléphone. Audit axe-core : 0 violation (contre une de contraste par écran avant).
- **v25 · Esprit Tinder/Hinge, vraies bandes-annonces, fluidité :**
  - La carte du dessus de la pile joue sa bande-annonce sans le son au bout de 0,9 s, comme une vidéo de profil, recadrée plein cadre. Elle s'arrête quand la carte est swipée ou qu'on quitte la page (`swVidArm`, `swVidStop`) ; depuis v26, glisser la carte la met seulement en pause.
  - Les cartes musique, podcast et livre ont un bouton ▶ « Écouter un extrait de 30 s » (geste volontaire : jamais de son imposé).
  - L'écran « En stéréo ! » joue en fond la bande-annonce d'une œuvre commune, assombrie, et l'arrête à la fermeture.
  - Messagerie retirée partout (188 lignes ou propriétés de la page, endpoint et table côté serveur). Effet de bord corrigé : `badges()` écrivait le nombre de messages (0) dans le badge du swipe.
  - Fluidité, mesurée sur téléphone émulé (390 px, CPU ×4, sans GPU) : défilement du fil 13 → 57 images/s, d'Explorer 11 → 35, swipe 12 → 49, délai médian d'une interaction 664 → 216 ms. Cause trouvée par élimination : l'aurore floutée (calque fixe plus grand que l'écran, `blur(64px)`, trois disques animés en `mix-blend-mode`) et le grain animé. Sur téléphone ils deviennent statiques ; partout, le décor se met en pause pendant un défilement ou un glisser (`html.is-moving`).
- **v26 · Une bande-annonce dure au moins 10 s (1er déc., règle 9) :**
  - YouTube (`ytTrailer` remplacée dans le bloc v26) : le lecteur officiel donne la durée (`getDuration()`), parfois juste après le début de la lecture seulement. L'affichage attend donc ce chiffre (2 s au plus, les images du film restent à l'écran) : moins de 10 s → la vidéo n'est jamais montrée et son identifiant est écarté pour la session (`TRSHORT`) ; moins de 24 s dans un aperçu → départ à 0 au lieu de 14 s ; le fondu de 0,9 s masque le retour à 0.
  - Un aperçu qui arrive à la fin repart (au lieu de l'écran de fin YouTube), avec un garde-fou contre les relances en rafale (une par 3 s au plus).
  - Steam (`trVidFit`) : une vidéo de moins de 10 s est retirée, l'affiche reste.
  - Pile : la synchro (toutes les 3 s) qui ajoute les J'aime des collègues ne redessine plus que les cartes sous celle du dessus ; avant, elle coupait et relançait la bande-annonce en cours à chaque nouveauté. Glisser la carte met la vidéo en pause (`swVidHold`), elle reprend si la carte revient au centre (y compris après un `pointercancel`).
  - Les durées ne peuvent pas être vérifiées depuis le conteneur de développement : YouTube renvoie ses pages vidéo vers une vérification anti-robot. La règle est donc appliquée dans le navigateur, par le lecteur officiel, pour toutes les vidéos, y compris les futures (TMDB).
- **v27 · Une vidéo = une œuvre (2 déc., règle 10) :**
  - Mesure avec les lignes de `describe()` : bandes-annonces 259/259, images seules 700/700, Steam 182/182, œuvres (titre normalisé + année + type) 6 974/6 974. Partout unique = count et freq = 1 : aucun doublon. Avec freq = 1, `top` n'est que la première valeur rencontrée (pandas départage les égalités ainsi), pas un vrai mode.
  - `trDedupe()`, au chargement : la première œuvre dans l'ordre du catalogue (œuvres cœur, puis catalogue par popularité) garde la vidéo, les bandes-annonces passent avant les images seules, une œuvre suivante retombe sur ses images ou son affiche. `TRDUP` compte les retraits (0 aujourd'hui).
  - Sources, même tableau sur les chaînes YouTube des 259 bandes-annonces : 115 chaînes, top « Rotten Tomatoes Classic Trailers » (chaîne de Rotten Tomatoes, groupe Fandango), freq 36, soit 14 %.
  - Vérification en ligne du 2 déc. : 259 sur 259 toujours lisibles ; 3 vidéos d'images seules devenues privées (x222018, x824133, x1129308) retirées de `YTF`.
  - La moissonneuse TMDB garde les 5 meilleures vidéos de chaque œuvre (`cands`), pour qu'à l'intégration chaque œuvre reçoive sa meilleure vidéo encore libre.
- **v30 · Stereo en appli (3 déc.) :** demande d'Ézéchiel (« tu peux pas en faire une appli »). Une appli web installable (PWA), pas une appli native : une appli App Store demanderait Xcode, un compte Apple et un passage par les serveurs d'Apple (règle 1), impossible avant la démo.
  - Installée depuis l'écran d'accueil (iPhone : Partager → « Sur l'écran d'accueil » ; sur iOS 26, tout site ajouté s'ouvre en appli par défaut), depuis Chrome ou Edge sur ordinateur (`localhost` est un contexte sécurisé : Chrome la juge installable, vérifié par `Page.getInstallabilityErrors`) ou depuis Safari sur Mac (Fichier → « Ajouter au Dock »). Elle s'ouvre en plein écran avec son icône et parle au même serveur local : rien ne part en ligne.
  - Dans la page : balises `manifest`, `apple-mobile-web-app-*` (barre d'état `black`, opaque, pour ne jamais passer sous l'heure), `apple-touch-icon`, 12 `apple-touch-startup-image`. Un petit script en tête ajoute `html.app` et `viewport-fit=cover` quand la page est ouverte en appli (`navigator.standalone` ou `display-mode: standalone`) ; le CSS `html.app` utilise `env(safe-area-inset-*)` (variables `--sat`, `--sab`, `--sal`, `--sar`) pour la barre du bas, les fiches, l'écran de match et le message flottant. En onglet de navigateur, rien ne change.
  - Pas de service worker : une copie en cache pourrait garder un testeur sur une ancienne version. Chrome n'en exige plus pour installer (depuis Chrome 112 sur ordinateur, 108 sur Android).
  - Guide d'installation (`instSheet`) : étapes de l'appareil utilisé (`APPOS` : ios, android, mac, desk), bouton « Installer Stereo » quand le navigateur le propose (`beforeinstallprompt`), les autres appareils repliés. Entrées : bandeau sous le duo sur l'accueil d'un téléphone en navigateur (« Masquer » mémorisé dans `S.instDis`, par appareil), bouton « Installer l'appli » dans le profil, lien dans le pied de la colonne de droite. Rien de tout cela dans l'appli elle-même, ni quand la page est ouverte comme fichier (`instOK()` exige `SRV.on`).
  - **Pile sur téléphone (`swFit`)** : mesuré pendant ce travail, les boutons ✕ ♥ étaient cachés sous la barre du bas sur un vrai iPhone (de 131 px sur un iPhone 14 dans Safari, 664 px de haut ; les tests v29 utilisaient 844 px, sans les barres de Safari). La carte prend maintenant la hauteur qui reste entre le duo et la barre du bas (200 à 520 px), calculée à chaque rendu et quand la largeur change (pas à chaque redimensionnement : les barres de Safari vont et viennent au défilement), avec un en-tête de pile plus compact. Carte et boutons tiennent sur 7 des 8 écrans testés : iPhone 14 Safari 222 px, barre repliée 303, appli 333 ; Pro Max Safari 298, appli 409 ; Android 338 ; iPhone SE en appli 205. Seul l'iPhone SE dans Safari, barre déployée (548 px), demande de défiler.
  - `server.py --lan` affiche aussi, sur Mac, l'adresse Bonjour (`http://<nom>.local:8765/`, fonction `local_name`) : un iPhone la retrouve sur n'importe quel Wi-Fi ou partage de connexion, donc l'appli installée continue de marcher quand l'adresse IP du Mac change.
- **v29 · Fluide, simple, et une vraie rencontre (3 déc.) :**
  - Fluidité, mesurée sur téléphone émulé (390 px, CPU ×4, sans GPU), v28 → v29 : défilement de l'accueil 54 → 60 images/s (images en retard 4,5 → 0 %), d'Explorer 32 → 35, swipe 41 → 55, délai médian d'un toucher 300 → 220 ms (maximum 584 → 384), tâches longues au démarrage 1 518 → 1 074 ms. Causes : le verre liquide SVG (`LG.ok=false` le coupe : il réfractait la page derrière chaque barre à chaque image et coûtait 164 ms d'`afterRender` sur Explorer), le flou d'arrière-plan sur téléphone (supprimé, barres et fiches presque opaques), `blobs()` qui forçait une mise en page complète après chaque rendu (repoussé à l'image suivante), et l'accueil qui dessinait 50 publications à chaque geste (20, puis 20 de plus en approchant de la fin, `FEEDN`). Les publications hors écran ont `content-visibility:auto` ; essayé aussi sur Explorer, où il dégradait le défilement.
  - Pile plus simple : « 1 Swipez · 2 Match · 3 Café » remplace le paragraphe d'explication (masqué après 5 swipes), la carte est un peu plus basse sur téléphone pour que ✕ et ♥ restent au-dessus de la barre du bas. Sur ordinateur, la carte prend la hauteur que laisse la fenêtre (`clamp(212px, 100vh − 438px, 560px)`, en-tête compacté sous 760 px) : ✕ et ♥ restent visibles de 620 à 1 180 px de haut, donc sur un portable 1366 × 768 (657 px utiles dans Chrome), vérifié par capture.
  - **Duo du jour** (`duoToday`, `duoStrip`, `duoSheet`) : voir la section 8. Son bandeau est en haut de la pile et remplace le bandeau de la pile sur l'accueil ; sa fiche montre son rang, les genres et œuvres en commun et ses coups de cœur. « Swiper les coups de cœur de … » (`duoGo`) met jusqu'à 5 de ses œuvres aimées en tête de pile, avec un ruban (`s.duoW`) ; `swCands` fait passer le duo devant les autres collègues fictifs (jamais devant un vrai compte) et sans l'attente d'un match toutes les 4 J'aime.
  - **Café** (`meetAsk`, `meetYes`, `meetScreen`, `meetSync`) : bouton en tête de l'écran « En stéréo ! » et dans la fiche du duo ; chez l'autre, l'invitation remplace l'écran de match de la même personne, sinon attend qu'il se ferme (`MEETQ`). Un écran de match qui arrive pendant un écran de café (invitation ou rendez-vous) n'est pas affiché : garde en tête de `swMatchShow` (le match est déjà enregistré par `swRecord`, il reste dans « Vos matchs »). Sans elle, le match d'un vrai compte, affiché par `swRemote` 150 ms après la synchronisation, pouvait recouvrir l'invitation arrivée dans la même synchronisation. Acceptation : « C'est un rendez-vous ! », une question tirée des œuvres communes (`icebreak`), l'adresse de l'autre entre vrais comptes (`REALMAIL`, depuis `/api/state`), un lien `mailto:` (le prototype n'envoie rien). Collègue fictif : acceptation locale au bout de 3,2 s, jamais d'adresse. Notifications pour les deux cas.
  - Visite guidée : 9 étapes, avec une étape « Votre pile et votre duo » en deuxième ; l'ouverture et la fin parlent de la boucle swipe → match → café.
- **v28 · Vecteurs de goûts aidés par describe() (2 déc.) :** voir la section 8. Demande d'Ézéchiel : utiliser unique, freq et top pour aider la vectorisation. Aussi : les textes français de la visite guidée (`TOUR`, `TU`) passent maintenant par `frTypo` comme `T.fr`.

## 8. Algorithme de suggestion (à garder cohérent avec le pitch)

- Chaque personne est un **vecteur sur 31 genres neutres** : `wdims(w)` donne `section:genre` (tables `SECT` et `GEN`). Chaque œuvre aimée (note ≥ 4 ou favorite, non privée) répartit un poids de 1/(nombre de ses genres) sur ses dimensions (`vecFrom`). La similarité est le cosinus (`cosine`).
- **Pondération v28, dans le cosinus seulement (`tasteVec`) :** `describe()` sur la colonne « genre » des J'aime des collègues fictifs donne count 793, unique 31, top `screen:drama`, freq 123 (16 % des lignes, présent dans 51 % des profils) ; un profil n'a que 4,3 genres distincts en moyenne. D'où deux règles :
  - **top :** un genre présent dans plus de 40 % des profils (`VTOP`, aujourd'hui le drame seul) compte pour moitié (`VTOPW`), comme un mot vide en traitement de texte ;
  - **unique :** les profils sont creux (4 genres sur 31), alors chaque média (`screen`, `books`, `games`, `music`, `audio`) reçoit aussi une dimension `section:*` égale à 0,5 × la somme de ses genres (`VSEC`).
  - `vecFrom` et `vecOf` restent bruts : le profil, les réglages de confidentialité et les « genres en commun » montrent ce que la personne aime vraiment. La fréquence documentaire est recalculée quand `ENTRIES` ou `EMP` changent (`vecDF`).
  - La pile (`swBuild`, redéfinie en v28) compare chaque œuvre à mon vecteur avec ce même cosinus. Pour des vecteurs bruts, c'est exactement le calcul d'avant (poids plat par genre).
  - **Mesure (banc d'essai du 2 déc.) :** vérité terrain = les 2 à 3 familles de goût cachées (`e.cl`) qui génèrent les J'aime des collègues fictifs. Sur la population de la page, les 5 collègues suggérés partagent une famille dans 79,9 % des cas contre 76,3 % (+3,6 points, IC 95 % apparié [+1,6 ; +5,7]) ; NDCG@10 +2,3 [+1,2 ; +3,5]. Sur 4 populations jamais vues (autres graines du générateur, 608 personnes) : P@5 +2,6 [+1,4 ; +4,0], NDCG@10 +1,7 [+1,1 ; +2,3]. Pile du jour : cartes conformes aux goûts +0,3 [−0,1 ; +0,8], match dès la 1re pile +0,2 [−1,1 ; +1,4] (pas d'effet significatif).
  - **Rejeté sur le même banc :** l'IDF sur tous les genres, instable d'une population à l'autre (P@5 −1,1 point sur celle de la page, +4,3 sur la graine 20261130) : avec 5 J'aime par personne environ, les genres rares amplifient le bruit. Aussi : ses versions lissée ou plafonnée, `min_df`, le centrage (cosinus ajusté). La v28 reste positive sur les 5 populations testées (P@5 +1,7 à +3,6 points). Le seuil de 40 % et les deux 0,5 sont des choix simples, pas optimisés finement.
- **Duo du jour (v29, `duoToday`)** : une fois par jour et par compte, le premier de `suggest(moi, 0,5, 14)` qui est d'un autre label ou d'un autre pays et avec qui je n'ai pas déjà de café, en prenant un vrai compte s'il y en a un dans la liste. Son rang affiché est la part des collègues dont le goût (`suggest` sans bonus) est plus faible que le sien (`tastePct`) : pas un pourcentage inventé.
- **`suggest(u, boost, n)`** : goût = 0,75·cosinus + 0,25·Jaccard (œuvres aimées en commun). Le score est multiplié par (1 + boost) si l'autre personne est d'un autre label, et encore par (1 + boost) si elle est d'un autre pays. Le boost vaut 0,5 dans l'appli, 0 pour la référence.
- Les genres désactivés dans les paramètres (`S.mute`) sont retirés du vecteur.
- **Fil « Tout le groupe » (`feedEveryone`) :** score = (1 + réactions, +8 pour un vrai compte) / (âge en heures + 2)^1,5. Au plus 3 publications d'un même pays sur 6 consécutives.
- Pas de filtrage collaboratif (une dizaine de notes par personne au lancement, c'est trop peu) et pas d'IA externe.

## 9. Chiffres du pitch et leur origine

| Chiffre | Origine |
| --- | --- |
| 31 % des abonnements spontanés traversent une frontière | Simulation intégrée (`SIM`), 152 collègues fictifs |
| Suggestions transfrontalières de 74 à 99 % (75 à 96 % avant v28). Slide 8 : 74 / 94 / 99 / 100 % pour λ = μ = 0 / 0,25 / 0,5 / 1, et proximité des goûts cachés 0,29 / 0,28 / 0,27 / 0,27 (0,26 en v27 ; 0,17 au hasard) | Même simulation (`SIM`), boost 0 contre 0,5 ; le balayage de λ est la dernière ligne de `python3 dev/bench_vectors.py`. **v28 gardée le 2 déc. (décision d'Ézéchiel)** : deck (slides 6 et 8) et texte du pitch (onglets FR et EN) à aligner sur ces chiffres ; l'écran Tendances et la visite guidée les affichent déjà. |
| « Avec 4 favoris, la proximité atteint déjà 0,41 » (slide 8) | Protocole d'origine introuvable. Avec des nouveaux venus tirés comme les collègues fictifs (4 favoris, 5 suggestions, bonus 0,5), on obtient 0,24 en v27 et 0,25 en v28 : à recalculer depuis la conversation d'origine, ou à retirer. |
| Duo du jour : en swipant d'abord ses coups de cœur, 72 % des nouveaux venus matchent avec leur duo dès leur première pile (26 % sans ce geste), souvent dès le 1er J'aime ; match tout court 93 → 96 % | `python3 dev/bench_vectors.py`, dernière ligne : 400 nouveaux venus aux goûts cachés, 15 premières cartes, 1 aimée sur 2 (protocole différent de `sim_swipe.py`, d'où 93 % au lieu de 83 % sans le duo) |
| Fluidité v29 : accueil 60 images/s, swipe 41 → 55, délai médian d'un toucher 300 → 220 ms | Mesure v28 → v29 du 3 déc. 2026, même téléphone émulé et mêmes scénarios que la ligne v25 |
| Vectorisation : les 5 collègues suggérés partagent un goût caché dans 80 % des cas (76 % avant v28, 56 % au hasard) | Banc d'essai du 2 déc. 2026 (section 8), confirmé sur 4 populations synthétiques jamais vues (+2,6 points [+1,4 ; +4,0]) |
| Objectif phare : 40 % des nouveaux abonnements transfrontaliers | Hypothèse de l'équipe, à valider en pilote |
| 91 % de bons titres dans le top 3 sur 32 vrais titres | Test réel du 25 nov. 2026 (`runLab`) |
| Le lancement dépasserait 10 fois le quota YouTube, d'où un cache partagé | Quotas YouTube Data API (slide 5) |
| 83 % des nouveaux venus ont un match dès leur 1re pile (médiane : 5e J'aime) | `dev/tests/sim_swipe.py` du 27 nov. : 30 utilisateurs, 1 carte aimée sur 2 (60 % à 1 sur 3). Le chiffre varie de quelques points selon le jour (87 % le 29 nov.) : « plus de 8 sur 10 » est une formulation sûre. v28 : `sim_swipe.py` n'est pas dans le dossier de Claude Code ; `dev/bench_vectors.py` (même protocole, 1 carte aimée sur 2) ne trouve pas d'écart significatif (+0,2 point [−1,1 ; +1,4] sur 1 600 nouveaux venus). |
| Chiffres des tests utilisateurs (« [N] utilisateurs », « [un résultat chiffré] ») | `python3 dev/stats.py --depuis 2026-11-30 --exclure <comptes de démo>` : testeurs, pile terminée, match dès la 1re pile (à comparer au 83 %), matchs suivis d'un abonnement, abonnements transfrontaliers avec leur repère « au hasard ». Intervalles de Wilson à 95 %. |
| Fluidité : défilement 13 → 57 images/s, swipe 12 → 49, délai médian 664 → 216 ms | Mesure v24 → v25 du 29 nov. 2026, téléphone émulé (390 px, CPU ×4, sans GPU), mêmes scénarios. Un vrai téléphone est plus rapide ; c'est l'écart qui compte. |
| 259 bandes-annonces vérifiées, 182 jeux avec bande-annonce Steam | `dev/check_trailers.py` du 29 nov. 2026 (oEmbed), refait le 2 déc. (259/259) ; avant, 166 vraies bandes-annonces sur 1 124 identifiants |
| Une vidéo = une œuvre : unique = count (259/259, 700/700, 182/182), 115 chaînes, la plus fréquente à 14 % | Tableau describe() de `dev/check_trailers.py` du 2 déc. 2026 |
| Mediawan : une centaine de labels, une quinzaine de pays, 1,5 Md€ de CA, environ 1 500 salariés, une quinzaine de personnes par label | Sources en pied de la slide 3 du deck (audition de P.-A. Capton à l'Assemblée nationale, AFP, Axios, Variety, brief) |

Si tu changes l'algorithme ou le swipe, relance les simulations et signale tout chiffre du pitch qui bouge.

Attention à l'abonnement transfrontalier mesuré en test : pour un testeur français, suivre au hasard des collègues fictifs en donne déjà environ 54 % (82 sur 152 sont hors de France). Un résultat au-dessus de 40 % ne prouve donc rien sur l'objectif phare, que seul un pilote avec de vrais salariés peut tester. `dev/stats.py` affiche ce repère à côté du chiffre.

## 10. Limites connues et pistes

- **Bandes-annonces :**
  - Fait en v25 : chaque identifiant est vérifié par oEmbed (existe, s'intègre, n'est pas le film payant). Les œuvres cœur ont été complétées une à une à partir des chaînes officielles (NEON, A24, Warner, Pathé, Gaumont, Netflix, HBO, Apple TV, FX, BBC Earth, PlayStation, Nintendo…). Une vidéo peut disparaître ou être bloquée plus tard : relancer `dev/check_trailers.py` avant la finale.
  - Le catalogue Wikidata reste peu couvert (séries surtout : 17 sur 1 164). Piste : une clé TMDB gratuite donnerait les bandes-annonces officielles de presque tous les films et séries (identifiants TMDB déjà dans Wikidata, P4947 et P4983).
  - Safari peut garder YouTube muet même après le bouton : il faut le haut-parleur du lecteur dans la fiche. Pour la démo, utiliser Chrome.
- **Messagerie :** retirée en v25 (`dev/tests/test_no_messaging.py` le vérifie).
- **Fichiers servis :** fait en v23 (liste blanche : la page seulement), élargi en v30 aux fichiers de `app/` (motif strict, `test_static_files.py` vérifie 32 chemins refusés).
- **Appli (v30) :** sur Android, en Wi-Fi local (`http://`), Chrome n'installe pas une vraie appli : le raccourci s'ouvre dans Chrome (le plein écran demande `https`). Sur iPhone, l'appli a sa propre session (il faut se reconnecter une fois dedans). L'adresse enregistrée à l'installation comprend le port : garder 8765 (une seule fenêtre du serveur) et, sur iPhone, installer depuis l'adresse `.local`. Écrans de lancement : seulement en portrait, pour 12 tailles d'iPhone ; ailleurs, un écran uni le temps du chargement.
- **Connexion du prototype :** l'API renvoie le code à usage unique (il s'affiche à l'écran) et `/api/state` donne l'e-mail de chaque compte. Sur un même Wi-Fi, n'importe qui peut donc ouvrir n'importe quel compte. C'est voulu pour la démo ; en production, ce serait le SSO de Mediawan.
- **Synchronisation (hypothèse non observée) :** `pick` dans `srvMerge` remplace toujours la base par l'état du serveur. Une lecture partie avant un envoi et revenue après pourrait donc annuler un instant un changement local, qui reviendrait au tour suivant (environ 3 s). À vérifier si un abonnement « clignote ».
- **Mode aperçu (claude.ai) :** ni affiches ni vidéos, c'est normal.
- **Vrai déploiement :** il faudrait le SSO Mediawan, un envoi d'e-mails, un hébergement validé par Mediawan et la modération. Hors périmètre et **interdit pour l'instant** (règle 1).

## 11. Tests

Installation, une fois :

```bash
pip install playwright && python3 -m playwright install chromium
```

Commandes :

```bash
node -e "const h=require('fs').readFileSync('stereo-prototype.html','utf8');const m=[...h.matchAll(/<script(?![^>]*src)[^>]*>([\s\S]*?)<\/script>/g)];for(const x of m)new Function(x[1]);console.log('syntaxe OK')"
python3 dev/tests/test_swipe_match.py   # 2 vrais comptes sur un serveur jetable : pile, match Camille–Tom, écran chez Tom, notification
python3 dev/tests/test_sound.py         # faux lecteur YouTube strict : « Activer le son » apparaît, un clic remet le son (fiche et survol)
python3 dev/tests/sim_swipe.py 30       # simulation du « 83 % » (environ 5 min)
python3 dev/tests/test_static_files.py  # bibliothèque standard : seule la page est servie (stereo.DB, CLAUDE.md… → 404)
python3 dev/tests/test_stats.py         # bibliothèque standard : dev/stats.py sur un scénario connu, base intacte
python3 dev/tests/test_match_stats.py   # Tom puis Camille : match au 3e J'aime, rang envoyé au serveur, compté par stats.py (≈ 10 s)
python3 dev/tests/test_typo_fr.py       # aucune espace ordinaire dans le français, anglais intact, intro « 6 974 » / « 6,974 »
python3 dev/tests/test_first_run.py     # v24 : premier lancement sur téléphone en français, de l'intro à l'accueil (≈ 30 s)
python3 dev/tests/test_no_messaging.py  # v25, bibliothèque standard : plus aucun code de messagerie, POST /api/messages → 404
python3 dev/tests/test_trailers.py      # v25-v27 : faux lecteur YouTube strict ; carte du dessus qui joue, pause au glisser puis reprise, synchro qui ne coupe pas, règle des 10 s (y compris durée connue en retard), Steam, écran de match, images seules, doublon injecté retiré
python3 dev/tests/test_unique.py       # v27, bibliothèque standard : une vidéo = une œuvre (describe : unique = count, freq = 1), describe() = pandas
python3 dev/tests/test_meets.py        # v29, bibliothèque standard : API du café (sans texte, une par paire, visible des deux seuls intéressés, seule la personne invitée accepte, effacée avec le compte)
python3 dev/tests/test_app.py          # v30 : manifeste installable, icônes et écrans de lancement aux bonnes tailles, guide par appareil, appli plein écran au-dessus de la barre d'accueil, pile qui tient sur 7 écrans de téléphone (≈ 40 s)
python3 dev/tests/test_duo.py          # v29 : duo = Tom pour Camille, ses coups de cœur en tête, match, café, invitation chez Tom, rendez-vous des deux côtés, collègue fictif sans adresse, boutons au-dessus de la barre (≈ 30 s)
python3 dev/tests/test_vectors.py      # v28 : hypothèses du réglage (describe), pondération dans le cosinus seulement, P@5 ≥ 79 % sur les goûts cachés, pile, visite = SIM
python3 dev/bench_vectors.py            # v28 : compare des vectorisations sur les goûts cachés (P@5, NDCG, SIM, pile), IC 95 % appariés, puis les chiffres de la slide 8 et ceux du duo du jour ; --graine N pour une population jamais vue (≈ 1 min)
python3 dev/check_trailers.py          # v25-v27 : tableau describe (unicité, hors ligne), puis revérifie toutes les bandes-annonces en ligne (oEmbed) ; --hors-ligne pour le tableau seul
```

- Les tests ne touchent jamais à `stereo.db` : ils copient l'appli dans un dossier temporaire et coupent Internet (images remplacées par une image neutre).
- Pour une autre version de Chromium, définis `STEREO_CHROME=/chemin/vers/chrome`.
- Dans les tests Playwright, attends avec `wait_for_function(…, polling=200)` et sur `#swm:not([hidden])`, pas sur la classe `on` : elle est posée par `requestAnimationFrame`, et une page de test qui n'est pas au premier plan peut ne plus recevoir d'images (cause probable du seul échec intermittent de `test_duo.py`, 1 sur une trentaine de passages, à l'étape du collègue fictif ; corrigé ainsi le 3 déc.).
- Pour exposer d'autres fonctions internes, `helpers.test_copy("window.__t={…};")` crée une copie de la page avec un crochet. Les tests v23 à v29 sont autonomes (sans `helpers.py`) : ils injectent `window.__ev=s=>eval(s);`, qui donne accès à toute la portée de bloc.
- Avec l'API synchrone de Playwright, n'intercepte que les URL externes : `ctx.route(re.compile(r'^(?!http://127\.0\.0\.1:PORT/)'), …)`. Une requête interceptée attend que le test rappelle Playwright, si bien qu'un appel à l'API locale resterait suspendu pendant un `time.sleep` ou une requête `urllib`.

À vérifier à la main avant une démo :

- deux fenêtres en mode serveur (Tom en navigation privée) ;
- le scénario du swipe de `LISEZ-MOI.md` ;
- la bascule FR/EN ;
- un affichage mobile (390 px de large).

## 12. Démo On the Grill 2 (partie 5, Ézéchiel)

1. Avant la démo :
   - **avant le reset**, si les tests ont eu lieu dans ce dossier : `python3 dev/stats.py --depuis 2026-11-30 --exclure camille.durand@mediawan.com,tom.baker@mediawan.com`, puis copier `stereo.db` (par exemple en `stereo-tests-2026-12-03.db`), car le reset efface les données des tests ;
   - `python3 server.py --reset` (avec l'accord d'Ézéchiel) ;
   - créer d'abord **Tom** (fenêtre privée, Royaume-Uni, 4 favoris) ;
   - puis **Camille** (« Utiliser un compte démo », 4 favoris différents de ceux de Tom) ;
   - bouton FR dans chaque fenêtre (inutile si Chrome est en français : la page s'ouvre en français) ;
   - ne swiper avec personne avant la démo.
2. En direct : Camille montre son duo du jour (Tom), touche « Swiper les coups de cœur de Tom » et aime les cartes au ruban. « En stéréo ! » s'ouvre à la 2e œuvre commune, elle clique « Proposer un café de 15 min » ; chez Tom, l'écran devient « Camille vous propose un café », il accepte, et « C'est un rendez-vous ! » s'affiche chez les deux avec l'adresse de l'autre. Variante courte : Camille aime les cartes « Aimé par Tom » et clique « Suivre Tom ». Si l'ordinateur a Internet, la bande-annonce d'une œuvre commune joue en fond de l'écran « En stéréo ! » chez les deux. La fenêtre de Tom doit déjà être ouverte : un match arrivé pendant qu'elle était fermée devient une notification, sans écran.
3. Après chaque répétition, repartir de zéro : un match déjà vu ne se rejoue pas.
4. Variante v30, plus « appli » : Tom sur un iPhone où Stereo est installée (lanceur Wi-Fi, partage de connexion de ce téléphone, adresse `.local`), Camille sur l'ordinateur. L'invitation au café et le rendez-vous arrivent alors sur le téléphone, et Tom n'a plus besoin de fenêtre privée. À répéter une fois avant : le Wi-Fi de l'école isole souvent les appareils.

## 13. Ce qui vit sur claude.ai (pas dans ce dossier)

Ces fichiers se modifient depuis la conversation Claude d'origine ou leur éditeur, pas avec Claude Code.

- **Deck** « Stereo — On the Grill 2 » (10 slides, en français) : https://claude.ai/artifact/CDd1DcmeWeTNxcRUgCWCv3
  - Deux slides par orateur, dans l'ordre de la grille : 1–2 cadrage, 3–4 contexte, 5–6 données, 7–8 approche, 9–10 plan et preuve de concept.
  - La slide 9 s'intitule « Ce qui a changé grâce à vous » (swipe et match).
- **Texte du pitch** : https://claude.ai/artifact/MLXoZKsXeNRM9uDLyVmP3K
  - Deux onglets : français et ancienne version anglaise de secours, sans le swipe. Le document contient aussi les questions-réponses par orateur et la check-list.
  - À compléter : « [N] utilisateurs » et « [un résultat chiffré] » avec les résultats des tests du 30 nov. au 3 déc.
- **Prototype public** (aperçu sans médias) : https://claude.ai/artifact/YbAV6ESJhjNm55TMQBhF6n
- **Vidéo de démo :** `demo-stereo-fr.mp4`, envoyée dans la conversation.

## 14. Historique

- **v1 à v17 :** itérations de design (couleurs, verre, exploration, intro, confidentialité, style Instagram).
- **v18 :** refonte « Stereo » (verre liquide, aperçu au survol, animations, catalogue de 6 974 œuvres, bandes-annonces et extraits audio).
- **v19 :** vrai back-end local et couche sociale.
- **v20 :** interrupteur de messagerie retiré (brief).
- **v21 :** swipe et match (retour d'On the Grill 1).
- **v22 :** son des bandes-annonces fiable.
- **v23 (29 nov., Claude Code) :** le serveur ne sert plus que la page, typographie française partout, mesure des matchs pour `dev/stats.py`.
- **v24 (29 nov., Claude Code) :** audit complet (parcours réel, téléphone et ordinateur, axe-core) et finitions du premier lancement avant les tests.
- **v25 (29 nov., Claude Code) :** messagerie retirée, 259 bandes-annonces vérifiées et 182 jeux Steam, carte du dessus qui joue sa bande-annonce, extrait audio au toucher, bande-annonce sur l'écran de match, fluidité ×4 sur téléphone. Puis les lanceurs Wi-Fi (Mac et Windows) pour ouvrir Stereo sur les téléphones des testeurs.
- **v26 (1er déc., Claude Code) :** règle des 10 s pour les bandes-annonces (règle 9) ; la synchro ne coupe plus la bande-annonce de la carte du dessus ; glisser met en pause au lieu de couper.
- **v27 (2 déc., Claude Code) :** une vidéo = une œuvre (règle 10), mesuré comme `describe()` (count, unique, top, freq) et garanti au chargement ; 3 vidéos d'images seules devenues privées retirées ; test du premier lancement stabilisé (il mesurait parfois le bandeau pendant son animation d'entrée).
- **v29 (3 déc., Claude Code) :** fluidité sur téléphone (verre liquide et flou coupés, accueil par paquets de 20), pile en 3 étapes, duo du jour choisi par les vecteurs de goûts, café sans texte avec acceptation des deux côtés (table `meets`), étape de la visite guidée, pile ajustée à la hauteur des portables (✕ et ♥ visibles dès 620 px de haut).
- **v30 (3 déc., Claude Code) :** Stereo en appli installable (PWA : manifeste, icônes, écrans de lancement, plein écran avec les marges de l'iPhone, guide d'installation), sans service worker ni rien en ligne ; `server.py` sert `app/` par motif strict et affiche l'adresse `.local` ; la pile tient sur l'écran d'un vrai téléphone (`swFit`).
- **v28 (2 déc., Claude Code) :** vecteurs de goûts aidés par `describe()` : le genre « top » amorti, une dimension par média contre la rareté des profils (section 8) ; suggestions transfrontalières 74 à 99 % (au lieu de 75 à 96 %) ; typographie française de la visite guidée.
- **v31 (11 déc., Claude Code) : charte Mediawan**, demandée par Ézéchiel le jour de la finale. Couleurs : fond `#121214`, texte `#F7F8F9`, accent `#73AEC6`, anneaux et halos en dégradé (`#73AEC6`, `#FEDBC9`, `#E4D79E`) ; les rouges fonctionnels restent (badges, « Pas pour moi », serveur hors ligne). Polices : Figtree (interface) et Instrument Serif (titres), sous licence SIL OFL 1.1, intégrées en base64 dans `<style id="brand">` : plus de requête Google Fonts, même rendu hors ligne. Le bandeau « Mode aperçu » ne s'affiche plus en local (127.0.0.1, Wi-Fi local, fichier) : `pvLocal()`. La version présentée en finale affichait aussi le logo des 10 ans de Mediawan et sa signature, tirés de la charte confidentielle du client : ils sont retirés de ce dépôt public et ne doivent pas y revenir.

Pour livrer à l'équipe : un zip du dossier sans `stereo.db`, avec `Lancer Stereo.command`, `Lancer Stereo (Wi-Fi).command` et `server.py` exécutables (chmod 755).
