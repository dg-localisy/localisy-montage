import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, OffthreadVideo, random, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/fonts';
import {Accroche, Bloc, Carte, CarteFin, Chapitres, Compteur, Grain, GrandTitre, Groupe, IconeAnim, Lumiere, Mot, SousTitres, SousTitresBlocs} from './Effets';
import {clamp, easeIn, easeInOut, easeOut, inOut, lerp, Theme} from './outils';
import {Assombrir, Badge, Barres, Calendrier, Coches, Courbe, Etiquettes, Jauge, Surligneur, Tampon, Teinte} from './Guillaume';

type Props = {
  fps: number; duree: number; largeur: number; hauteur: number;
  video: string; dureeVideo: number; theme: Theme; polices: {famille: string; fichier: string; graisse: string}[];
  mots: Mot[]; groupes: Groupe[]; blocs?: Bloc[]; effets: any[]; coupes: number[]; chapitres: any[];
  cadrages?: {s: number; x: number; y: number}[]; teteY?: number; margeTete?: number;
  sons: {fichier: string; debut: number; volume: number}[];
  musique: null | {fichier: string; volumes: number[]};
  ambiance: {grain: number; etalonnage: string; vignette: number};
};

const CADRAGES = [
  {s: 1.0, x: 0, y: 0},
  {s: 1.16, x: -40, y: -90},
  {s: 1.08, x: 35, y: -40},
  {s: 1.22, x: 0, y: -130},
];

const actifs = (effets: any[], type: string, t: number) => effets.filter((e) => e.type === type && t >= e.debut && t < e.fin);

/** etat de la camera a l'instant t (cadrage par coupe, lente avancee, zooms, panoramique) */
const camera = (p: Props, t: number) => {
  const coupes = [...(p.coupes ?? [])].sort((a, b) => a - b);
  const idx = coupes.filter((c) => c <= t).length;
  const debutPlan = idx ? coupes[idx - 1] : 0;
  const liste = p.cadrages?.length ? p.cadrages : CADRAGES;
  const c = liste[idx % liste.length];
  let s = c.s * (1 + 0.018 * (t - debutPlan));          // lente avancee
  for (const z of p.effets.filter((e) => e.type === 'zoom')) {
    const r = z.rampe ?? 0.3;   // rampe 0 = zoom sec (punch-in instantane)
    if (r <= 0) { if (t >= z.debut && t < z.fin) s *= z.echelle ?? 1.2; continue; }
    const a = clamp((t - z.debut) / r), b = clamp((z.fin - t) / r);
    s *= 1 + ((z.echelle ?? 1.2) - 1) * easeInOut(Math.min(a, b));
  }
  // riser : la camera avance doucement pendant la montee (jusqu'a +5 %), puis revient d'un coup a l'impact
  for (const r of p.effets.filter((e) => e.type === 'riser' && e.pousser !== false && t >= e.debut && t < e.fin)) {
    s *= 1 + (r.poussee ?? 0.05) * easeIn(clamp((t - r.debut) / (r.fin - r.debut)));
  }
  // secousse : petits sauts qui s'amortissent (le zoom grossit un peu pour ne jamais montrer de bord noir)
  let sx = 0, sy = 0;
  for (const q of p.effets.filter((e) => e.type === 'secousse' && t >= e.debut && t < e.fin)) {
    const u = (t - q.debut) / (q.fin - q.debut), f = (q.force ?? 18) * (1 - u) * (1 - u);
    const k = Math.floor(t * 30);
    sx += (random(`sx${k}`) - 0.5) * 2 * f; sy += (random(`sy${k}`) - 0.5) * 2 * f;
    s *= 1 + 0.025 * (1 - u);
  }
  let px = 0;
  for (const w of p.effets.filter((e) => e.type === 'transition' && e.style === 'panoramique')) {
    const d = w.duree ?? 0.34, u = (t - (w.temps - d / 2)) / d;
    if (u >= 0 && u <= 1) px = u < 0.5 ? -easeIn(u * 2) * 1080 : 1080 * (1 - easeOut((u - 0.5) * 2));
  }
  // protection de la tete : le haut du crane (teteY dans l'image d'origine) reste a margeTete px du bord haut,
  // sans jamais decouvrir de bande noire (deplacement limite a ce que le zoom permet)
  let x = c.x + sx, y = c.y + sy;
  if (p.teteY !== undefined) {
    const yMin = (p.margeTete ?? 80) - (960 + (p.teteY - 960) * s);
    y = Math.max(y, yMin);
  }
  y = Math.max(-960 * (s - 1), Math.min(960 * (s - 1), y));
  x = Math.max(-540 * (s - 1), Math.min(540 * (s - 1), x));
  return {s, x, y, px};
};

export const Video: React.FC<Props> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const th = p.theme;

  const [h] = useState(() => delayRender('polices'));
  useEffect(() => {
    Promise.all(p.polices.map((f) => loadFont({family: f.famille, url: staticFile(f.fichier), weight: f.graisse})))
      .then(() => continueRender(h)).catch((err) => { console.error(err); continueRender(h); });
  }, []);

  // ---- camera + flou de mouvement (calcule a partir de la vitesse entre deux images)
  const cam = camera(p, t), camAv = camera(p, t - 1 / fps);
  // glitch leger sur l'image (noir et blanc) : petits sauts horizontaux image par image
  const gl = actifs(p.effets, 'glitch', t)[0];
  const glx = gl ? (random(`glx${frame}`) - 0.5) * 50 : 0;
  const glb = gl ? 1 + (random(`glb${frame}`) - 0.5) * 0.5 : 1;
  // pas de flou sur une coupe seche (changement de cadrage ou zoom sec) : seulement sur les mouvements continus
  const sautSec = (p.coupes ?? []).some((c) => c > t - 1 / fps && c <= t) ||
    p.effets.some((e) => (e.type === 'riser' && e.fin > t - 1.5 / fps && e.fin <= t + 0.5 / fps) || (e.type === 'secousse' && t >= e.debut && t < e.fin)) ||
    p.effets.some((e) => e.type === 'zoom' && (e.rampe ?? 0.3) <= 0 && ((e.debut > t - 1 / fps && e.debut <= t) || (e.fin > t - 1 / fps && e.fin <= t)));
  const flouZoom = sautSec ? 0 : Math.min(14, Math.abs(cam.s - camAv.s) * fps * 9);
  const flouPano = Math.min(60, Math.abs(cam.px - camAv.px) / 6);

  // ---- carte (video reduite) et grand titre (video floutee)
  const carte = p.effets.find((e) => e.type === 'carte' && t >= e.debut - 0.01 && t < e.fin + 0.4);
  const kc = carte ? inOut(t, carte.debut, carte.fin, 0.4, 0.35) : 0;
  const titre = p.effets.find((e) => e.type === 'titre' && t >= e.debut && t < e.fin + 0.3);
  const kt = titre ? inOut(t, titre.debut, titre.fin + 0.25, 0.25, 0.3) : 0;
  const echCarte = lerp(1, 0.42, kc);
  const fin = p.effets.find((e) => e.type === 'fin');

  const videoStyle: React.CSSProperties = {
    transform: `translateX(${cam.px + glx}px) translate(${cam.x}px, ${cam.y}px) scale(${cam.s})`,
    filter: `${p.ambiance.etalonnage} blur(${(flouZoom + kt * 26).toFixed(2)}px) brightness(${lerp(1, 0.62, kt) * glb})${flouPano > 0.5 ? ' url(#pano)' : ''}`,
  };

  const masquerST = actifs(p.effets, 'accroche', t).length > 0 || actifs(p.effets, 'coches', t).length > 0 || kt > 0.05 || (fin && t >= fin.debut);
  const yST = lerp(th.ySousTitres, 1035, kc);

  return (
    <AbsoluteFill style={{background: th.noir}}>
      <svg width="0" height="0" style={{position: 'absolute'}}>
        <filter id="pano"><feGaussianBlur stdDeviation={`${flouPano} 0`} /></filter>
      </svg>

      {/* VIDEO (camera, carte, flou) */}
      <AbsoluteFill style={{transform: `translateY(${-247 * kc}px) scale(${echCarte})`, transformOrigin: '50% 50%'}}>
        <AbsoluteFill style={{borderRadius: 60 * kc / echCarte, overflow: 'hidden',
          boxShadow: kc > 0 ? `0 ${40 * kc}px ${90 * kc}px rgba(0,0,0,${0.6 * kc})` : undefined,
          border: kc > 0 ? `${4 * kc / echCarte}px solid rgba(255,255,255,${0.25 * kc})` : undefined}}>
          <AbsoluteFill style={videoStyle}>
            {t < p.dureeVideo && <OffthreadVideo src={staticFile(p.video)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />}
          </AbsoluteFill>
          {cam.px !== 0 && t < p.dureeVideo && (
            <AbsoluteFill style={{...videoStyle, transform: `translateX(${cam.px + (cam.px < 0 ? 1080 : -1080)}px) translate(${cam.x}px, ${cam.y}px) scale(${cam.s})`}}>
              <OffthreadVideo src={staticFile(p.video)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
            </AbsoluteFill>)}
          <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,${p.ambiance.vignette}) 100%)`}} />
        </AbsoluteFill>
      </AbsoluteFill>

      {/* EFFETS charte v2 (sous les textes) */}
      {actifs(p.effets, 'teinte', t).map((e, i) => <Teinte key={'te' + i} t={t} e={e} th={th} />)}
      {p.effets.filter((e) => e.type === 'assombrir' && t >= e.debut).map((e, i) => <Assombrir key={'as' + i} t={t} e={e} />)}
      {actifs(p.effets, 'courbe', t).map((e, i) => <Courbe key={'co' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'barres', t).map((e, i) => <Barres key={'ba' + i} t={t} e={e} th={th} />)}

      {/* EFFETS */}
      {actifs(p.effets, 'accroche', t).map((e, i) => <Accroche key={'a' + i} t={t} e={e} th={th} />)}
      {titre && <GrandTitre t={t} e={titre} th={th} />}
      {actifs(p.effets, 'carte', t).map((e, i) => <Carte key={'c' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'compteur', t).map((e, i) => <Compteur key={'n' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'icone', t).map((e, i) => <IconeAnim key={'i' + i} t={t} e={e} th={th} />)}

      {actifs(p.effets, 'etiquettes', t).map((e, i) => <Etiquettes key={'et' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'calendrier', t).map((e, i) => <Calendrier key={'ca' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'coches', t).map((e, i) => <Coches key={'ch' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'badge', t).map((e, i) => <Badge key={'bd' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'jauge', t).map((e, i) => <Jauge key={'jg' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'surligneur', t).map((e, i) => <Surligneur key={'su' + i} t={t} e={e} th={th} />)}
      {actifs(p.effets, 'tampon', t).map((e, i) => <Tampon key={'tp' + i} t={t} e={e} th={th} />)}

      {!masquerST && (p.blocs ? <SousTitresBlocs t={t} mots={p.mots} blocs={p.blocs} th={th} y={yST} />
        : <SousTitres t={t} mots={p.mots} groupes={p.groupes} th={th} echelle={lerp(1, 0.7, kc)} y={yST} />)}

      <Chapitres t={t} chapitres={p.chapitres} duree={fin ? fin.debut : p.duree} th={th}
        visible={(1 - kt) * (fin && t >= fin.debut ? 0 : 1) * (actifs(p.effets, 'accroche', t).length ? 0 : 1)} />

      {p.effets.filter((e) => e.type === 'transition' && e.style === 'lumiere').map((e, i) => <Lumiere key={'l' + i} t={t} e={e} th={th} />)}
      {p.effets.filter((e) => e.type === 'flash' && t >= e.temps && t < e.temps + 0.3).map((e, i) => (
        <AbsoluteFill key={'fl' + i} style={{background: '#FFFFFF', opacity: (e.force ?? 0.45) * Math.pow(1 - (t - e.temps) / 0.3, 2)}} />))}
      {fin && <CarteFin t={t} e={fin} th={th} />}
      <Grain frame={frame} force={p.ambiance.grain} />

      {/* SON */}
      {p.sons.map((s, i) => (
        <Sequence key={'s' + i} from={Math.max(0, Math.round(s.debut * fps))} layout="none">
          <Audio src={staticFile(s.fichier)} volume={s.volume} />
        </Sequence>
      ))}
      {p.musique && <Audio src={staticFile(p.musique.fichier)} loop
        volume={(f) => p.musique!.volumes[Math.min(f, p.musique!.volumes.length - 1)] ?? 0} />}
    </AbsoluteFill>
  );
};
