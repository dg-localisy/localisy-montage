import {Easing, interpolate} from 'remotion';

export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);
export const easeIn = Easing.bezier(0.55, 0, 1, 0.45);

/** progression 0->1 a l'entree, 1->0 a la sortie d'un effet (duree de fondu d) */
export const inOut = (t: number, debut: number, fin: number, dIn = 0.35, dOut = 0.3) => {
  const a = clamp((t - debut) / dIn);
  const b = clamp((fin - t) / dOut);
  return Math.min(easeOut(a), easeInOut(b));
};

/** ressort simple (rebond) : 0 -> 1 avec depassement */
export const ressort = (t: number, raideur = 9, amorti = 0.32) => {
  if (t <= 0) return 0;
  return 1 - Math.exp(-amorti * raideur * t * 2.2) * Math.cos(raideur * t * 2.2);
};

export const formatNombre = (v: number, decimales = 0) => {
  const s = v.toFixed(decimales).replace('.', ',');
  const [ent, dec] = s.split(',');
  const e = ent.replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
  return dec ? `${e},${dec}` : e;
};

export const interp = (t: number, inR: number[], outR: number[], ease = easeInOut) =>
  interpolate(t, inR, outR, {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});

export type Theme = {
  texte: string;
  accent: string;
  lumiere: string;
  noir: string;
  opaciteAutres: number;
  ombre: string;
  police: {normal: string; titre: string; black?: string; petit?: string};
  jaune?: string; rouge?: string; rougeFonce?: string;
  dispositionFort?: 'escalier' | 'empile';
  tailles: {normal: number; petit: number; fort: number; titre: number};
  ySousTitres: number;
};
