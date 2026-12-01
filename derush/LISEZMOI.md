# Outil de dérush automatique

## Utilisation
```bash
python3 derush/derush.py MA_VIDEO.mp4 MON_SCRIPT.txt
```
- `MON_SCRIPT.txt` : le texte prévu, tel que vous vouliez le dire.
- Résultat : `MA_VIDEO_derush.mp4`, plus un dossier `MA_VIDEO_derush_travail/` qui contient `rapport.md`.
- Options : `--pause-max 0.5` (garder des pauses plus longues ; `0` = ne pas raccourcir les pauses), `--marge 0.08` (laisser plus d'air autour des mots).

## Ce que fait l'outil
1. **Transcription** ElevenLabs Scribe (`scribe_v1`), mot par mot, hésitations comprises.
2. **Alignement** avec le script. Les mots en trop (reprises, « euh », faux départs) sont coupés. Si une phrase est répétée, c'est la **dernière prise** qui est gardée. Une hésitation ne peut jamais prendre la place d'un mot du script.
3. **Seuil de silence calibré** sur chaque fichier (bruit de fond mesuré, toujours sous le mot le plus faible). Chaque coupe tombe dans un silence.
4. Coupes **calées sur les images** : le son et l'image sont coupés exactement au même instant.
5. **Vérifications automatiques**, avec correction et nouveau rendu si besoin (3 tours maximum) :
   - niveau sonore à chaque raccord (doit être sous le seuil de silence) ;
   - image calée : la première image après chaque raccord est comparée à l'image source attendue ;
   - retranscription de la vidéo coupée, comparée mot à mot à l'originale **et** au script ;
   - durée de l'image égale à la durée du son.

Le message « RESULTAT : TOUT EST BON » ne s'affiche que si toutes les vérifications passent.

## Test
`test/fabriquer_video_test.py` fabrique une vidéo de test avec des ratés volontaires (phrase répétée, « euh », faux départ, mot dit 20 dB plus bas).
