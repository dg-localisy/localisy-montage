# CLAUDE.md — Outils de montage vidéo LOCALISY

Tous les chemins sont relatifs à la racine de ce dépôt (`localisy-montage`). Les vidéos et rendus ne sont pas versionnés (voir `.gitignore`).

Utilisatrice débutante : expliquer simplement, en français, sans jargon. Toute action sur son Mac doit être décrite pas à pas, comme à quelqu'un qui n'a jamais ouvert un Terminal.

## Avant chaque montage : relire
1. `MON-STYLE.md` : le style en langage simple.
2. `ma-charte.json` : les réglages précis. Cette charte fait autorité.

Règles clés de la charte :
- Vidéo verticale 1080×1920. Instagram d'abord, puis TikTok, Facebook, LinkedIn.
- **Charte v2 (01/12/2026, style de Guillaume, vidéo de référence ERREURCOMMISEV2)** : texte blanc, mots positifs en **jaune #F8D000**, négatifs en **rouge #E8202A**. Toujours **aucun orange** dans la vidéo.
- Police **Figtree** : SemiBold pour les sous-titres, ExtraBold pour les petits mots en majuscules et les étiquettes, Black pour les mots forts. Fichiers dans `polices/`.
- Sous-titres : **par lignes entières, jamais mot par mot** (style de la vidéo « Marketing-rapporte ») : chaque ligne apparaît du flou au net, 1 à 2 lignes courtes (3 mots max par ligne), Figtree fine/petite pour les lignes longues, plus grande pour les courtes, **gras** pour les mots clés (`mots_cles`, couleur facultative). Blancs, ombre noire floue, y ≈ 1300 (bas de l'image), **lignes toutes centrées**. Chaque partie de phrase s'efface dès qu'elle est dite. **Tout est sous-titré, même les mots affichés par une animation.** Toujours indiquer `"script"` dans effets.json pour reprendre la ponctuation et les guillemets « » du script.
- Rythme : une animation toutes les 2 à 3 s, chacune visible **au moins 2 s**, jamais deux fois de suite le même style, **chaque style 3 à 4 fois maximum par vidéo**. **3 vignettes maximum** (étiquettes, tampons, surligneurs) : le reste en mouvement (transitions glissées et balayages de lumière sur les changements de plan, zooms secs, risers, courbe, jauge, barres, coches, teinte, flash). **Aucun pictogramme** (pas d'effet `icone`). Silences coupés (pause max 0,35 s), zoom sec à 110 %. Tête jamais coupée : `haut_de_tete_px` dans effets.json.
- Étiquettes inclinées (blanches/jaunes, barrables en rouge), badge, barres, courbe néon, calendrier, coches jaunes, teinte rouge, fin en boucle (voir `moteur/MODE-EMPLOI.md`). **Ne jamais cacher le visage** : toutes les animations entre le menton et les sous-titres (y ≈ 0,50 à 0,63, soit 960 à 1220 px) ; vérifier les aperçus.
- Son : musique 10 dB sous la voix, bruitages doux (page, clic, bulle, souffle, basse, cloche, whoosh court) 2 à 4 dB sous la voix (jamais plus de +6 dB), **-14 LUFS**, pic ≤ -1 dB.
- Dynamisme : 3 à 5 `riser` par vidéo avant les moments forts (son qui monte + caméra qui avance, puis impact, secousse ou flash). Vidéo améliorée avant le montage (voir `moteur/MODE-EMPLOI.md`).
- Pas d'intro avec logo, pas d'écran de fin ; la fin reprend l'accroche (effet boucle).
- Toujours écrire **LOCALISY** en majuscules. Scribe l'entend souvent mal (Localazy, Localizi…) : corrections dans `mots_a_corriger`.
- Zones à éviter pour le texte : 220 px en haut, 420 px en bas, 140 px à droite.

## Chaîne de montage
Vidéo brute + script → **1. dérush** → **2. effets.json** → **3. aperçus à vérifier** → **4. rendu final**

### 1. Dérush automatique : `derush/derush.py`
```bash
python3 derush/derush.py MA_VIDEO.mp4 MON_SCRIPT.txt
```
- Transcrit avec ElevenLabs Scribe (`scribe_v1`, mot par mot, hésitations gardées). Aligne la transcription sur le script : les mots en trop sont coupés, et pour une phrase répétée on garde la **dernière** prise.
- Le seuil de silence est calibré sur chaque fichier. Les coupes tombent dans les silences et sont calées sur les images.
- Vérifie le son à chaque raccord, l'image calée, la retranscription comparée à l'originale **et** au script, et la synchronisation. Corrige et refait le rendu si besoin.
- Ne livrer que si le programme affiche « RESULTAT : TOUT EST BON ». Rapport dans `MA_VIDEO_derush_travail/rapport.md`.
- Coût : 2 transcriptions Scribe par vidéo.

### 2 à 4. Moteur d'animation Remotion : `moteur/composer.py`
```bash
cd moteur
python3 composer.py DOSSIER/effets.json            # aperçus : TOUJOURS les regarder et les corriger avant le rendu
python3 composer.py DOSSIER/effets.json --video    # rendu final → DOSSIER/video_finale.mp4 (-14 LUFS)
```
- La syntaxe de `effets.json` est décrite dans `moteur/MODE-EMPLOI.md`. Exemples : `moteur/essai/effets.json` et `moteur/essai/demo/effets.json`.
- Effets disponibles : accroche, titre 3D, icône, compteur, carte (entonnoir, gros_chiffre, chat_ia, checklist), zoom, transition (lumiere, panoramique), fin. Barre de chapitres, grain, étalonnage, bruitages et musique (facultative, avec ducking) sont gérés automatiquement.
- Une carte `chat_ia` a besoin d'environ 4 s, sinon la frappe est accélérée.
- Remotion 4.0.548 (versions fixées). Navigateur : le Chromium de l'environnement (`/opt/pw-browsers/chromium_headless_shell`), car le téléchargement de Remotion est bloqué par le réseau. Si le rendu plante (« Target closed » / « icudtl.dat ») : `MODE_CHROME=chrome-for-testing` ; si ça échoue encore, **demander l'autorisation** avant de lancer le rendu hors de l'environnement isolé.

### Aperçus de style : `apercus/`
Les 3 images validées pendant la définition du style : sous-titres, grand titre, icône.

## ElevenLabs
- La clé API est enregistrée comme secret réseau de l'environnement cloud « Default » (pour `api.elevenlabs.io`). Le proxy l'ajoute tout seul aux appels : **ne jamais l'afficher ni la demander dans la conversation**. Dans le code, utiliser la valeur factice `proxy-injected` dans l'en-tête `xi-api-key`.
- Compte gratuit : 10 000 caractères de voix par mois. Prévenir avant de consommer du quota (voix de synthèse, transcriptions).

## Préparer une nouvelle session cloud (le conteneur repart de zéro)
```bash
pip install numpy scipy
cd moteur && npm install
```
ffmpeg (avec libass) et Node sont déjà présents dans l'environnement cloud.

## Mac de l'utilisatrice (installé et vérifié le 30/11/2026)
Node 26, `ffmpeg-full` (avec libass, via Homebrew), Python 3.15 + numpy + scipy + requests. Attention : `ffmpeg` « normal » de Homebrew n'a **pas** libass, il faut `ffmpeg-full`. Sur le Mac, `rendu.mjs` laisse Remotion utiliser son propre navigateur (pas de `/opt/pw-browsers`). La clé ElevenLabs est dans la variable `ELEVENLABS_API_KEY`.

Attention dérush : quand une phrase revient plusieurs fois dans la vidéo brute, l'alignement peut assembler des morceaux de prises différentes. Toujours relire la liste des coupes dans `rapport.md`.

Volume final : `composer.py` vise -14 LUFS, mais le pic peut dépasser -1 dB après l'encodage AAC. Le mesurer ; si besoin, ajouter un limiteur (`alimiter=limit=0.8`) sur le son.
