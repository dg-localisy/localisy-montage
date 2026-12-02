import React from 'react';
import {AbsoluteFill, random} from 'remotion';
import {Icone} from './Icones';
import {clamp, easeIn, easeInOut, easeOut, formatNombre, inOut, interp, lerp, ressort, Theme} from './outils';

const W = 1080;

/* ============================== SOUS-TITRES ============================== */
export type Mot = {texte: string; debut: number; fin: number; cle: boolean; couleur?: string};
export type Groupe = {debut: number; fin: number; mots: number[]; mode: 'normal' | 'fort'};

export const SousTitres: React.FC<{t: number; mots: Mot[]; groupes: Groupe[]; th: Theme; echelle: number; y: number}> =
  ({t, mots, groupes, th, echelle, y}) => {
  const gi = groupes.findIndex((g, i) => t >= g.debut - 0.04 && t < (groupes[i + 1]?.debut ?? g.fin + 0.5) && t < g.fin + 0.5);
  if (gi < 0) return null;
  const g = groupes[gi];
  const rendMot = (i: number, taille: number, police: string, k: number) => {
    const m = mots[i];
    const vis = clamp((t - (m.debut - 0.03)) / 0.07);
    if (vis <= 0) return <span key={i} style={{opacity: 0, marginRight: taille * 0.26}}>{m.texte}</span>;
    const actif = t >= m.debut - 0.03 && t < m.fin + 0.06;
    return (
      <span key={i} style={{
        display: 'inline-block', marginRight: taille * 0.26, opacity: vis * (actif ? 1 : th.opaciteAutres),
        color: m.couleur ?? (actif ? th.accent : th.texte), transform: `scale(${lerp(0.9, 1, easeOut(vis))})`,
        fontFamily: police, fontSize: taille, transformOrigin: '50% 80%',
      }}>{m.texte}</span>
    );
  };
  const base: React.CSSProperties = {position: 'absolute', left: 0, width: W, textShadow: th.ombre, lineHeight: 1.05,
    transform: `scale(${echelle})`, transformOrigin: `50% ${y}px`, top: 0, height: 1920};
  if (g.mode === 'normal') {
    return (
      <div style={base}>
        <div style={{position: 'absolute', top: y - th.tailles.normal * 0.6, width: W, textAlign: 'center', whiteSpace: 'nowrap'}}>
          {g.mots.map((i) => rendMot(i, th.tailles.normal, th.police.normal, 1))}
        </div>
      </div>
    );
  }
  // mode "mot fort" : petits mots au-dessus, mot-cle en police de titre, decale en escalier
  const petits = g.mots.filter((i) => !mots[i].cle);
  const cles = g.mots.filter((i) => mots[i].cle);
  if (th.dispositionFort === 'empile') {
    // charte v2 : petits mots en MAJUSCULES au-dessus, mot fort tres grand, colore, centre
    const vis = (i: number) => clamp((t - (mots[i].debut - 0.03)) / 0.07);
    return (
      <div style={base}>
        <div style={{position: 'absolute', top: y - th.tailles.fort * 0.75, width: W, textAlign: 'center', textTransform: 'uppercase'}}>
          <div style={{whiteSpace: 'nowrap', fontFamily: th.police.titre, fontSize: th.tailles.petit, color: th.texte, letterSpacing: 1}}>
            {petits.map((i) => <span key={i} style={{opacity: vis(i), marginRight: '0.28em'}}>{mots[i].texte}</span>)}
          </div>
          <div style={{whiteSpace: 'nowrap', fontFamily: th.police.black ?? th.police.titre, lineHeight: 0.95, marginTop: 2,
            // taille ajustee pour que le mot tienne dans 880 px (Figtree Black majuscule ~ 0.68 em par lettre)
            fontSize: Math.min(th.tailles.fort, 880 / (0.68 * Math.max(1, cles.map((i) => mots[i].texte.replace(/[.,;:!?]+$/, '')).join(' ').length)))}}>
            {cles.map((i) => {
              const v = vis(i);
              return <span key={i} style={{display: 'inline-block', opacity: v, color: mots[i].couleur ?? th.jaune ?? th.texte,
                transform: `scale(${lerp(1.35, 1, easeOut(v))})`, marginRight: '0.2em'}}>{mots[i].texte.replace(/[.,;:!?]+$/, '')}</span>;
            })}
          </div>
        </div>
      </div>
    );
  }
  return (
    <div style={base}>
      <div style={{position: 'absolute', top: y - th.tailles.fort * 0.95, left: 170, width: 820}}>
        <div style={{whiteSpace: 'nowrap'}}>{petits.map((i) => rendMot(i, th.tailles.petit, th.police.normal, 1))}</div>
        <div style={{whiteSpace: 'nowrap', paddingLeft: 70, marginTop: -8}}>{cles.map((i) => rendMot(i, th.tailles.fort, th.police.titre, 1))}</div>
      </div>
    </div>
  );
};

/* ============================== ACCROCHE ============================== */
export const Accroche: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const k = inOut(t, e.debut, e.fin, 0.4, 0.3);
  const ts = t - e.debut;
  const sur = clamp(ts / 0.45);
  const debutTitre = 0.35, vitesse = e.vitesse ?? 0.045;
  const n = Math.floor(clamp((ts - debutTitre) / vitesse, 0, 999));
  const titre: string = e.titre ?? '';
  const visible = titre.slice(0, n);
  const fini = n >= titre.length;
  const curseur = !fini || Math.floor(ts * 2.4) % 2 === 0;
  return (
    <AbsoluteFill style={{opacity: k}}>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 25%, rgba(0,0,0,0.45) 50%, rgba(0,0,0,0) 75%)'}} />
      <div style={{position: 'absolute', top: 760, width: W, textAlign: 'center', fontFamily: th.police.normal, fontSize: 40,
        letterSpacing: 12, color: th.texte, opacity: easeOut(sur) * 0.9, transform: `translateY(${lerp(18, 0, easeOut(sur))}px)`,
        textShadow: th.ombre, textTransform: 'uppercase'}}>{e.surtitre}</div>
      <div style={{position: 'absolute', top: 830, left: 90, width: 900, textAlign: 'center', fontFamily: th.police.titre,
        fontSize: e.taille ?? th.tailles.titre, lineHeight: 1.04, color: th.texte, textShadow: th.ombre}}>
        {visible}
        <span style={{display: 'inline-block', width: 8, height: (e.taille ?? th.tailles.titre) * 0.82, marginLeft: 6,
          background: th.accent, opacity: curseur ? 1 : 0, verticalAlign: '-6%'}} />
      </div>
    </AbsoluteFill>
  );
};

/* ============================== GRAND TITRE 3D ============================== */
export const GrandTitre: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const ts = t - e.debut;
  const r = ressort(ts, 7, 0.45);
  const sortie = easeIn(clamp((t - (e.fin - 0.25)) / 0.25));
  const rot = lerp(78, 0, clamp(r, 0, 1.2));
  const mots: string[] = (e.texte ?? '').split(' ');
  return (
    <AbsoluteFill style={{perspective: 1100, perspectiveOrigin: '50% 45%'}}>
      <div style={{position: 'absolute', top: e.y ?? 700, left: 70, width: 940, textAlign: 'center', fontFamily: th.police.titre,
        fontSize: e.taille ?? th.tailles.titre, lineHeight: 1.03, color: th.texte, textShadow: th.ombre,
        transform: `translateZ(${lerp(-500, 0, clamp(r, 0, 1))}px) rotateX(${rot}deg) translateY(${sortie * -60}px)`,
        transformOrigin: '50% 100%', opacity: clamp(ts / 0.12) * (1 - sortie)}}>
        {mots.map((m, i) => {
          const ki = clamp((ts - 0.06 * i) / 0.25);
          return <span key={i} style={{display: 'inline-block', marginRight: '0.24em', opacity: ki,
            transform: `translateY(${lerp(40, 0, easeOut(ki))}px)`}}>{m}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ============================== ICONE + PARTICULES ============================== */
export const IconeAnim: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const ts = t - e.debut;
  const s = ressort(ts, 10, 0.28);
  const sortie = easeIn(clamp((t - (e.fin - 0.22)) / 0.22));
  const taille = e.taille ?? 230;
  const cx = (e.x ?? 0.5) * W, cy = (e.y ?? 0.3) * 1920;
  const nb = 16;
  return (
    <AbsoluteFill>
      {Array.from({length: nb}).map((_, i) => {
        const ang = (i / nb) * Math.PI * 2 + random(`a${i}${e.debut}`) * 0.4;
        const dist = (0.55 + random(`d${i}${e.debut}`) * 0.5) * taille * 1.05;
        const p = clamp((ts - 0.05) / 0.7);
        const d = easeOut(p) * dist;
        const sz = lerp(14, 3, p) * (0.6 + random(`s${i}`) * 0.6);
        const etoile = i % 4 === 0;
        return <div key={i} style={{position: 'absolute', left: cx + Math.cos(ang) * (taille * 0.45 + d) - sz / 2,
          top: cy + Math.sin(ang) * (taille * 0.45 + d) - sz / 2, width: sz, height: sz, background: th.texte,
          borderRadius: etoile ? 2 : '50%', transform: etoile ? `rotate(${45 + p * 90}deg)` : undefined,
          opacity: (p > 0 ? 1 : 0) * (1 - p) * (1 - sortie), boxShadow: `0 0 ${sz}px rgba(255,255,255,0.8)`}} />;
      })}
      <div style={{position: 'absolute', left: cx - taille / 2, top: cy - taille / 2, width: taille, height: taille,
        transform: `scale(${Math.max(0, s) * (1 - sortie * 0.6)}) rotate(${(1 - clamp(s)) * -18}deg)`, opacity: 1 - sortie,
        filter: 'drop-shadow(3px 7px 8px rgba(0,0,0,0.85))'}}>
        <div style={{width: taille, height: taille, borderRadius: taille * 0.28, border: `${taille * 0.045}px solid ${th.texte}`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(0,0,0,0.18)', backdropFilter: 'blur(6px)'}}>
          <Icone nom={e.icone} taille={taille * 0.62} couleur={th.texte} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ============================== COMPTEUR ============================== */
export const Compteur: React.FC<{t: number; e: any; th: Theme; dans?: boolean}> = ({t, e, th, dans}) => {
  const ts = t - e.debut;
  const duree = e.duree_defilement ?? 0.9;
  const p = easeOut(clamp(ts / duree));
  const v = lerp(e.depart ?? 0, e.valeur, p);
  const k = inOut(t, e.debut, e.fin, 0.25, 0.25);
  const impact = ts > duree ? 1 + 0.06 * Math.exp(-(ts - duree) * 9) * Math.cos((ts - duree) * 30) : 1;
  const taille = e.taille ?? 230;
  const box: React.CSSProperties = dans
    ? {position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}
    : {position: 'absolute', top: (e.y ?? 0.3) * 1920 - taille * 0.6, width: W, display: 'flex', flexDirection: 'column', alignItems: 'center'};
  // glitch leger (noir et blanc) juste apres l'arrivee du chiffre
  const g = e.glitch && ts >= duree && ts < duree + 0.3 ? Math.round(ts * 30) : null;
  const gx = g === null ? 0 : (random(`gx${g}${e.debut}`) - 0.5) * 36;
  const texte = <>{e.prefixe ?? ''}{formatNombre(v, e.decimales ?? 0)}{e.suffixe ?? ''}</>;
  const styleNb: React.CSSProperties = {fontFamily: th.police.titre, fontSize: taille, lineHeight: 1, fontVariantNumeric: 'tabular-nums'};
  return (
    <div style={{...box, opacity: k, textShadow: th.ombre, color: e.couleur === 'jaune' ? (th.jaune ?? th.texte) : e.couleur === 'rouge' ? (th.rouge ?? th.texte) : th.texte}}>
      <div style={{position: 'relative', transform: `translateX(${gx}px) scale(${impact * lerp(0.85, 1, k)})`}}>
        <div style={styleNb}>{texte}</div>
        {g !== null && [-1, 1].map((d) => (
          <div key={d} style={{...styleNb, position: 'absolute', inset: 0, textAlign: 'center', textShadow: 'none',
            transform: `translateX(${d * (8 + random(`gd${g}${d}`) * 14)}px)`, opacity: 0.38,
            clipPath: `inset(${Math.floor(random(`gt${g}${d}`) * 60)}% 0 ${Math.floor(random(`gb${g}${d}`) * 30)}% 0)`}}>{texte}</div>))}
      </div>
      {e.label && <div style={{fontFamily: th.police.normal, fontSize: 54, color: th.texte, marginTop: 6, opacity: clamp((ts - 0.3) / 0.3)}}>{e.label}</div>}
    </div>
  );
};

/* ============================== CARTES (panneau sous la video reduite) ============================== */
export const PANNEAU = {top: 1145, left: 70, width: 870, height: 355};

const Entonnoir: React.FC<{ts: number; e: any; th: Theme}> = ({ts, e, th}) => {
  const etapes: any[] = e.etapes ?? [{label: 'Visiteurs', valeur: '10 000'}, {label: 'Prospects', valeur: '1 200'}, {label: 'Clients', valeur: '180'}];
  const h = PANNEAU.height / etapes.length;
  return (<>{etapes.map((s, i) => {
    const k = ressort(ts - 0.12 - i * 0.18, 9, 0.4);
    const wTop = lerp(PANNEAU.width, PANNEAU.width * 0.38, i / etapes.length);
    const wBot = lerp(PANNEAU.width, PANNEAU.width * 0.38, (i + 1) / etapes.length);
    const x0 = (PANNEAU.width - wTop) / 2, x1 = (PANNEAU.width - wBot) / 2;
    return (
      <div key={i} style={{position: 'absolute', top: i * h + 4, left: 0, width: PANNEAU.width, height: h - 8,
        transform: `translateY(${(1 - clamp(k, 0, 1.2)) * -80}px)`, opacity: clamp(k * 3)}}>
        <div style={{position: 'absolute', inset: 0, background: th.texte, opacity: 1 - i * 0.22,
          clipPath: `polygon(${x0}px 0, ${PANNEAU.width - x0}px 0, ${PANNEAU.width - x1}px 100%, ${x1}px 100%)`}} />
        <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 22,
          fontFamily: th.police.normal, fontSize: 36, color: th.noir}}>
          <span style={{fontFamily: th.police.titre, fontSize: 44}}>{s.valeur}</span><span>{s.label}</span>
        </div>
      </div>);
  })}</>);
};

const ChatIA: React.FC<{ts: number; e: any; th: Theme}> = ({ts, e, th}) => {
  const q: string = e.message ?? 'Comment tripler mes ventes ?';
  const rep: string = e.reponse ?? 'Avec une stratégie de contenu claire et régulière.';
  const vT = e.vitesse_frappe ?? 0.04;
  const t0 = 0.35, nQ = Math.floor(clamp((ts - t0) / vT, 0, q.length));
  const finQ = t0 + q.length * vT + 0.15;
  const attente = e.attente ?? 0.7;
  const tRep = finQ + attente;
  const motsRep = rep.split(' ');
  const nR = Math.floor(clamp((ts - tRep) / 0.06, 0, motsRep.length));
  const bulle = (droite: boolean): React.CSSProperties => ({alignSelf: droite ? 'flex-end' : 'flex-start', maxWidth: '82%',
    padding: '16px 24px', borderRadius: 30, fontFamily: th.police.normal, fontSize: 31, lineHeight: 1.25,
    background: droite ? th.texte : 'rgba(255,255,255,0.12)', color: droite ? th.noir : th.texte,
    borderBottomRightRadius: droite ? 8 : 30, borderBottomLeftRadius: droite ? 30 : 8});
  return (
    <div style={{position: 'absolute', inset: 0, borderRadius: 34, background: 'rgba(14,14,16,0.92)',
      border: '2px solid rgba(255,255,255,0.14)', boxShadow: '0 30px 60px rgba(0,0,0,0.5)', overflow: 'hidden',
      display: 'flex', flexDirection: 'column'}}>
      <div style={{height: 58, display: 'flex', alignItems: 'center', gap: 10, padding: '0 24px', borderBottom: '1px solid rgba(255,255,255,0.1)'}}>
        {[0, 1, 2].map((i) => <div key={i} style={{width: 14, height: 14, borderRadius: 7, background: 'rgba(255,255,255,0.35)'}} />)}
        <div style={{marginLeft: 14, fontFamily: th.police.normal, fontSize: 26, color: 'rgba(255,255,255,0.8)'}}>{e.titre_fenetre ?? 'Assistant IA'}</div>
      </div>
      <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 16, padding: '20px 24px'}}>
        {nQ > 0 && <div style={bulle(true)}>{q.slice(0, nQ)}{nQ < q.length && <span style={{opacity: Math.floor(ts * 6) % 2 ? 1 : 0.2}}>▍</span>}</div>}
        {ts > finQ && ts < tRep && (
          <div style={{...bulle(false), display: 'flex', gap: 10, padding: '22px 26px'}}>
            {[0, 1, 2].map((i) => <div key={i} style={{width: 14, height: 14, borderRadius: 7, background: th.texte,
              opacity: 0.35 + 0.65 * Math.max(0, Math.sin((ts * 9) - i * 0.9))}} />)}
          </div>)}
        {ts >= tRep && <div style={{...bulle(false), opacity: clamp((ts - tRep) / 0.15),
          transform: `translateY(${lerp(20, 0, easeOut(clamp((ts - tRep) / 0.25)))}px)`}}>
          {motsRep.slice(0, Math.max(1, nR)).join(' ')}</div>}
      </div>
    </div>);
};
export const chatTemps = (e: any) => {
  const q: string = e.message ?? 'Comment tripler mes ventes ?';
  return 0.35 + q.length * (e.vitesse_frappe ?? 0.04) + 0.15 + 0.7;
};

const Checklist: React.FC<{ts: number; e: any; th: Theme}> = ({ts, e, th}) => {
  const items: string[] = e.items ?? ['Audit', 'Stratégie', 'Contenus'];
  const pas = e.intervalle ?? 0.45;
  const h = Math.min(100, PANNEAU.height / items.length);
  return (<>{items.map((it, i) => {
    const tA = 0.15 + i * pas;
    const a = easeOut(clamp((ts - tA) / 0.25));
    const c = easeInOut(clamp((ts - tA - 0.2) / 0.25));
    return (
      <div key={i} style={{position: 'absolute', top: (PANNEAU.height - h * items.length) / 2 + i * h, left: 40, height: h,
        display: 'flex', alignItems: 'center', gap: 30, opacity: a, transform: `translateX(${lerp(-40, 0, a)}px)`}}>
        <svg width={62} height={62} viewBox="0 0 62 62" style={{filter: 'drop-shadow(3px 6px 6px rgba(0,0,0,0.7))'}}>
          <rect x={3} y={3} width={56} height={56} rx={16} fill={c > 0.5 ? th.texte : 'none'} stroke={th.texte} strokeWidth={5} />
          <path d="M16 32 L27 43 L47 20" fill="none" stroke={th.noir} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round"
            strokeDasharray={50} strokeDashoffset={50 * (1 - c)} />
        </svg>
        <span style={{fontFamily: th.police.normal, fontSize: 46, color: th.texte, textShadow: th.ombre,
          opacity: lerp(0.75, 1, c)}}>{it}</span>
      </div>);
  })}</>);
};
export const checklistTemps = (e: any) => (e.items ?? ['a', 'b', 'c']).map((_: any, i: number) => 0.15 + i * (e.intervalle ?? 0.45) + 0.3);

export const Carte: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const ts = t - e.debut - 0.25; // l'animation demarre quand la video a fini de se reduire
  const k = inOut(t, e.debut + 0.15, e.fin, 0.35, 0.25);
  return (
    <div style={{position: 'absolute', ...PANNEAU, opacity: k, transform: `translateY(${lerp(60, 0, k)}px)`}}>
      {e.animation === 'entonnoir' && <Entonnoir ts={ts} e={e} th={th} />}
      {e.animation === 'chat_ia' && <ChatIA ts={ts} e={e} th={th} />}
      {e.animation === 'checklist' && <Checklist ts={ts} e={e} th={th} />}
      {e.animation === 'gros_chiffre' && <Compteur t={t - 0.25} e={{...e, taille: e.taille ?? 210}} th={th} dans />}
    </div>);
};

/* ============================== TRANSITION LUMIERE ============================== */
export const Lumiere: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const d = e.duree ?? 0.7;
  const u = (t - (e.temps - d / 2)) / d;
  if (u < 0 || u > 1) return null;
  const a = Math.sin(Math.PI * u);
  const x = lerp(-20, 120, easeInOut(u));
  return (
    <AbsoluteFill style={{mixBlendMode: 'screen', opacity: a * 0.95}}>
      <AbsoluteFill style={{background: `radial-gradient(ellipse 55% 40% at ${x}% 40%, ${th.lumiere} 0%, rgba(0,0,0,0) 70%)`}} />
      <AbsoluteFill style={{background: `radial-gradient(ellipse 35% 60% at ${x - 18}% 65%, ${th.lumiere}AA 0%, rgba(0,0,0,0) 70%)`}} />
      <AbsoluteFill style={{background: th.lumiere, opacity: Math.pow(a, 3) * 0.35}} />
    </AbsoluteFill>);
};

/* ============================== BARRE DE CHAPITRES ============================== */
export const Chapitres: React.FC<{t: number; chapitres: any[]; duree: number; th: Theme; visible: number}> = ({t, chapitres, duree, th, visible}) => {
  if (!chapitres?.length || visible <= 0) return null;
  const gauche = 70, largeur = 870, gap = 10;
  const iC = chapitres.reduce((acc, c, i) => (t >= c.debut ? i : acc), 0);
  return (
    <div style={{position: 'absolute', top: 236, left: gauche, width: largeur, opacity: visible}}>
      <div style={{display: 'flex', gap}}>
        {chapitres.map((c, i) => {
          const fin = chapitres[i + 1]?.debut ?? duree;
          const p = clamp((t - c.debut) / (fin - c.debut));
          return <div key={i} style={{flex: fin - c.debut, height: 7, borderRadius: 4, background: 'rgba(255,255,255,0.28)', overflow: 'hidden',
            boxShadow: '0 2px 6px rgba(0,0,0,0.35)'}}>
            <div style={{width: `${p * 100}%`, height: '100%', background: th.texte}} /></div>;
        })}
      </div>
      <div style={{marginTop: 14, fontFamily: th.police.normal, fontSize: 28, letterSpacing: 5, textTransform: 'uppercase',
        color: th.texte, textShadow: th.ombre, opacity: 0.9}}>{chapitres[iC].titre}</div>
    </div>);
};

/* ============================== CARTE DE FIN ============================== */
export const CarteFin: React.FC<{t: number; e: any; th: Theme}> = ({t, e, th}) => {
  const ts = t - e.debut;
  if (ts < 0) return null;
  const k = easeOut(clamp(ts / 0.5));
  const n = easeOut(clamp((ts - 0.2) / 0.5));
  const l = easeInOut(clamp((ts - 0.45) / 0.5));
  return (
    <AbsoluteFill style={{background: th.noir, opacity: k, alignItems: 'center', justifyContent: 'center'}}>
      <div style={{transform: `scale(${lerp(0.94, 1, n)})`, opacity: n, textAlign: 'center', color: th.texte}}>
        <div style={{fontFamily: th.police.titre, fontSize: 100, lineHeight: 1}}>{e.nom}</div>
        <div style={{width: 520 * l, height: 4, background: th.accent, margin: '34px auto'}} />
        <div style={{fontFamily: th.police.normal, fontSize: 40, letterSpacing: 16, opacity: l}}>{e.sous_titre ?? ''}</div>
      </div>
    </AbsoluteFill>);
};

/* ============================== GRAIN ============================== */
export const Grain: React.FC<{frame: number; force: number}> = ({frame, force}) => (
  <AbsoluteFill style={{mixBlendMode: 'overlay', opacity: force, pointerEvents: 'none'}}>
    <svg width="100%" height="100%">
      <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={frame % 60} stitchTiles="stitch" />
        <feColorMatrix type="saturate" values="0" /></filter>
      <rect width="100%" height="100%" filter="url(#grain)" />
    </svg>
  </AbsoluteFill>
);

/* ============================== SOUS-TITRES EN BLOCS (style « Marketing-rapporte ») ==============================
   Chaque ligne apparait d'un coup (flou -> net) quand on commence a la dire ; 1 a 3 lignes s'empilent,
   tailles et epaisseurs variees ; le bloc s'efface (net -> flou) a la fin de la phrase. */
export type LigneBloc = {mots: number[]; debut: number; taille: number; police: string; dx: number};
export type Bloc = {debut: number; fin: number; lignes: LigneBloc[]};
export const SousTitresBlocs: React.FC<{t: number; mots: Mot[]; blocs: Bloc[]; th: Theme; y: number}> = ({t, mots, blocs, th, y}) => {
  const bi = blocs.findIndex((b, i) => t >= b.debut - 0.05 && t < Math.min(b.fin + 0.35, blocs[i + 1]?.debut ?? 1e9));
  if (bi < 0) return null;
  const b = blocs[bi];
  const finBloc = Math.min(b.fin + 0.35, blocs[bi + 1]?.debut ?? 1e9);
  const sortie = clamp((t - (finBloc - 0.12)) / 0.12);
  let top = y - (b.lignes[0]?.taille ?? 60) * 0.7;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: W, height: 1920}}>
      {b.lignes.map((l, i) => {
        const a = clamp((t - (l.debut - 0.04)) / 0.12);
        const yl = top; top += l.taille * 1.08;
        if (a <= 0) return null;
        const k = a * (1 - sortie);
        return (
          <div key={i} style={{position: 'absolute', top: yl, left: 0, width: W, textAlign: 'center', whiteSpace: 'nowrap',
            fontFamily: l.police, fontSize: l.taille, lineHeight: 1, color: th.texte, textShadow: th.ombre, opacity: k,
            filter: `blur(${((1 - a) * 10 + sortie * 10).toFixed(2)}px)`, transform: `translateX(${l.dx}px) scale(${lerp(1.04, 1, easeOut(a))})`}}>
            {l.mots.map((mi, j) => <span key={j} style={{color: mots[mi].couleur ?? th.texte}}>{(j ? ' ' : '') + mots[mi].texte}</span>)}
          </div>);
      })}
    </div>);
};
