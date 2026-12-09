# Moteur d'animation LOCALISY (Remotion)

## Utilisation
```bash
cd moteur
python3 composer.py MON_DOSSIER/effets.json            # 1) images d'aperçu de chaque animation, à vérifier
python3 composer.py MON_DOSSIER/effets.json --video    # 2) rendu complet → MON_DOSSIER/video_finale.mp4 (-14 LUFS)
```
Le moteur lit automatiquement `ma-charte.json` (racine du dépôt) : couleurs, police, taille et ombre des sous-titres, mots à corriger.

## effets.json (temps en secondes)
| Champ | Rôle |
|---|---|
| `video`, `transcription` | Vidéo face caméra et transcription Scribe (faite automatiquement si absente) |
| `duree` | Durée utile de la vidéo |
| `musique` | `null`, `"test"` (nappe générée) ou le chemin d'une musique. Elle reste 20 dB sous la voix pendant la parole et remonte de 6 dB dans les silences |
| `mots_cles` | Mots affichés dans la police de titre, en escalier |
| `coupes` | Instants où le cadrage change |
| `chapitres` | `[{debut, titre}]` pour la barre de chapitres |
| `grain`, `vignette`, `etalonnage` | Ambiance (facultatif) |

### Effets disponibles (`effets: [...]`)
- `accroche` : `debut`, `fin`, `surtitre`, `titre` (s'écrit lettre par lettre)
- `titre` : `debut`, `fin`, `texte` (entrée en 3D, visage flouté derrière)
- `icone` : `debut`, `fin`, `icone` (croissance, coche, etoile, fusee, utilisateurs, coeur, ampoule, cible, megaphone, euro), `x`, `y` (entre 0 et 1)
- `compteur` : `debut`, `fin`, `valeur`, `prefixe`, `suffixe`, `label`, `y`
- `carte` : `debut`, `fin`, `animation` =
  - `entonnoir` (`etapes: [{label, valeur}]`)
  - `gros_chiffre` (`valeur`, `label`)
  - `chat_ia` (`message`, `reponse`) : prévoir au moins 3,5 s, sinon la frappe est accélérée automatiquement
  - `checklist` (`items: [...]`)
- `zoom` : `debut`, `fin`, `echelle` (avec flou de mouvement). `"rampe": 0` = zoom sec instantané, sans flou (punch-in de la charte)
- `glitch` : `debut`, `fin` (petits sauts de l'image, noir et blanc). Un `compteur` accepte aussi `"glitch": true`
- `transition` : `style` = `lumiere` ou `panoramique`, `temps`
- `fin` : `debut`, `duree`, `nom`, `sous_titre` (carte de fin ; à retirer pour respecter la charte « pas d'écran de fin »)

Chaque animation reçoit automatiquement un effet sonore discret (whoosh, montée, impact, scintillement, pop, tic), fabriqué avec ffmpeg dans `public/sfx/`.
Par effet : `"son": false` (aucun bruitage), `"son": "impact"` (seulement ce bruitage), `"volume_son": 0.1` (volume imposé). Charte : 5 à 10 bruitages par vidéo, jamais plus de 6 dB au-dessus de la voix (mesurer avant le rendu).
Les compteurs et icônes se placent à `"y": 0.66` pour ne pas cacher le visage.

## Couleur d'accent
`ma-charte.json` → `couleurs.accent_video`. Valeur actuelle : `#FFFFFF`, pour respecter votre règle « pas d'orange ». Avec un accent blanc, le mot actif se distingue parce que les autres mots sont légèrement atténués. Mettre `#FF4D00` pour passer le mot actif en orange.

## Navigateur
Le rendu utilise le Chromium déjà installé dans l'environnement. S'il plante (« Target closed » / « icudtl.dat ») : relancer avec `MODE_CHROME=chrome-for-testing`.

## Effets de la charte v2 (style de Guillaume)
- `etiquettes` : `debut`, `fin`, `items: [{texte, x, y, rot, fond: "blanc"|"jaune", taille, apparition, barre}]` (`apparition` et `barre` en secondes après `debut` ; `barre` = trait rouge)
- `badge` : `debut`, `fin`, `texte`, `y` (pastille blanche en haut, ex. « CAS CLIENT »)
- `teinte` : `debut`, `fin`, `force` (rouge foncé sur l'image, visage préservé)
- `barres` : `debut`, `fin`, `x`, `y`, `hauteur`, `items: [{label, sous_label, valeur (0 à 1), couleur, apparition}]`
- `courbe` : `debut`, `fin`, `y`, `hauteur`, `forme` (`expo` par défaut ou `chute`), `couleur`
- `calendrier` : `debut`, `fin`, `pages: [...]`, `x`, `y`, `rot`
- `coches` : `debut`, `fin`, `x`, `y`, `items: [{texte, temps}]` (les sous-titres sont masqués pendant la liste)
- `assombrir` : `debut`, `duree`, `force` (fin en boucle)
- `compteur` : `"couleur": "jaune"`
- Placement : la tête de l'intervenant peut être haute dans l'image ; mettre les étiquettes sur la poitrine (y ≈ 0.40 à 0.50) et toujours vérifier les aperçus.
- Musique : `"musique": "test"` (nappe générée) ou un fichier ; niveau lu dans la charte (`son.musique.niveau_sous_la_voix_db`).

## Ajouts du 01/12/2026 (retours sur la vidéo 200K CA)
- `jauge` : `debut`, `fin`, `texte`, `valeur_txt`, `remplissage` (1 = plein, plus = déborde), `duree_remplissage`, `y`
- `tampon` : `debut`, `fin`, `texte`, `x`, `y`, `rot`, `couleur`, `taille`
- `surligneur` : `debut`, `fin`, `texte`, `y`, `taille`
- `barres` : `"orientation": "horizontale"` (barres couchées l'une sous l'autre, `longueur`, `pas`)
- Sous-titres : depuis le 09/12/2026, **tout est sous-titré** (charte `sous_titres.cacher_mots_animes: false`). Mettre `true` dans la charte pour retirer à nouveau les mots écrits en gros (`masquer_mots`, `garder_sous_titres` ne servent alors qu'avec ce réglage).
- Cadrage : `haut_de_tete_px` (haut du crâne dans l'image, ex. 285) et `marge_tete_px` protègent la tête ; `cadrages` remplace la liste des cadrages.
- Sons doux de la charte v2 (page, clic, bulle, souffle, basse, cloche), volumes réglés dans `composer.py` (`VOLUMES_V2`).

## Sous-titres en blocs (02/12/2026, style de la vidéo « Marketing-rapporte »)
- Activés par `sous_titres.style = "blocs"` dans `ma-charte.json` (réglages dans `sous_titres.blocs`).
- Chaque ligne (1 à 3 mots, 20 caractères max) apparaît d'un coup, du flou au net ; 1 ou 2 lignes s'empilent ; le bloc s'efface en fin de phrase. Réglages : `max_mots_ligne`, `max_car_ligne`, `max_lignes_bloc` dans `sous_titres.blocs` de la charte. Les sous-titres restent visibles pendant les coches.
- Tailles : ligne longue fine et petite, ligne courte plus grande, ligne avec un mot de `mots_cles` en gras (Figtree Bold) et la plus grande.
- Une ligne ne se termine jamais sur un petit mot (un, le, de, à…) ; un mot seul en fin de phrase rejoint la ligne précédente.
- (Si `cacher_mots_animes` est activé) Masquage des doublons : une expression écrite en gros n'est retirée des sous-titres que si elle est prononcée en entier et dans l'ordre.

## Ponctuation, guillemets et durée des sous-titres (02/12/2026)
- `"script": "chemin/vers/script.txt"` dans effets.json : la ponctuation et les guillemets « » du script validé sont recopiés sur la transcription (la transcription automatique les oublie souvent).
- Un bloc de sous-titres s'arrête à chaque virgule ou fin de phrase, après une pause, ou 1 s après la fin de sa première ligne (`sous_titres.blocs.vie_premiere_ligne_s`).
- Toutes les lignes sont centrées (`decalages_px: [0]`).
- Fin de vidéo : plus d'étiquette ni d'image figée par défaut ; la vidéo s'arrête sur le dernier mot.

## Dynamisme : riser, impact, secousse, flash (09/12/2026, retours sur « Marketing rapporte »)
- `{"type": "riser", "fin": 33.32, "duree": 1.6, "impact": true, "flash": 0.4, "secousse": true}` : un son doux qui monte **jusqu'au moment `fin`** (le mot fort), pendant que la caméra avance doucement (+5 %, `poussee` pour changer, `"pousser": false` pour l'enlever). À `fin` : impact sourd (`"impact": false` pour l'enlever), flash blanc léger (`flash` : true ou une force entre 0 et 1) et petite secousse de l'image (`secousse`). Le flash et la secousse sont facultatifs.
- `{"type": "secousse", "debut": 10, "fin": 10.35, "force": 18}` et `{"type": "flash", "temps": 10, "force": 0.4}` existent aussi seuls.
- `{"type": "son", "fichier": "whoosh_court", "temps": 3.8}` : n'importe quel bruitage à un instant précis (`volume` facultatif). Bruitages ajoutés : `riser`, `impact_doux`, `whoosh_court`.
- Volumes mesurés : riser 0,13, impact 0,12, whoosh court 0,42 (sous la voix).
- 3 à 5 risers par vidéo suffisent, placés avant les moments forts. Les mettre partout les rend agaçants.
- Pour améliorer une vidéo avant le montage (léger débruitage, netteté, voix plus claire) :
  `ffmpeg -i derush.mp4 -vf "hqdn3d=1.5:1.5:3:3,unsharp=5:5:0.55:5:5:0,eq=contrast=1.03:saturation=0.97" -af "highpass=f=75,afftdn=nr=10:nf=-50,equalizer=f=250:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.5:g=2,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=2" -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 256k video_hq.mp4`

## Peu de vignettes, plus de mouvement (09/12/2026)
- 3 vignettes maximum par vidéo (étiquettes, tampons, surligneurs).
- Sur chaque changement de plan, alterner `{"type": "transition", "style": "panoramique", "temps": T, "son": false}` (glissé avec flou) et `"style": "lumiere"` (balayage de lumière), avec `{"type": "son", "fichier": "whoosh_court", "temps": T - 0.18}`.
- Compléter avec zooms secs, risers, courbe, jauge, barres, coches, teinte et flash. **Ne pas utiliser l'effet `icone`** (pictogrammes refusés le 09/12/2026). Exemple : `Marketing_rapporte/montage/effets.json` (v5).
