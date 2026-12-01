import React from 'react';

// Icones au trait, dessinees dans une grille 100x100
const P: Record<string, React.ReactNode> = {
  croissance: (<><path d="M14 74 L40 46 L56 60 L86 28" /><path d="M66 28 L86 28 L86 48" /></>),
  coche: <path d="M22 52 L42 72 L80 30" />,
  etoile: <path d="M50 12 L61 38 L89 40 L67 58 L74 86 L50 71 L26 86 L33 58 L11 40 L39 38 Z" />,
  fusee: (<><path d="M50 10 C68 24 72 46 66 66 L34 66 C28 46 32 24 50 10 Z" /><circle cx="50" cy="38" r="8" /><path d="M34 58 L20 74 L34 72 M66 58 L80 74 L66 72 M44 76 L50 90 L56 76" /></>),
  utilisateurs: (<><circle cx="38" cy="36" r="13" /><path d="M14 82 C14 64 26 56 38 56 C50 56 62 64 62 82" /><circle cx="68" cy="32" r="10" /><path d="M64 52 C78 52 88 60 88 76" /></>),
  coeur: <path d="M50 84 C20 62 12 46 16 32 C20 18 40 14 50 30 C60 14 80 18 84 32 C88 46 80 62 50 84 Z" />,
  ampoule: (<><path d="M36 66 C30 58 24 50 24 40 C24 24 36 14 50 14 C64 14 76 24 76 40 C76 50 70 58 64 66 Z" /><path d="M38 76 L62 76 M42 86 L58 86" /></>),
  cible: (<><circle cx="50" cy="50" r="36" /><circle cx="50" cy="50" r="22" /><circle cx="50" cy="50" r="7" /></>),
  megaphone: (<><path d="M16 42 L16 60 L30 60 L66 80 L66 22 L30 42 Z" /><path d="M76 38 C82 44 82 58 76 64" /><path d="M30 60 L36 82 L46 82 L42 62" /></>),
  euro: (<><path d="M72 26 C64 18 52 16 42 22 C30 30 28 50 32 62 C38 80 58 86 72 76" /><path d="M18 44 L56 44 M18 58 L52 58" /></>),
};
export const ICONES = Object.keys(P);

export const Icone: React.FC<{nom: string; taille: number; couleur: string; trait?: number}> = ({nom, taille, couleur, trait = 7}) => (
  <svg width={taille} height={taille} viewBox="0 0 100 100" fill="none" stroke={couleur} strokeWidth={trait}
       strokeLinecap="round" strokeLinejoin="round" style={{overflow: 'visible'}}>
    {P[nom] ?? P.etoile}
  </svg>
);
