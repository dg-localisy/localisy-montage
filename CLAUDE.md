# CLAUDE.md — Outils de montage vidéo LOCALISY

Tous les chemins sont relatifs à la racine de ce dépôt (`localisy-montage`). Les vidéos et rendus ne sont pas versionnés (voir `.gitignore`).

Utilisatrice débutante : expliquer simplement, en français, sans jargon. Toute action sur son Mac doit être décrite pas à pas, comme à quelqu'un qui n'a jamais ouvert un Terminal.

## Avant chaque montage : relire
1. `MON-STYLE.md` : le style en langage simple.
2. `ma-charte.json` : les réglages précis. Cette charte fait autorité.

Règles clés de la charte :
- Vidéo verticale 1080×1920. Instagram d'abord, puis TikTok, Facebook, LinkedIn.
- **Aucun orange dans la vidéo** : noir et blanc uniquement. `couleurs.accent_video` = `#FFFFFF`.
- Police **Figtree** : Medium pour les sous-titres, Regular pour les petits mots, ExtraBold pour les mots forts et les titres. Fichiers dans `polices/`.
- Sous-titres : copie de la vidéo d'exemple. Blancs, ombre noire floue, juste sous le milieu de l'écran (y ≈ 1010), mot par mot. Mode « mot fort » en escalier pour les mots clés.
- Rythme : dynamique maîtrisé. Silences coupés (pause max 0,35 s), punch-in à 110 %, 80 % de coupes sèches.
- Titres et chiffres en texte pur, sans cadre. Captures d'écran dans un iPhone qui flotte.
- Son : musique 20 dB sous la voix, 5 à 10 bruitages discrets, **-14 LUFS**.
- Pas d'intro avec logo, pas d'écran de fin (la charte le dit ; demander avant d'en ajouter un).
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
