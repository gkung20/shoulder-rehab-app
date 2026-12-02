# 🦾 Assistant Intelligent de Réhabilitation : Abduction Active de l'Épaule

## Willy, le guide toujours présent

**Willy**, un petit robot guide, reste visible à droite de l’écran dans toutes
les vues : il salue avant la séance, lève le bras avec le patient (en miroir),
fête les répétitions réussies et bouge la bouche au rythme de sa voix (bouche fermée dans
les pauses, entrouverte ou ouverte selon le volume mesuré toutes les 40 ms ; avec une voix
Windows sans audio à mesurer, d'après le texte, environ 5 syllabes par seconde). La voix
française devient la **voix de Willy** (« Cartoon buddy » : voix masculine Tom,
1,45× plus aiguë avec un léger vibrato, `audio.willy_pitch`).
Il ne modifie aucune mesure. Détails : [docs/willy.md](docs/willy.md).

## Accueil de Willy, visite guidée, anglais et français

`app_live_cv.py` s’ouvre sur **l’écran d’accueil de Willy**. À la première
ouverture, Willy salue en anglais et en français, fait choisir la langue, puis
propose d’abord la **visite express** (environ une minute) : règles de sécurité,
bras à exercer, réglage de la caméra avec la silhouette, puis les trois premiers
mouvements guidés. L’autre choix est la **visite complète** (environ 7 minutes) :
règles de sécurité (jamais passées, même avec **Passer**), prénom facultatif, bras,
coach et son, réglage de la caméra, tour de l’écran avec une zone éclairée à la
fois, que Willy montre du bras en tournant la tête vers elle (bouton **Retour**
pour revoir la zone d’avant), démonstration du mouvement
par Willy, puis les trois premiers mouvements guidés. Des points sous la bulle
(●●○○) montrent l’étape de la visite.
Ensuite, Willy accueille le patient (« Bonjour ! On fait vos exercices ? ») et la
séance démarre depuis son bouton **Commencer**. Pendant la séance, ce que dit
Willy s’affiche aussi dans sa **bulle** : l’application reste utilisable son coupé.

- **Langue** : bouton **English / Français** en haut de l’écran ; tous les textes,
  boutons et consignes passent dans la langue choisie.
- **Répliques** : toutes dans `assets/willy/lines.yaml` (EN/FR, une ligne par ID
  du document de scénarios). Modifiez le texte là, jamais dans le code.
- **Prononciation** : `assets/willy/pronounce.yaml` corrige ce que la voix lit, jamais
  l’écran (par exemple « Willy » lu à la française, « coach », « ° » → « degrés »).
  `python tools/pronunciation_check.py` passe chaque réplique au phonétiseur de sa voix
  et signale les mots anglais dans une phrase française, symboles, sigles et nombres
  (résultat : `docs/pronunciation.md`). `python tools/render_voices.py` écrit chaque
  réplique en WAV dans `output/voices`, et toutes à la suite dans `all_fr.wav` et
  `all_en.wav` (avec l’heure de chaque réplique dans `all_fr.txt`) pour tout écouter
  d’un coup ; `--only S1.01 E9` pour quelques-unes.
- **Revoir la visite** (la visite complète) : bouton dans **Aide**, ou `python app_live_cv.py --tour`.
  `--skip-home` ouvre directement la séance (tests, démonstrations).
- **Profil local** (langue, visite faite, prénom, bras, coach, son, jours de
  séance) : `%APPDATA%\Mouvement\profile.json` sous Windows. Aucune image ni mesure
  n’y est enregistrée. Supprimez ce fichier pour revoir la toute première ouverture.
- **Voix anglaise** : `python models/download_models.py voice-en` (Piper
  « en_US-ryan-medium », base de la voix approuvée, même effet Willy). Sans elle,
  une voix Windows anglaise (David, Zira) est utilisée. Licence de Ryan : non
  commerciale, à vérifier avant toute diffusion.

## Plan du kiné : réglages, séries et angle de repos

- **Réglages kiné** : sur l'écran d'accueil de Willy (une fois la visite terminée), le bouton
  « Réglages kiné » ouvre un pavé numérique. Le code est **0000** tant que le kiné ne l'a pas
  changé (bouton « Changer le code » dans les réglages) : changez-le dès la première utilisation.
  Un code modifié est enregistré sous forme de hachage salé (PBKDF2-HMAC-SHA256), jamais en clair.
  Cinq erreurs bloquent le pavé une minute.
- **Le plan du patient** se règle avec de grands boutons − et + dans des limites sûres : bras, zone
  cible (minimum et maximum), repos maximal, temps de maintien, répétitions par série, séries,
  repos entre les séries, séances par semaine, durée maximale, seuils de douleur, exercice assis.
  Sans réglage, le plan reprend les valeurs de `config/exercise_config.yaml`. Les 20 derniers plans
  sont gardés avec leur date dans le profil.
- **Angle de repos** : la calibration mesure l'angle de repos propre au patient (médiane). Le seuil
  de repos devient max(repos maximal du plan, repos mesuré + 8°) et le seuil de montée +7°, pour
  qu'un patient dont le bras reste à 30° soit compté. Si ce seuil se rapproche à moins de 10° de la
  cible, le plan garde ses valeurs et un avertissement s'affiche dans les réglages.
- **Willy parle : beaucoup / normalement / peu** (dernière ligne des réglages) : « beaucoup »
  raccourcit les pauses entre ses phrases, annonce le compte toutes les 3 répétitions et commente
  chaque étape ; « peu » double les pauses, n'annonce que toutes les 10 répétitions et supprime les
  encouragements, les astuces, le « Toujours là ? » et les détails de fin de séance. Les messages de
  sécurité et de douleur, la caméra, les séries et le début et la fin de séance sont toujours dits.
- **Séries** : le compteur affiche « SÉRIE 2/3 » et « 6/10 ». À la fin d'une série, un repos avec
  compte à rebours, puis Willy propose de reprendre ; après la dernière série, la séance se termine
  seule et Willy annonce l'objectif atteint.
- **Exercice** (première ligne des réglages) : « Un bras » (l'abduction d'un bras, comme avant),
  « Deux bras » (les deux bras levés sur les côtés en même temps, `config/exercises/both_arms.yaml`)
  ou « Bras devant » (un bras levé devant soi, caméra à côté du patient, `config/exercises/flexion.yaml`).
  Chaque exercice garde **son propre plan** ; les résultats, l'historique et l'export ne montrent que
  les séances de l'exercice choisi.

### Motivation sans culpabilité

- **La semaine en points** : sur l'accueil de Willy, au-dessus de sa bulle, « Cette semaine ●●●○○ 3/5 » :
  les jours avec une séance depuis lundi, sur l'objectif du plan (séances par semaine, au plus 7).
- **Badges** : première séance, 3 jours de suite, semaine complète (objectif de la semaine atteint),
  100 mouvements depuis le début. Willy fête chacun **une seule fois**, à la fin de la séance qui le
  gagne (E6.12 à E6.15) ; ils restent dans le profil et s'affichent en haut de l'**Historique**.
- Un jour sans séance n'enlève rien et n'est jamais reproché : rien ne se perd, aucun compteur ne
  redescend, et après une absence Willy dit seulement « Cela fait quelques jours. Reprenons en douceur. »

### Accessibilité (page « Écran et voix » des réglages)

Les réglages kiné ont deux pages : **Plan du patient** et **Écran et voix** (caméra, modèle de
suivi, « Willy parle », puis quatre réglages d'accessibilité) :

- **Grand texte** : tous les textes 1,25 fois plus grands ; une étiquette trop longue pour son bouton
  rétrécit juste assez. Un test dessine chaque écran en français et en anglais et vérifie qu'aucun
  texte ne sort de la fenêtre ni n'en chevauche un autre.
- **Contraste élevé** : chaque texte est foncé (ou éclairci sur un bouton sombre) jusqu'à un contraste
  d'au moins 7:1 avec ce qu'il y a derrière (formule WCAG 2 ; le niveau AA est 4,5:1), et les bordures
  jusqu'à 3:1. Un test mesure tous les textes de tous les écrans : aucun sous 4,5:1.
- **Voix plus lente** : Piper parle 20 % plus lentement (length_scale x1,2), la voix Windows aussi
  (débit x0,8), dès la phrase suivante.
- **Sous-titres toujours** : chaque phrase de Willy s'affiche aussi dans sa bulle, même celles que
  l'application dit elle-même (caméra reconnectée, douleur, etc.).

### Deux bras sur les côtés

Même caméra, de face ; les deux bras sont mesurés. Un mouvement compte quand **les deux bras**
atteignent la zone cible : l'angle compté est celui du bras le plus bas. Plus de **15°** d'écart entre
les bras (`compensation: max_asymmetry_deg`) fait dire à Willy « Montez les deux bras à la même
hauteur » pendant le mouvement, et le mouvement est signalé « à ajuster » (conseil : « Gardez les deux
bras à la même hauteur »). Le bilan garde le pic de chaque bras et l'écart moyen. Il n'y a pas de bras
à choisir : les boutons Bras droit / Bras gauche sont tous deux allumés et la visite express saute la
question du bras. Willy suit les deux bras du patient, montre l'exercice avec ses deux bras, et ses
répliques parlent « des bras » (variantes `both:` dans `assets/willy/lines.yaml`). La silhouette lève
les deux bras ; sur une caméra 4:3 elle est un peu plus petite, pour que les deux mains tiennent dans
l'image (reculez d'environ 15 %).

### Bras devant (flexion), caméra à côté

**Installation** : posez la caméra **à côté du patient**, à hauteur d'épaule, à 2 mètres environ ; le
patient se met **de profil**, le bras travaillé du côté de la caméra (le bras choisi dans le plan ou par
le patient). L'épaule, le coude et la hanche de ce côté doivent être visibles.

- **Mesure** : dans l'image de profil, l'angle entre le tronc (épaule–hanche) et le bras (épaule–coude)
  du côté de la caméra, c'est-à-dire dans le plan du mouvement. Un bras qui part en arrière du corps
  (extension) vaut 0 : il ne compte pas. Les seuils (repos, zone cible 80–100°, maintien) sont ceux du
  plan, comme pour l'abduction.
- **Placement** : de face, Willy dit « Tournez-vous de côté » ; l'autre bras vers la caméra, « Faites
  demi-tour » ; l'épaule, le coude ou la hanche hors de l'image, « Montrez l'épaule, le coude et la
  hanche du côté de la caméra ». Le côté vu est reconnu par la profondeur estimée, sinon par la
  visibilité (le bras du fond est caché par le corps).
- **Compensations** : le tronc qui se penche en arrière ou en avant (« Gardez le tronc droit »), l'épaule
  qui monte vers l'oreille (l'échelle est les trois quarts de la longueur du tronc vu de profil) et le
  coude plié sont suivis comme de face. La dérive hors du plan n'est pas visible de profil : elle n'est
  ni mesurée ni comptée comme une mesure manquante (vide dans l'export).
- **Calibration** : de profil, bras détendu le long du corps (« De profil, gardez le bras au repos »).
- **À l'écran** : pas de silhouette (elle est dessinée de face) ; Willy se met de profil pour suivre
  le bras du patient et pour montrer l'exercice ; le coach 3D et la figure du patient se tournent de
  profil et lèvent le bras devant eux (la figure montre l'angle mesuré). La visite règle la caméra
  avec la réplique S4.12 au lieu de la silhouette, et les répliques parlent du bras « devant vous »
  (variantes `forward:` dans `assets/willy/lines.yaml`).

## Résultats, historique et export pour le kiné

- Chaque séance est enregistrée dans `%APPDATA%\Mouvement\sessions\` (un petit fichier JSON par
  séance : angles, temps, qualité, douleur ; **aucune image ni vidéo**). Les 365 dernières séances
  sont gardées.
- **Mon bilan** (après une séance, et « Mes résultats » sur l'accueil de Willy) : mouvements par
  rapport à l'objectif, meilleur angle et angle moyen, durée, une barre par mouvement sur la zone
  cible, le conseil le plus fréquent et la douleur avant/après. Willy résume la séance.
- **Historique** : les 30 derniers jours (calendrier, série en cours, meilleur angle par jour,
  mouvements par jour, douleur avant la séance) et une phrase de Willy sur la tendance, sans jamais
  reprocher un jour manqué.
- **Exporter** : choisissez 7 jours, 30 jours ou tout, puis « Exporter ». Le dossier
  `Documents\Mouvement\bilan_<date>\` contient `bilan.pdf`, `mouvements.csv` (une ligne par
  mouvement, ouvrable dans Excel) et les fichiers des séances. « Ouvrir le dossier » l'affiche.

## Sécurité : douleur, « J'ai mal », règles d'arrêt, mode assis

- Avant chaque séance, Willy demande la douleur à l'épaule de 0 à 10 (grands boutons, ou touches
  0 à 9). Avec les bandes du plan : 0-3 séance normale, 4-6 séance douce (cible maximale −10°,
  30 % de répétitions en moins), 7-10 pas de séance aujourd'hui. La question revient à la fin ; une
  hausse de 2 points ou plus est signalée (Willy conseille d'en parler au kiné, l'export l'indique).
- Pendant la séance, le bouton **« J'ai mal »** (touche P) arrête aussitôt le comptage, puis propose
  une minute de repos et la suite en douceur, ou la fin de la séance. Un deuxième « J'ai mal »
  termine la séance.
- Règles douces : durée maximale du plan (15 min par défaut), pause proposée en cas de fatigue
  (angles en baisse ou compensations répétées). Réglages dans `config/exercise_config.yaml`
  (section `safety:`).
- **Mode assis** (réglages kiné) : la calibration et le comptage fonctionnent sans les hanches ;
  l'inclinaison du buste est estimée par la ligne des épaules.
- Analyse des risques : `docs/risk-analysis.md`.

## Mains libres et caméra robuste

- **Geste de la main libre** : pendant la séance, gardez la main du bras qui ne travaille pas
  au-dessus de la tête 2 secondes pour faire une pause ; après une pause faite à distance (geste,
  ou repos entre les séries), le même geste reprend. Un anneau se remplit autour du poignet et
  Willy dit « C'est noté ! ». Le bras qui travaille ne déclenche jamais le geste. Aucun suivi n'a
  lieu sur l'accueil ni après une pause cliquée à l'ordinateur.
- **Une seule personne suivie** : le modèle cherche deux personnes (`pose.num_poses: 2`) ; la séance
  suit le patient de la calibration et ignore quelqu'un qui passe derrière. Mettez `1` pour un PC lent.
- **Caméra** : son numéro se règle dans les réglages kiné (ou `--camera`). Si elle se débranche,
  la fenêtre reste ouverte, l'application réessaie toutes les 2 secondes et la séance reprend.
- **Démarrage** : la fenêtre s'ouvre tout de suite avec Willy (« Je me prépare… ») pendant le
  chargement ; les temps de démarrage s'affichent dans la console.
- **Face à la caméra** : si le corps se tourne (environ 25° ou plus), Willy demande de se remettre
  face à la caméra et rien n'est compté, car l'angle 2D serait faux.

## Vitesse : suivi en parallèle, mode --debug, modèle rapide

- **Suivi en parallèle** : la caméra et le modèle de pose tournent dans leur propre fil
  d'exécution ; l'écran prend toujours la dernière image analysée et ne l'attend plus. Si
  l'application se comporte mal, `performance: pose_thread: false` (dans
  `config/exercise_config.yaml`) revient à l'ancienne boucle unique.
- **Dessin** : les parties fixes de l'écran de séance sont dessinées une fois puis réutilisées ;
  les images de Willy sont gardées en mémoire (48 Mo au plus).
- **Mode `--debug`** : `python app_live_cv.py --debug` affiche en haut de l'écran le temps de
  chaque étape (caméra, pose, analyse, Willy, dessin, affichage) et l'enregistre dans
  `%APPDATA%\Mouvement\timings.csv`. `python tools/benchmark.py` mesure le dessin seul.
- **Modèle rapide automatique** : pendant les 3 premières secondes de suivi, si le modèle
  précis (*full*) analyse moins de 15 images par seconde, l'application passe au modèle rapide
  (*lite*) et s'en souvient. Les réglages kiné l'indiquent (« Modèle rapide utilisé ») et
  permettent de choisir : Automatique, Précis ou Rapide. `--model` l'emporte toujours. Le seuil
  est `performance: auto_lite_fps` (0 pour ne jamais changer).
- **Mains détaillées désactivées par défaut** : le modèle des mains ne servait qu'à dessiner
  paumes et doigts sur les avatars et coûtait environ 12 ms par image. Pour le réactiver :
  `--hands`, ou `performance: hand_model: true`.

## Journal et écran d'erreur

Tout ce que la console affiche, et chaque erreur non prévue avec sa trace, va aussi dans le
journal `%APPDATA%\Mouvement\logs\mouvement.log` (1 Mo par fichier, les 5 précédents
gardés). Avec le lanceur par double-clic, sans console, c'est le seul endroit où ces messages
restent. Le journal ne contient ni image ni nom : les mêmes lignes que la console.

Si une erreur imprévue survient pendant la séance (dans la boucle de l'écran ou dans le fil de
la caméra), la séance en cours est enregistrée comme **partielle**, puis Willy, calme, affiche
« Un problème est survenu. Vos résultats sont enregistrés. », avec **Ouvrir le dossier du
journal** et **Fermer**, au lieu d'une trace dans la console.

## Silhouette guide en vue caméra

En vue caméra (**Voir la caméra** ou **V**), un petit bouton **Silhouette** en
haut à droite de la vidéo (ou la touche **G**) affiche une **silhouette 3D
transparente** (bleu translucide avec contour lumineux). Elle montre **où se placer** et fait le mouvement au rythme du
coach (repos, lever, maintenir, redescendre), avec le bras choisi, en miroir.
C'est un **demi-corps**, de la tête jusqu'aux mains bras le long du corps : l'abduction n'a
pas besoin des jambes, donc le patient se place environ un quart plus près de l'écran
qu'avec le corps entier. Les hanches restent bien dans l'image, car l'angle se mesure par
rapport à la ligne épaule-hanche. Avec une caméra 4:3, la silhouette se décale du côté opposé
au bras levé pour que la main reste visible.
Une étiquette indique l’étape à suivre. Quand le suivi voit les deux épaules,
le contour devient **vert** (« Bonne position ») ou **orange** avec un conseil :
approchez-vous, reculez, décalez-vous vers la gauche/droite, montez ou baissez
la caméra. Dans Streamlit : interrupteur **Silhouette guide** dans la barre
latérale. Aide visuelle uniquement : la silhouette n’intervient ni dans le
comptage ni dans l’évaluation.

Les images de la silhouette (`assets/silhouette/`, 33 poses de 0 à 160°) sont
pré-rendues depuis un modèle 3D de corps (`Male-low.OBJ`, non inclus dans le
dépôt). Le geste suit une élévation latérale bien exécutée : bras dans le
plan de l’omoplate (≈25° en avant du corps), coude légèrement fléchi, épaules
basses, et rotation de l’omoplate selon le rythme scapulo-huméral (presque tout
à l’épaule jusqu’à 30°, puis ≈2:1). Pour les régénérer : `python tools/silhouette_frames/render_frames.py
chemin/vers/Male-low.OBJ` (Playwright + Chromium requis).

**Nouveaux corps sous licence libre (Phase 11, en attente de validation)** : deux corps
[MakeHuman](https://github.com/makehumancommunity/makehuman) (CC0, aucune attribution exigée),
une femme et un homme adultes de corpulence moyenne, rendus par le même outil : mêmes 33 poses,
même geste, même rythme scapulo-huméral. La clavicule se lève avec l’omoplate et le deltoïde
tourne avec le bras sans pli (poids de peau du squelette MakeHuman, adoucis autour de l’épaule).
Réglages kiné → page **« Écran et voix »** → **« Corps de la silhouette »** : *Actuelle* (par
défaut), *Nouvelle, femme* ou *Nouvelle, homme*. La silhouette actuelle reste celle par défaut
jusqu’à validation (licence : blocage B5 dans [docs/licences.md](docs/licences.md)). Chaque corps
apporte ses proportions dans son `silhouette.json` : avec des épaules plus étroites pour leur
taille, les nouveaux corps sont dessinés un peu plus petits, et le patient se place environ 13 %
(homme) ou 20 % (femme) plus loin. Pour les régénérer :

```powershell
git clone --depth 1 https://github.com/makehumancommunity/makehuman
python tools/silhouette_frames/makehuman_body.py makehuman/makehuman/data --out build/bodies
python tools/silhouette_frames/render_frames.py --body build/bodies/makehuman-female.json --out assets/silhouette/makehuman-female
python tools/silhouette_frames/render_frames.py --body build/bodies/makehuman-male.json --out assets/silhouette/makehuman-male
```

## Coach médecin 3D et avatars homme / femme

Dans **`app_live_cv.py`**, le médecin et un personnage utilisateur texturé apparaissent côte à côte dans la
même fenêtre : le médecin démontre l’abduction du bras choisi, et l’avatar
utilisateur reproduit les épaules, coudes et poignets visibles pendant la séance.
Les consignes françaises, la voix discrète et le compteur restent disponibles.
Avant **Commencer**, seul le coach s’anime : aucun suivi utilisateur ni comptage
n’est lancé. Pendant le suivi, la démonstration accompagne les phases lever,
maintenir et redescendre ; pendant la calibration, le coach garde le bras baissé.
Une pause fige le coach et ramène les bras utilisateur au repos,
explicitement marqué **Au repos · aucun suivi**.

Les boutons **Homme / Femme** choisissent le personnage utilisateur sans changer
le bras suivi, les mesures ou le comptage. Le médecin garde une posture neutre
et le coude droit ; pendant la montée et la descente, son angle suit le rythme
mesuré, limité à la cible prévue. Pendant le maintien, il montre la cible.

Le rendu inverse maintenant **droite → gauche / gauche → droite**, pour le
médecin et l’utilisateur, afin de correspondre à l’affichage demandé. Le bras
anatomique choisi pour le comptage ne change pas. Les angles affichés utilisent
un filtre adaptatif **One Euro**, un rejet des sauts isolés, une limite de vitesse
et des rotations bornées sans retournement axial des mains. Le coude conserve
son sens de flexion jusqu’au retour près de l’extension. Ces limites sont
graphiques : elles ne corrigent pas les observations utilisées pour les mesures.

Les clavicules accompagnent maintenant l’élévation des bras et le haut du thorax
suit l’inclinaison de la ligne des épaules. Le ventre, le bassin et les jambes
restent fixes ; la tête effectue de petits mouvements naturels. Si une main disparaît du suivi, son bras
reste visible et redescend doucement au repos. À son retour, le mouvement reprend
progressivement. **Suivi partiel · bras au repos** distingue ce repos automatique
du mouvement réellement observé ; il ne compte jamais comme une répétition.

Les doigts suivent désormais la main même sous la taille : ils sont exclus de
la règle qui garde le ventre fixe, ce qui supprime les pointes étirées à côté du
bassin. Au repos, un léger écart des bras évite d’enfoncer les mains dans les
cuisses. La tête tourne doucement (±3°), avec une respiration et un balancement
très discrets du haut du corps. Ces animations sont décoratives, sans suivi du
visage ni influence sur les mesures ; elles se figent pendant une pause.

Les mouvements vers l’avant utilisent aussi la profondeur estimée des épaules,
coudes et poignets MediaPipe, quand leur visibilité est suffisante. Une main
qui passe devant le thorax est gardée du côté visible du corps, avec un léger
accompagnement du bras pour éviter de traverser le torse. La profondeur est
lissée et bornée, sans allonger les os. Si elle manque, le suivi reprend les
positions de l’image avec la même protection devant le corps.

Le suivi détaillé des mains utilise désormais **MediaPipe Hand Landmarker** en
plus du modèle de pose : 21 points par main, normale de la paume, orientation du
poignet et flexion des doigts. Il n’est plus actif par défaut (environ 12 ms par
image pour un rendu seulement) : lancez l’application avec `--hands`, ou mettez
`performance: hand_model: true`, quand le modèle local est présent. **Paume et
doigts suivis** indique qu’une main détaillée est disponible. Le fichier officiel
(~7,8 Mo) est téléchargé avec les autres modèles ; pour une autre installation :

```powershell
python models/download_models.py hand_landmarker.task
python .\app_live_cv.py --hands
```

Le passage du bras devant le corps est aussi moins restreint : la limite visuelle
vers l’intérieur passe de −15° à −65°. Les mouvements du poignet et des doigts
restent lissés et bornés. Les modèles utilisateur n’ont que trois chaînes de
doigts, donc leur reproduction est approximative. Le modèle de main améliore
l’orientation locale, **pas la distance globale entre la main et le torse**.
Cette distance dépend encore de l’estimation 3D du modèle de pose.

Une petite vidéo aide au cadrage. **Voir la caméra / Voir les avatars** ou **V**
change la vue sans interrompre la séance. L’aide et les commandes habituelles
fonctionnent dans les deux vues. Le rendu 3D est recalculé à la résolution de la
fenêtre, y compris en plein écran.

Les dépendances sont ajoutées à `requirements.txt` et aux contraintes Windows :

```powershell
python -m pip install -r requirements.txt -c constraints-windows-py313.txt
python .\app_live_cv.py

# Mode caméra seul si le pilote graphique ne permet pas le rendu 3D
python .\app_live_cv.py --no-avatars
```

Les trois personnages locaux sont chargés depuis **`alo/`**. Leurs textures sont
intégrées aux GLB. Les transformations de scène redondantes des exports sont
contournées en utilisant directement les matrices de liaison du squelette : les
bras tournent sans les étirements du premier essai d’import. Les proportions du
personnage sont conservées ; le mouvement ne change pas la longueur des os.
Voir [les fichiers attendus et les limites du rendu](docs/avatar-assets.md).
Sans les trois fichiers, le rendu utilise les mannequins procéduraux de secours.
Sous Windows, le runtime vocal ONNX est préchargé avant le moteur 3D pour éviter
un arrêt natif pendant l’initialisation de Piper.
Le visage n’est pas requis par le retargeting. Les épaules doivent être visibles.
Les bras sans main exploitable sont ramenés au repos pour l’affichage uniquement.
Le ventre et les jambes restent stables. La géométrie 3D des bras est pilotée
par les positions dans l’image et une profondeur monoculaire estimée, avec
correction du format et lissage : **ce n’est pas une mesure physique fiable
de la profondeur**. Le rendu ne modifie jamais les mesures
ni le verdict. Les limites du détecteur MediaPipe restent présentes.

Cette vue 3D est disponible dans l’application OpenCV ; Streamlit conserve sa
vue caméra. Le suivi du corps complet, la profondeur réelle et une déformation
anatomique de l’épaule restent hors du périmètre de cette version.

Pour vérifier les modèles et générer des aperçus sans webcam :

```powershell
python -m tools.preview_avatars
```

## Mise à jour : comptage, suivi et affichage

**Pour un patient sur ce PC :** double-cliquez sur **`Ouvrir Mouvement.cmd`**.
La fenêtre s’ouvre sans commande à saisir. Choisissez le bras, puis cliquez sur
**Commencer**. Le comptage attend ce clic. Les boutons **Faire une pause**,
**Reprendre**, **Terminer** et **Fermer** se pilotent à la souris. L’aide met
automatiquement le suivi en pause ; sa fermeture ne relance pas le mouvement.
La fenêtre peut être agrandie : l’interface garde ses proportions avec des marges
si nécessaire, et les boutons restent alignés avec les clics de la souris.
Le texte et les contrôles sont dessinés directement à la résolution de la fenêtre,
avec gestion du DPI Windows, sans agrandir une image fixe de l’interface. La
présentation utilise une palette neutre, des séparateurs fins et moins de blocs.
Tous les boutons ont un contour rectangulaire ; les sélections sont légèrement
ombrées et les actions indisponibles sont atténuées.
La netteté de la vidéo reste limitée par la résolution et l’éclairage de la webcam.

L’écran principal montre une seule consigne et un grand compteur. Les mesures,
le squelette et les informations techniques sont accessibles avec **Mesures**.
Dans Streamlit, ils sont regroupés dans **Réglages avancés** et les
exports détaillés restent dans **Mon bilan**. Une pause arrête l’analyse et
interrompt la tentative en cours sans inventer une répétition terminée.

La voix est **plus lente et discrète par défaut** : une aide de préparation,
puis des corrections persistantes seulement, au moins huit secondes entre
annonces et quarante secondes avant de répéter la même consigne. Elle ne lit plus
chaque phase ni chaque résultat ; un rappel est donné tous les cinq mouvements.
Le texte reste disponible en continu. **Voix discrète**, **Sans voix** et
**Guidage complet**, ainsi que les vitesses **Lente / Très lente**, sont proposés
dans Streamlit.

Le modèle **MediaPipe Full** est maintenant utilisé par défaut. L'application
accepte un cadrage serré : **les deux épaules suffisent pour la calibration**,
puis le coude du bras actif doit être visible pour compter. Le visage et les
hanches ne sont plus obligatoires dans les règles de démarrage de l'application.

Le coaching vocal utilise **Piper et la voix neuronale française Tom** en local,
transformée en **voix de Willy**. Après installation des dépendances, téléchargez
tout une fois (modèles MediaPipe + voix) :

```powershell
python models/download_models.py
```

Les consignes sont accentuées pour la prononciation, plus courtes, et les anciens
messages sont remplacés au lieu de s'accumuler. **A** coupe/réactive la voix.
Le volume et le rythme sont réglables dans Streamlit ou dans la section `audio`
du fichier YAML. Aucun texte ni image n'est envoyé à un service vocal.
Voir [la voix française et son installation](models/voices/README.md).

L'application OpenCV utilise un tableau de bord séparant la vidéo, les consignes,
le compteur, les mesures et le dernier résultat. La calibration demande un bras
au repos et des articulations visibles ; ses instructions restent affichées et
un nouvel essai démarre automatiquement après un mouvement excessif.

Une tentative sous la cible est maintenant comptée et expliquée. Une mesure
manquante donne **INDETERMINE**, sans succès ni échec inventé. Les interruptions
longues sont affichées séparément. L'affichage miroir ne change plus le bras
anatomique analysé. OpenCV, Streamlit et l'évaluation vidéo partagent le même
processeur et la même horloge de trames.

```powershell
# Environnement existant dans ce projet
.\.env\Scripts\python.exe app_live_cv.py

# Webcam USB / virtuelle grand-angle : choisir son index et une résolution supportée
.\.env\Scripts\python.exe app_live_cv.py --camera 1 --width 1920 --height 1080

# Forcer un modèle (sinon l'application passe seule au Lite si le Full est trop lent)
.\.env\Scripts\python.exe app_live_cv.py --model lite

# Temps de chaque étape à l'écran et dans timings.csv
.\.env\Scripts\python.exe app_live_cv.py --debug

# Installation avec les versions de l'environnement Windows / Python 3.13 testé
python -m pip install -r requirements.txt -c constraints-windows-py313.txt

# Interface locale Streamlit
python -m streamlit run app_streamlit.py
```

Cliquez sur **Commencer** et gardez les deux épaules dans le cadre. Attendez la fin de la calibration, puis
montrez le coude actif et levez et redescendez le bras : le compteur augmente au
retour au repos. **C** relance la calibration ; **L/R** sélectionnent le bras.
Dans Streamlit, les réglages sont verrouillés pendant la capture et le bouton
**Terminer ma séance** libère la caméra. La caméra et la voix utilisent l'ordinateur serveur,
ce mode est destiné à une utilisation locale.

Sans hanches visibles, l'angle est une **estimation à partir de la ligne des
épaules**, indiquée à l'écran et dans les exports. Les contrôles du tronc, du
haussement et de la profondeur restent non évalués quand leurs repères manquent.
Les répétitions sont comptées, mais ne reçoivent pas un verdict de qualité complet.
Un changement de référence pendant un mouvement interrompt cette tentative et
demande un retour au repos pour recommencer.

La caméra, la résolution, le modèle et le zoom facultatif sont aussi sélectionnables
dans Streamlit avant de démarrer. La résolution effective est affichée. Le zoom
utilise les unités du pilote et peut être indisponible. Un champ de vision plus
large nécessite une caméra qui le fournit ; augmenter la résolution ne suffit pas.
L'image complète est affichée sans recadrage central.

**Limite du modèle :** MediaPipe peut encore échouer si la tête est entièrement
hors champ, même si notre application ne la demande plus. Le cadrage serré est une
possibilité de traitement des repères détectés, pas une garantie de détection sans
tête. Voir la [fiche officielle du modèle](https://storage.googleapis.com/mediapipe-assets/Model%20Card%20BlazePose%20GHUM%203D.pdf).

La fluidité est un indicateur expérimental, exclu de la notation par défaut.
Les exports conservent les réglages, la calibration et l'identifiant du modèle.
L'évaluation affiche la couverture et des résultats par participant/condition,
sans prétendre prouver l'absence de biais.

Voir [la démarche de validation et les limites de l’avatar](docs/validation-and-avatar.md).
Le personnage animé est prévu pour une étape ultérieure ; le moteur de suivi est
déjà séparé du rendu pour permettre cette évolution.

> **Projet Universitaire de 3ème Année - Spécialité Santé Numérique (Digital Health)**  
> *Auteur : Étudiant ingénieur (Profil Développement de Jeux & Vision par Ordinateur)*  
> *Encadrement : Ingénieur Senior & Mentor en Vision par Ordinateur*

---

> [!WARNING]
> ### ⚠️ Avertissement Médical et Portée Pédagogique
> Ce logiciel est un **prototype expérimental à vocation strictement éducative**. Il **ne constitue pas un dispositif médical certifié** et ne doit pas être utilisé pour établir un diagnostic médical ou prescrire un traitement de rééducation clinique.
> 
> **CONSIGNE DE SÉCURITÉ POUR LE PATIENT :**
> **ARRÊTEZ IMMÉDIATEMENT L'EXERCICE si vous ressentez une douleur vive, un tiraillement inhabituel ou une sensation de blocage articulaire.** Consultez toujours un kinésithérapeute diplômé d'État ou un médecin rééducateur avant de débuter tout protocole de réhabilitation.

---

## 🎯 1. Périmètre & Objectifs du Projet

L'application a pour objectif d'assister un patient réalisant à domicile un exercice de kinésithérapie ciblé : **l'abduction active de l'épaule dans le plan frontal** (élévation latérale du bras), un bras à la fois (sélectionnable gauche ou droite). Depuis la phase 10.1, le kiné peut aussi choisir les deux bras sur les côtés, ou la flexion (un bras levé devant soi, caméra à côté).

À l'aide d'une simple webcam standard, le système :
1. Détecte la posture squelettique en temps réel sans capteur intrusif (via **MediaPipe Tasks PoseLandmarker**).
2. Mesure l'angle d'abduction et les compensations motrices posturales.
3. Guide le patient par des consignes orales/écrites en français (*"Levez un peu plus le bras"*, *"Gardez l'épaule basse"*, *"Gardez le tronc droit"*).
4. Compte les répétitions complètes grâce à une **machine à états finis munie d'hystérésis**.
5. Fournit un bilan complet de fin de séance (taux de réussite, erreurs posturales fréquentes, export CSV).

---

## 📐 2. Modélisation Biomécanique & Géométrique

Les concepts exploitent des principes fondamentaux de développement de jeux (moteurs physiques, squelettes hiérarchiques et interpolation) :

```
             Tête / Oreille (7, 8)
                   │
    Épaule D (12) ─── Épaule G (11)   <--- Haussement (Shrug) = Δd(Oreille-Épaule) / Largeur Épaules
         │                 │
         │ (Vecteur Bras)   │
         ▼                 │
    Coude D (14)           │ (Vecteur Tronc)
         │                 │
         ▼                 ▼
    Poignet D (16)     Hanche G (23) / Hanche D (24)
                           ▲
                           │ Inclinaison du tronc (Lean) relative à la verticale (0, -1)
```

| Métrique | Formule / Définition Mathématique | Règle Clinique (Valeurs Indicatives) |
| :--- | :--- | :--- |
| **Angle d'Abduction** | Angle 2D entre le vecteur tronc $(\text{Hanche} - \text{Épaule})$ et le vecteur bras $(\text{Coude} - \text{Épaule})$. | Cible : $[80^\circ, 100^\circ]$. Repos : $\le 25^\circ$. |
| **Haussement d'Épaule (Shrug)** | $\text{Ratio} = \frac{d_{\text{repos}}(\text{Oreille}, \text{Épaule}) - d_{\text{actuelle}}(\text{Oreille}, \text{Épaule})}{W_{\text{repos}}(\text{Épaule G}, \text{Épaule D})}$ | Alerte si $\text{Ratio} > 0.12$ ($> 12\%$ de la largeur d'épaules). |
| **Inclinaison du Tronc (Lean)** | Angle entre l'axe rachidien $(M_{\text{épaules}} - M_{\text{hanches}})$ et la verticale ascendante $(0, -1)$. | Alerte si déviation $> 10.0^\circ$. |
| **Extension du Coude** | Angle 3-points $\text{Épaule} - \text{Coude} - \text{Poignet}$. | Alerte si angle $< 155.0^\circ$ (bras fléchi pour tricher l'inertie). |
| **Dérive 3D Hors Plan (Antépulsion)** | Angle $\theta = \arcsin\left(\frac{\|\vec{A} \cdot \vec{N}_{\text{coronal}}\|}{\|\vec{A}\|}\right)$ via repères 3D métriques MediaPipe. | Alerte si dérive $> 25.0^\circ$ (projection du bras vers l'avant). |
| **Fluidité Motrice (Jerk Normalisé)** | Dérivée 3ème du déplacement $j(t) = \frac{d^3\theta}{dt^3}$ normalisée sans dimension. | Indicateur expérimental, exclu de la notation par défaut ; aucune valeur si les échantillons sont insuffisants. |
| **Machine à États (FSM)** | Hystérésis : déclenchement montée $\ge 32^\circ$, maintien dans la zone cible, comptage au retour $\le 25^\circ$. | Compte aussi les tentatives sous la cible ; rejette le comptage d’une tentative interrompue par une perte de suivi prolongée. |
| **Lissage Temporel (EMA)** | $S_t = \alpha X_t + (1 - \alpha) S_{t-1}$ (équivalent à un `lerp()` avec $\alpha = 0.35$). | Rejette les images de faible visibilité $(< 0.60)$. |

> [!IMPORTANT]
> **Tous les seuils ci-dessus sont des VALEURS INDICATIVES (PLACEHOLDERS)** centralisées dans [`config/exercise_config.yaml`](config/exercise_config.yaml). Ils doivent être validés avec votre kinésithérapeute référent.

---

## 🛠️ 3. Technologies & Pile Logicielle

- **Langage :** Python 3.10+ (vérifié sous Python 3.13)
- **Vision par Ordinateur :** MediaPipe Tasks `PoseLandmarker`, modèle Full par défaut ; coordonnées 2D et estimations 3D.
- **Traitement d'Image & Affichage :** OpenCV et Pillow, dessin à la résolution native de la fenêtre.
- **Calcul Vectoriel & Biomécanique :** NumPy, math (Jerk normalisé)
- **Biofeedback Vocal (TTS) :** Piper + Siwis en local, lecture via SoundDevice ; voix Windows française via `pyttsx3` en secours.
- **Bilans du Prototype :** ReportLab et Matplotlib, exports PDF, CSV et JSON avec contexte d’acquisition.
- **Interface Utilisateur Web :** Streamlit avec mises à jour vidéo par fragments.
- **Configuration :** PyYAML
- **Tests & Assurance Qualité :** Pytest (tests unitaires, intégration et contrôles de l'interface)
- **Gestion de Version :** Git & GitHub

---

## 📁 4. Architecture Modulaire du Code

```text
shoulder-rehab-app/
│
├── config/
│   ├── exercise_config.yaml    # Seuils biomécaniques par défaut
│   └── exercises/              # Un fichier par exercice (un bras, deux bras, bras devant) ; peut ajuster les seuils
│
├── models/
│   ├── download_models.py      # Téléchargement local : modèles MediaPipe (.task) et voix de Willy
│   ├── voices/                 # Voix de Willy (Tom, Ryan) et leur documentation (binaires ignorés)
│   └── pose_landmarker_full.task (Modèle Full par défaut, ignoré par git)
│
├── src/
│   ├── __init__.py
│   ├── config.py               # Chargeur fortement typé (dataclasses) du fichier YAML
│   ├── capture.py              # Abstraction de la webcam, calcul FPS et mode miroir
│   ├── pose_detector.py        # Wrapper MediaPipe Tasks PoseLandmarker (2D + 3D World Landmarks)
│   ├── geometry.py             # Calculs vectoriels 2D, dérivées du mouvement (Jerk) et dérive 3D hors plan
│   ├── smoothing.py            # Filtre EMA (Exponential Moving Average) anti-gigue
│   ├── calibration.py          # Enregistrement des mesures de référence au repos (3 sec)
│   ├── state_machine.py        # Machine à états finis (REST/RISING/HOLD/LOWERING) & télémétrie de fluidité
│   ├── rules_engine.py         # Moteur de règles cliniques et retours en français
│   ├── cues.py                 # Un code par message en direct (Willy et la voix suivent le code)
│   ├── exercises.py            # Exercices définis en YAML (config/exercises/ : un bras, deux bras, bras devant)
│   ├── layout.py               # Tous les rectangles des écrans (boutons, panneaux, zones de la visite)
│   ├── desktop_app.py          # L'application de bureau : boucle, écrans, fenêtre (App)
│   ├── synthetic_pose.py       # Corps synthétiques pour les tests et les outils (jamais en direct)
│   ├── physio_settings.py      # Code kiné (PIN) et écran de réglages du plan
│   ├── session_plan.py         # Séries, repos entre les séries, fin du plan
│   ├── session_store.py        # Enregistrement des séances (JSON, sans image)
│   ├── results_screen.py       # Écrans « Mon bilan » et « Historique »
│   ├── history_export.py       # Export pour le kiné : PDF, CSV et fichiers des séances
│   ├── pain_screen.py          # Question de douleur (0-10) et choix après « J'ai mal »
│   ├── safety.py               # Règles d'arrêt : durée, fatigue, douleur répétée
│   ├── gesture.py              # Geste de la main libre (pause / reprise à distance)
│   ├── person_lock.py          # Suivi du seul patient quand plusieurs personnes sont visibles
│   ├── notice_screen.py        # Écrans simples avec Willy (chargement, caméra, erreur)
│   ├── lip_sync.py             # La bouche de Willy suit le volume de sa voix
│   ├── chattiness.py           # Willy parle : beaucoup / normalement / peu
│   ├── pronounce.py            # Ce que lit la voix de Willy (assets/willy/pronounce.yaml)
│   ├── app_log.py              # Journal %APPDATA%\Mouvement\logs\mouvement.log, erreurs non gérées
│   ├── pose_worker.py          # Caméra + modèle de pose dans leur propre fil d'exécution
│   ├── timings.py              # Temps de chaque étape (mode --debug, timings.csv)
│   ├── validation_data.py      # Fichiers de l'étude de validation (essais, images)
│   ├── validation_recorder.py  # Fenêtre d'enregistrement de l'étude (record_clip.py angles)
│   ├── validation_stats.py     # Rapport de l'étude : erreur, Bland–Altman, ICC, graphiques
│   ├── session_processor.py    # Pipeline commun OpenCV, Streamlit et évaluation vidéo
│   ├── dashboard.py            # Interface patient minimale dessinée à la résolution native
│   ├── patient_controls.py     # Boutons et états de la séance, communs au rendu et aux clics
│   ├── window_viewport.py      # Proportions, DPI et conversion des coordonnées de souris
│   ├── speech.py               # Synthèse Piper locale et secours Windows français
│   ├── audio_feedback.py       # Voix discrète : priorité, rythme et suppression des répétitions
│   ├── live_session.py         # Ressources caméra/modèle/audio et pause dans Streamlit
│   ├── report_generator.py     # Générateur de bilans cliniques PDF avec graphiques doubles
│   └── visualizer.py           # Dessin du squelette, HUD médical et alertes visuelles
│
├── data/
│   ├── recorded_clips/         # Stockage local des clips MP4 de test
│   └── annotations/            # Fichiers CSV de vérité terrain et rapports de métriques
│
├── tests/
│   ├── test_environment.py     # Vérification des dépendances et du modèle MediaPipe
│   ├── test_geometry.py        # Tests des calculs 2D, dérive 3D et fluidité motrice
│   ├── test_smoothing.py       # Tests du filtre exponentiel et rejet d'images bruitées
│   ├── test_calibration.py     # Tests de la routine de calibration posturale
│   ├── test_state_machine.py   # Tests sur trajectoires synthétiques (répétitions/hystérésis/jerk)
│   ├── test_rules_engine.py    # Tests des seuils cliniques, antépulsion et messages
│   ├── test_audio.py           # Tests du coach vocal hors ligne et de la régulation de fréquence
│   ├── test_report_generator.py# Tests de génération du document PDF médical
│   ├── test_session_processor.py # Régressions du pipeline commun et du suivi
│   ├── test_closeup_and_camera.py # Cadrage serré, caméra externe et mesures manquantes
│   ├── test_evaluation_reliability.py # Accord des pipelines et couverture d’évaluation
│   ├── test_french_speech.py    # Synthèse réelle de la voix française, sans lecture sonore
│   ├── test_patient_controls.py # Parcours à la souris et dessin à la résolution native
│   ├── test_window_viewport.py  # Plein écran, proportions, clics et DPI
│   ├── test_live_ui.py          # Commandes Streamlit et libération des ressources
│   └── test_phase5_ui.py       # Tests des structures de données du tableau de bord
│
├── Ouvrir Mouvement.cmd        # Lanceur Windows par double-clic, sans saisie dans un terminal
├── app_live_cv.py              # Lance l'application de bureau (lit la ligne de commande)
├── tools/benchmark.py          # Temps de dessin et d'analyse, sans caméra ni modèle
├── tools/pronunciation_check.py # Chaque réplique passée au phonétiseur de sa voix (rapport)
├── tools/render_voices.py      # Chaque réplique en WAV, et toutes à la suite, pour les écouter
├── docs/sprint-status.md       # Suivi du sprint d'améliorations (fait, décisions, mesures)
├── app_streamlit.py            # Séance patient et exports, réglages avancés repliés
├── evaluate_dataset.py         # Analyses des études de validation (angles, qualité)
├── record_clip.py              # Enregistrements des études de validation (angles, qualité)
├── demo.py                     # Démonstrateur autonome (4 scénarios simulés ou caméra directe)
├── requirements.txt            # Dépendances ; contraintes Windows dans un fichier séparé
├── constraints-windows-py313.txt # Versions de l’environnement Windows testé
├── docs/validation-and-avatar.md # Limites, évaluation et évolution de l’avatar
└── README.md                   # Documentation du projet
```

---

## 🚀 5. Installation & Guide de Démarrage

### 5.1 Cloner le dépôt et créer l'environnement virtuel
```powershell
# Cloner le projet depuis GitHub
git clone https://github.com/gkung20/shoulder-rehab-app.git
cd shoulder-rehab-app

# Créer un environnement virtuel Python
python -m venv .env

# Activer l'environnement virtuel (Windows PowerShell)
.\.env\Scripts\Activate.ps1
```

### 5.2 Installer les dépendances & télécharger le modèle
```powershell
# Installer les bibliothèques requises (Windows / Python 3.13)
python -m pip install -r requirements.txt -c constraints-windows-py313.txt

# Télécharger MediaPipe Full (~9 Mo) et Lite (~5 Mo), le modèle des mains (~8 Mo)
# et les deux voix de Willy (Piper « fr_FR-tom-medium » et « en_US-ryan-medium », ~64 Mo chacune)
python models/download_models.py
```

### 5.3 Exécuter la suite de tests automatisée
```powershell
# Tests unitaires, intégration et contrôles de l'interface
pytest tests/ -v
```

La CI Windows installe ces dépendances, télécharge les deux modèles et exécute les
tests. Les tests synthétiques et les contrôles d’interface ne remplacent pas une
validation sur webcam ou sur des participants représentatifs.

---

## 🎮 6. Utilisation de l'Application

### Option A : Démonstration Rapide (Sans Webcam ou Mode Direct)
```powershell
# Mode simulation automatique (4 scénarios biomécaniques : correct, postural, vitesse et dérive 3D)
python demo.py

# Mode caméra en direct
python demo.py --live
```

### Option B : Application Directe OpenCV (`app_live_cv.py`)
Interface locale utilisable à la souris ; les performances dépendent du PC et du modèle choisi :
```powershell
python app_live_cv.py
```
Les boutons à l’écran suffisent. Raccourcis clavier facultatifs :
- **`Espace`** : Commencer / Faire une pause / Reprendre
- **`L`** : Sélectionner le bras **GAUCHE**
- **`R`** : Sélectionner le bras **DROIT**
- **`C`** : Lancer la **CALIBRATION** (maintenez la position de repos pendant 3 secondes)
- **`A`** : Activer / Désactiver le **COACHING VOCAL EN FRANÇAIS (TTS)**
- **`S`** : Terminer la séance et afficher le bilan
- **`D`** : Afficher / Masquer les mesures
- **`H`** : Ouvrir / Fermer l’aide (le suivi reste en pause)
- **`M`** : Activer / Désactiver le mode miroir
- **`Q`** ou **`Échap`** : Quitter proprement

### Option C : Tableau de Bord Web Streamlit (`app_streamlit.py`)
Interface complète destinée au patient et au kinésithérapeute :
```powershell
streamlit run app_streamlit.py
```
- Ouvrez `http://localhost:8501` dans votre navigateur.
- Choisissez votre bras et l’accompagnement vocal, puis cliquez sur **Commencer ma séance**.
- Suivez la consigne écrite. Les mesures et réglages de l’exercice sont facultatifs, dans **Réglages avancés**.
- Faites une pause ou terminez avec les boutons. Consultez **Mon bilan** pour enregistrer le PDF.
- Exportez les observations et leur contexte en **CSV / JSON**, ou le **bilan PDF du prototype**.

---

## 🧪 7. Évaluation Hors Ligne & Validation Clinique

Deux études sont préparées :

- **Angle et comptage** (protocole complet, en français et en anglais, avec le formulaire de
  consentement : [docs/validation-protocol.md](docs/validation-protocol.md)) : l'angle de
  l'application comparé à un goniomètre, et son comptage des répétitions comparé à celui d'un
  observateur, sur au moins 10 volontaires sains, en un après-midi.
- **Qualité du mouvement** : des clips vidéo étiquetés « correct » ou « à corriger ».

### Angle et comptage : enregistrer les mesures
```powershell
python record_clip.py angles            # demande le consentement et l'identifiant (V01…)
python record_clip.py angles --help     # options : --blind, --shuffle, --save-video…
```
*Une fenêtre OpenCV simple, sans Willy : calibration bras le long du corps, puis pour chaque
essai un compte à rebours, 3 s d'enregistrement de chaque image (angle de l'application et
points du corps) et la saisie de la lecture du goniomètre (ou du nombre de répétitions compté
par l'observateur). Une séance interrompue reprend au premier essai manquant. Les fichiers vont
dans `%APPDATA%\Mouvement\validation` ; la vidéo seulement avec `--save-video` et le
consentement vidéo du volontaire.*

### Angle et comptage : le rapport
```powershell
python evaluate_dataset.py angles           # ou --data <dossier> --out <dossier> --lang en
```
*Écrit `validation_report.md` (dans `validation\report`) : erreur absolue moyenne, biais,
limites d'accord de Bland–Altman (corrigées pour les essais répétés), ICC(2,1), résultats par
position et par bras, comptage des répétitions, intervalles de confiance par rééchantillonnage
des volontaires, et trois graphiques (Bland–Altman, application contre goniomètre, écart par
position). Les cibles proposées (erreur ≤ 5°, limites dans ±10°, ≥ 95 % des répétitions) sont à
confirmer avec l'encadrant.*

### Qualité du mouvement, étape 1 : enregistrement d'un clip de test avec consentement
```powershell
python record_clip.py quality
```
*Le script invite le participant à confirmer son consentement éclairé, consigne le type de mouvement (correct ou compensation intentionnelle) et sauvegarde la vidéo dans `data/recorded_clips/` avec son annotation dans `data/annotations/ground_truth.csv`.*

### Qualité du mouvement, étape 2 : évaluation par lot et matrice de confusion
```powershell
python evaluate_dataset.py quality
```
*Le script traite chaque vidéo hors ligne et génère :*
- La **Matrice de Confusion** ($2 \times 2$) dans la console.
- Les métriques : **Exactitude (Accuracy)**, **Sensibilité (Recall)**, **Spécificité**, **Précision**, **F1-Score**.
- Les rapports CSV détaillés dans `data/annotations/evaluation_details.csv` et `evaluation_metrics.csv`.
- Les résultats par participant/condition dans `evaluation_groups.csv`, avec les clips non évaluables et la couverture du suivi. Les résultats indéterminés sont exclus des scores d’accord.

---

## ⚠️ 8. Limites Techniques & Biomécaniques

1. **Projection 2D dans le plan frontal :** L'estimation est réalisée à partir d'une caméra monoculaire standard. L'abduction scapulaire pure s'effectue physiologiquement à environ $30^\circ$ en avant du plan frontal (plan de la scapula). Une rotation du buste par rapport à la caméra peut fausser légèrement l'angle mesuré.
2. **Ambiguïté de profondeur :** La distance caméra-patient est compensée par la normalisation anatomique (largeur bi-acromiale), mais une avancée ou un recul violent pendant l'exercice peut introduire un bruit transitoire.
3. **Conditions d'éclairage & vêtements :** Les vêtements très amples peuvent masquer les repères articulaires de l'épaule et du coude, réduisant le score de confiance de MediaPipe.

---

## 🔮 9. Perspectives & Travaux Futurs

- Intégration d'autres exercices de l'épaule (antépulsion, rotation externe coude au corps).
- Fusion multimodale avec des capteurs inertiels miniatures (IMU Bluetooth / montre connectée).
- Portail clinicien en ligne sécurisé permettant au kinésithérapeute d'ajuster les programmes d'exercices à distance.
- Export direct au format de données de santé (HL7 / FHIR).

---

## 📚 10. Licences & Références Citées

**Toutes les licences** (bibliothèques Python, modèles, voix, polices, images et modèles 3D),
avec ce qui bloque un partage hors démonstration étudiante non commerciale et les solutions
possibles : [docs/licences.md](docs/licences.md). En bref : Piper est sous GPL-3.0, la voix
anglaise Ryan est non commerciale, la voix française Tom est sous AGPL-3.0 avec des conditions
de son auteur, et les avatars GLB comme le corps de la silhouette n'ont pas de licence connue.
Le code de Mouvement lui-même n'a pas encore de licence : décision à prendre en équipe.

Références et attributions du projet. Les mesures publiées par ces projets ne constituent pas une validation de ce prototype :

1. **Google MediaPipe :** Pose Landmarker Tasks API ([Documentation Officielle](https://developers.google.com/mediapipe)) — *Licence Apache 2.0*.
2. **NgoQuocBao1010/Exercise-Correction :** Architecture de pipeline de correction d'exercices ([GitHub](https://github.com/NgoQuocBao1010/Exercise-Correction)) — *Licence MIT*.
3. **Pythonpreran/Posecheck-Pro :** Analyse d'angles articulaires et retours d'exercices ([GitHub](https://github.com/Pythonpreran/Posecheck-Pro)) — *Licence MIT*.
4. **Python-kunal/physio_app :** Structuration logicielle pour applications de kinésithérapie ([GitHub](https://github.com/Python-kunal/physio_app)) — *Licence MIT*.
5. **sing1ee/my-pose :** Normalisation géométrique de poses squelettiques ([GitHub](https://github.com/sing1ee/my-pose)) — *Licence MIT*.
6. **IEEE DataPort :** *"Shoulder Exercise Quality Dataset"* (Vidéos annotées d'exercices d'abduction/adduction de l'épaule) — *Accès de recherche académique IEEE DataPort*.
7. **Piper, voix Tom, Ryan et Siwis :** moteur vocal local et voix de Willy ; sources et licences dans [docs/licences.md](docs/licences.md) et [models/voices/README.md](models/voices/README.md).
