// Animations du style "Guillaume" (charte v2) : etiquettes, badge, teinte, barres, courbe, calendrier, coches, assombrir.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clamp, easeIn, easeInOut, easeOut, inOut, lerp, ressort, Theme} from './outils';

const W = 1080;
const OMBRE_CARTE = '0 18px 40px rgba(0,0,0,0.35), 0 4px 10px rgba(0,0,0,0.25)';

/* ============================== ETIQUETTES (cartes inclinees, barrables) ==============================
   e.items: [{texte, x, y, rot, fond: 'blanc'|'jaune', taille, apparition (s, relatif), barre (s, relatif)}] */
export const Etiquettes: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const sortie = easeIn(clamp((t - (e.fin - 0.25)) / 0.25));
  return (
    <AbsoluteFill>
      {(e.items ?? []).map((it: any, i: number) => {
        const ts = t - e.debut - (it.apparition ?? i * 0.15);
        if (ts < 0) return null;
        const s = ressort(ts, 9, 0.3);
        const taille = it.taille ?? 64;
        const jaune = it.fond === 'jaune';
        const tb = it.barre !== undefined ? t - e.debut - it.barre : -1;
        const pb = easeOut(clamp(tb / 0.22));
        const gris = tb >= 0 ? clamp(tb / 0.25) : 0;
        const fond = jaune ? th.jaune : `rgb(${Math.round(lerp(255, 200, gris))},${Math.round(lerp(255, 200, gris))},${Math.round(lerp(255, 204, gris))})`;
        return (
          <div key={i} style={{position: 'absolute', left: (it.x ?? 0.5) * W, top: (it.y ?? 0.2) * 1920,
            transform: `translate(-50%,-50%) rotate(${(it.rot ?? 0) + (1 - clamp(s)) * -12}deg) scale(${Math.max(0, s) * (1 - sortie * 0.4)})`,
            opacity: clamp(ts / 0.08) * (1 - sortie)}}>
            <div style={{position: 'relative', background: fond, borderRadius: taille * 0.32, padding: `${taille * 0.32}px ${taille * 0.5}px`,
              boxShadow: jaune ? `${OMBRE_CARTE}, 0 0 60px rgba(248,208,0,0.45)` : OMBRE_CARTE,
              fontFamily: th.police.titre, fontSize: taille, lineHeight: 1, color: '#151515', whiteSpace: 'nowrap',
              textTransform: 'uppercase', letterSpacing: 0.5}}>
              {it.texte}
              {tb >= 0 && (
                <div style={{position: 'absolute', left: '-6%', top: '50%', height: taille * 0.12, width: `${112 * pb}%`,
                  background: th.rouge, borderRadius: 6, transform: 'rotate(-14deg)', transformOrigin: '0 50%',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.3)'}} />)}
            </div>
          </div>);
      })}
    </AbsoluteFill>);
};

/* ============================== BADGE (pastille en haut) ============================== */
export const Badge: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.3, 0.25);
  return (
    <div style={{position: 'absolute', top: (e.y ?? 0.135) * 1920, width: W, display: 'flex', justifyContent: 'center',
      opacity: k, transform: `translateY(${lerp(-30, 0, k)}px)`}}>
      <div style={{background: '#FFFFFF', borderRadius: 60, padding: '16px 34px', display: 'flex', alignItems: 'center', gap: 16,
        boxShadow: OMBRE_CARTE, fontFamily: th.police.titre, fontSize: 40, color: '#151515', textTransform: 'uppercase', letterSpacing: 1}}>
        <span style={{width: 22, height: 26, background: th.rouge, borderRadius: 4, display: 'inline-block'}} />
        {e.texte}
      </div>
    </div>);
};

/* ============================== TEINTE (rouge fonce sur l'image, visage preserve) ============================== */
export const Teinte: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.15, 0.2) * (e.force ?? 0.85);
  const c = e.couleur ?? th.rougeFonce;
  return (
    <AbsoluteFill style={{opacity: k}}>
      <AbsoluteFill style={{background: c, mixBlendMode: 'multiply',
        maskImage: 'radial-gradient(ellipse 36% 30% at 50% 36%, transparent 0%, transparent 45%, black 100%)',
        WebkitMaskImage: 'radial-gradient(ellipse 36% 30% at 50% 36%, transparent 0%, transparent 45%, black 100%)'}} />
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${c}99 0%, ${c}33 40%, transparent 60%)`}} />
    </AbsoluteFill>);
};

/* ============================== BARRES (comparaison) ==============================
   e.items: [{label, sous_label, valeur (0..1), couleur: 'jaune'|'rouge'}] ; e.x, e.y (bas des barres), e.hauteur */
export const Barres: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.2, 0.25);
  const H = e.hauteur ?? 560, bas = (e.y ?? 0.52) * 1920, x0 = (e.x ?? 0.06) * W, larg = e.largeur ?? 120;
  return (
    <AbsoluteFill style={{opacity: k}}>
      {(e.items ?? []).map((it: any, i: number) => {
        const ts = t - e.debut - (it.apparition ?? 0.15 + i * 0.35);
        const p = easeOut(clamp(ts / 0.7));
        const h = Math.max(8, H * (it.valeur ?? 1) * p);
        const col = it.couleur === 'rouge' ? th.rouge : th.jaune;
        const x = x0 + i * (larg + 40);
        if (ts < 0) return null;
        if (e.orientation === 'horizontale') {
          // barres couchees, l'une sous l'autre (a placer sous les sous-titres : rien devant le visage)
          const L = e.longueur ?? 780, y = (e.y ?? 0.6) * 1920 + i * (e.pas ?? 150);
          return (
            <div key={i} style={{position: 'absolute', left: x0, top: y, opacity: clamp(ts / 0.25), textShadow: th.ombre}}>
              <div style={{whiteSpace: 'nowrap', marginBottom: 10}}>
                <span style={{fontFamily: th.police.black, fontSize: 60, color: col}}>{it.label}</span>
                {it.sous_label && <span style={{fontFamily: th.police.titre, fontSize: 36, color: '#FFFFFF', textTransform: 'uppercase', marginLeft: 18}}>{it.sous_label}</span>}
              </div>
              <div style={{width: Math.max(14, L * (it.valeur ?? 1) * p), height: 46, background: col, borderRadius: 23,
                boxShadow: `0 0 34px ${col}88, ${OMBRE_CARTE}`}} />
            </div>);
        }
        return (
          <React.Fragment key={i}>
            <div style={{position: 'absolute', left: x, top: bas - h, width: larg, height: h, background: col, borderRadius: 18,
              boxShadow: `0 0 40px ${col}88, ${OMBRE_CARTE}`}} />
            <div style={{position: 'absolute', left: x - 100, width: larg + 200, top: bas - h - 120, textAlign: 'center', whiteSpace: 'nowrap',
              opacity: clamp(ts / 0.3), textShadow: th.ombre}}>
              <div style={{fontFamily: th.police.black, fontSize: 62, color: col, lineHeight: 1}}>{it.label}</div>
              {it.sous_label && <div style={{fontFamily: th.police.titre, fontSize: 36, color: '#FFFFFF', textTransform: 'uppercase', marginTop: 4}}>{it.sous_label}</div>}
            </div>
          </React.Fragment>);
      })}
    </AbsoluteFill>);
};

/* ============================== COURBE NEON (se dessine) ============================== */
export const Courbe: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.1, 0.25);
  const p = easeInOut(clamp((t - e.debut) / (e.duree_trace ?? 1.1)));
  const y0 = (e.y ?? 0.36) * 1920, haut = e.hauteur ?? 420;
  const pts: string[] = [];
  const N = 60;
  for (let i = 0; i <= N * p; i++) {
    const u = i / N;
    const v = e.forme === 'chute' ? (u < 0.7 ? u / 0.7 : 1 - (u - 0.7) / 0.3 * 0.8) : (Math.exp(3.2 * u) - 1) / (Math.exp(3.2) - 1);
    pts.push(`${(40 + u * 1000).toFixed(1)},${(y0 - v * haut).toFixed(1)}`);
  }
  const col = e.couleur === 'rouge' ? th.rouge : th.jaune;
  return (
    <AbsoluteFill style={{opacity: k}}>
      <svg width={W} height={1920} style={{position: 'absolute', inset: 0}}>
        {[0, 1, 2, 3].map((g) => <line key={g} x1={0} x2={W} y1={y0 - g * haut / 3} y2={y0 - g * haut / 3} stroke="rgba(255,255,255,0.12)" strokeWidth={2} />)}
        <polyline points={pts.join(' ')} fill="none" stroke={col} strokeWidth={26} strokeLinecap="round" strokeLinejoin="round" opacity={0.25} style={{filter: 'blur(10px)'}} />
        <polyline points={pts.join(' ')} fill="none" stroke={col} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </AbsoluteFill>);
};

/* ============================== CALENDRIER (une ou plusieurs pages qui se suivent) ============================== */
export const Calendrier: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const ts = t - e.debut;
  const pages: string[] = e.pages ?? ['MOIS'];
  const pas = e.intervalle ?? 0.6;
  const idx = Math.min(pages.length - 1, Math.floor(ts / pas));
  const sortie = easeIn(clamp((t - (e.fin - 0.22)) / 0.22));
  const s = ressort(ts, 9, 0.3);
  const flip = clamp((ts - idx * pas) / 0.18);
  return (
    <div style={{position: 'absolute', left: (e.x ?? 0.75) * W, top: (e.y ?? 0.2) * 1920,
      transform: `translate(-50%,-50%) rotate(${e.rot ?? 6}deg) scale(${Math.max(0, s) * (1 - sortie * 0.5)})`, opacity: 1 - sortie}}>
      <div style={{width: 260, height: 250, borderRadius: 34, background: '#FFFFFF', boxShadow: OMBRE_CARTE, overflow: 'hidden'}}>
        <div style={{height: 70, background: th.rouge}} />
        <div style={{height: 180, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: th.police.black,
          fontSize: pages[idx].length > 5 ? 54 : 70, color: '#151515', transform: `rotateX(${(1 - flip) * 80}deg)`}}>{pages[idx]}</div>
      </div>
    </div>);
};

/* ============================== COCHES (liste qui se coche sur l'image) ==============================
   e.items: [{texte, temps (s, absolu)}] */
export const Coches: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.15, 0.25);
  const y = (e.y ?? 0.42) * 1920;
  return (
    <div style={{position: 'absolute', top: y, left: (e.x ?? 0.3) * W, opacity: k}}>
      {(e.items ?? []).map((it: any, i: number) => {
        const ts = t - (it.temps ?? e.debut + i * 0.5);
        if (ts < 0) return null;
        const a = easeOut(clamp(ts / 0.2));
        const c = easeOut(clamp((ts - 0.08) / 0.2));
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 20, height: 86, opacity: a,
            transform: `translateX(${lerp(-30, 0, a)}px)`}}>
            <svg width={60} height={60} viewBox="0 0 50 50" style={{filter: 'drop-shadow(2px 5px 6px rgba(0,0,0,0.5))'}}>
              <rect x={2} y={2} width={46} height={46} rx={12} fill={th.jaune} />
              <path d="M13 26 L22 35 L38 16" fill="none" stroke="#151515" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round"
                strokeDasharray={42} strokeDashoffset={42 * (1 - c)} />
            </svg>
            <span style={{fontFamily: th.police.titre, fontSize: 64, color: '#FFFFFF', textShadow: th.ombre}}>{it.texte}</span>
          </div>);
      })}
    </div>);
};

/* ============================== ASSOMBRIR (fin en boucle) ============================== */
export const Assombrir: React.FC<{t: number; e: any}> = ({t, e}) => {
  const k = easeInOut(clamp((t - e.debut) / (e.duree ?? 0.35))) * (e.force ?? 0.5);
  return <AbsoluteFill style={{background: `rgba(20,0,10,${k})`}} />;
};

/* ============================== JAUGE (objectif qui se remplit, peut deborder) ==============================
   e.texte (titre au-dessus), e.valeur_txt (chiffre affiche), e.remplissage (0..1.4), e.duree_remplissage, e.y */
export const Jauge: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.3, 0.3);
  const cible = e.remplissage ?? 1;
  const p = easeInOut(clamp((t - e.debut - 0.25) / (e.duree_remplissage ?? 1.2))) * cible;
  const L = 760, x0 = (W - L) / 2, y = (e.y ?? 0.62) * 1920;
  const deborde = p > 1;
  return (
    <div style={{position: 'absolute', left: 0, top: y, width: W, opacity: k, transform: `translateY(${lerp(30, 0, k)}px)`}}>
      <div style={{textAlign: 'center', fontFamily: th.police.titre, fontSize: 44, color: '#FFFFFF', textShadow: th.ombre,
        textTransform: 'uppercase', letterSpacing: 1, marginBottom: 18}}>{e.texte}</div>
      <div style={{position: 'relative', marginLeft: x0, width: L, height: 64, borderRadius: 32, background: 'rgba(0,0,0,0.45)',
        border: '4px solid rgba(255,255,255,0.85)', boxShadow: OMBRE_CARTE, overflow: 'visible'}}>
        <div style={{position: 'absolute', left: 4, top: 4, bottom: 4, borderRadius: 26, width: `calc(${Math.min(p, 1) * 100}% - 8px)`,
          background: th.jaune, boxShadow: `0 0 30px ${th.jaune}aa`}} />
        {deborde && <div style={{position: 'absolute', left: L - 4, top: -6, height: 76, borderRadius: 30,
          width: (p - 1) * L, background: th.jaune, boxShadow: `0 0 40px ${th.jaune}`}} />}
      </div>
      <div style={{textAlign: 'center', fontFamily: th.police.black, fontSize: 84, color: th.jaune, textShadow: th.ombre,
        marginTop: 14, opacity: clamp((t - e.debut - 0.4) / 0.3)}}>{e.valeur_txt}</div>
    </div>);
};

/* ============================== TAMPON (s'imprime avec un petit choc) ============================== */
export const Tampon: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const ts = t - e.debut;
  const a = clamp(ts / 0.14);
  const choc = ts > 0.14 ? 1 + 0.05 * Math.exp(-(ts - 0.14) * 12) * Math.cos((ts - 0.14) * 40) : lerp(2.4, 1, easeIn(a));
  const sortie = easeIn(clamp((t - (e.fin - 0.25)) / 0.25));
  const col = e.couleur === 'rouge' ? th.rouge : th.jaune;
  return (
    <div style={{position: 'absolute', left: (e.x ?? 0.5) * W, top: (e.y ?? 0.44) * 1920, opacity: a * (1 - sortie),
      transform: `translate(-50%,-50%) rotate(${e.rot ?? -10}deg) scale(${choc})`}}>
      <div style={{border: `10px solid ${col}`, borderRadius: 22, padding: '14px 36px', fontFamily: th.police.black, fontSize: e.taille ?? 76,
        color: col, textTransform: 'uppercase', whiteSpace: 'nowrap', letterSpacing: 2, background: 'rgba(0,0,0,0.25)',
        textShadow: '0 4px 12px rgba(0,0,0,0.5)', boxShadow: '0 10px 30px rgba(0,0,0,0.35)'}}>{e.texte}</div>
    </div>);
};

/* ============================== SURLIGNEUR (trait jaune qui passe sous le texte) ============================== */
export const Surligneur: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.2, 0.25);
  const p = easeOut(clamp((t - e.debut - 0.15) / 0.45));
  return (
    <div style={{position: 'absolute', top: (e.y ?? 0.44) * 1920, width: W, display: 'flex', justifyContent: 'center', opacity: k}}>
      <div style={{position: 'relative', fontFamily: th.police.black, fontSize: e.taille ?? 92, color: '#FFFFFF', textTransform: 'uppercase',
        textShadow: th.ombre, whiteSpace: 'nowrap', padding: '0 18px'}}>
        <div style={{position: 'absolute', left: 0, bottom: '8%', height: '42%', width: `${p * 100}%`, background: th.jaune,
          borderRadius: 10, transform: 'rotate(-1.5deg)', zIndex: 0}} />
        <span style={{position: 'relative', zIndex: 1}}>{e.texte}</span>
      </div>
    </div>);
};
