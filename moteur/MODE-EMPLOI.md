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
