#!/usr/bin/env python3
"""
MOTEUR D'ANIMATION LOCALISY
    python3 composer.py effets.json            -> images d'apercu de chaque animation (a verifier)
    python3 composer.py effets.json --video    -> rendu complet (apres verification des images)

Lit ../ma-charte.json (racine du depot) + effets.json (temps en secondes).
"""
import argparse, difflib, json, math, os, re, shutil, subprocess, sys, unicodedata
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(ICI, "public")
RACINE = os.path.dirname(ICI)
CHARTE = os.path.join(RACINE, "ma-charte.json")
FPS = 30

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode: raise RuntimeError(" ".join(cmd[:3]) + "\n" + (r.stderr or r.stdout)[-3000:])
    return r.stdout + r.stderr

# ----------------------------------------------------------------------------- effets sonores (ffmpeg)
SFX = {
    # whoosh : bruit rose filtre, enveloppe en cloche, leger phaser
    "whoosh": "anoisesrc=d=0.55:c=pink:a=0.9,highpass=f=250,lowpass=f=4500,"
              "volume='pow(sin(PI*t/0.55),2)':eval=frame,aphaser=type=t:speed=2,afade=t=out:st=0.45:d=0.1",
    # whoosh doux pour les zooms
    "whoosh_doux": "anoisesrc=d=0.45:c=brown:a=0.9,lowpass=f=1800,volume='pow(sin(PI*t/0.45),2)':eval=frame",
    # montee : glissando sinusoidal + souffle qui grossit
    "montee": "aevalsrc='0.5*sin(2*PI*(180*t+380*t*t))*pow(t/0.9,2)+0.15*(random(0)-0.5)*t/0.9':d=0.9:s=48000,"
              "lowpass=f=5000,afade=t=out:st=0.82:d=0.08",
    # impact : basse qui chute + claquement
    "impact": "aevalsrc='0.9*sin(2*PI*(70-25*t)*t)*exp(-7*t)+0.5*(random(0)-0.5)*exp(-45*t)':d=0.7:s=48000,lowpass=f=2500",
    # scintillement : petites cloches aigues en cascade
    "scintillement": "aevalsrc='0.35*sin(2*PI*2637*t)*exp(-9*t)+0.3*sin(2*PI*3520*t)*exp(-9*(t-0.07))*gt(t,0.07)"
                     "+0.25*sin(2*PI*4186*t)*exp(-9*(t-0.14))*gt(t,0.14)+0.2*sin(2*PI*5274*t)*exp(-10*(t-0.21))*gt(t,0.21)':d=0.8:s=48000",
    # pop : petit rebond (icones, bulle de chat)
    "pop": "aevalsrc='0.8*sin(2*PI*(500+900*exp(-30*t))*t)*exp(-22*t)':d=0.25:s=48000",
    # tic : coche, frappe
    "tic": "aevalsrc='0.7*sin(2*PI*1800*t)*exp(-60*t)+0.3*(random(0)-0.5)*exp(-120*t)':d=0.08:s=48000",
    # --- sons doux de la charte v2 ---
    # souffle : air filtre, attaque et chute douces
    "souffle": "anoisesrc=d=0.4:c=pink:a=0.9,bandpass=f=1600:width_type=o:w=1.6,lowpass=f=5000,"
               "volume='pow(sin(PI*t/0.4),2)':eval=frame",
    # clic : petit clic boise (coches)
    "clic": "aevalsrc='0.55*sin(2*PI*1050*t)*exp(-95*t)+0.45*sin(2*PI*230*t)*exp(-45*t)':d=0.14:s=48000,lowpass=f=4000",
    # bulle : petite note ronde qui monte un peu (apparition)
    "bulle": "aevalsrc='0.5*sin(2*PI*(480*t+900*t*t))*sin(PI*min(t/0.12\\,1))*exp(-14*t)':d=0.22:s=48000,lowpass=f=2500",
    # basse : coup sourd et rond (chiffres, tampon)
    "basse": "aevalsrc='0.9*sin(2*PI*58*t)*exp(-6*t)*(1-exp(-150*t))+0.15*sin(2*PI*116*t)*exp(-9*t)':d=0.6:s=48000",
    # cloche : carillon doux (objectif atteint)
    "cloche": "aevalsrc='(0.3*sin(2*PI*660*t)*exp(-3*t)+0.2*sin(2*PI*990*t)*exp(-4*t)+0.1*sin(2*PI*1320*t)*exp(-5*t))*(1-exp(-60*t))':d=1.2:s=48000",
    # page : froissement de papier tres court (etiquettes)
    "page": "anoisesrc=d=0.18:c=white:a=0.8,highpass=f=1800,lowpass=f=7000,volume='exp(-28*t)':eval=frame",
    # --- dynamisme (09/12/2026) ---
    # riser : souffle qui monte doucement (filtre qui s'ouvre) + note qui glisse vers l'aigu, 1,6 s, s'arrete net
    "riser": "aevalsrc='(0.32*sin(2*PI*(110*t+95*t*t))+0.18*sin(2*PI*(220*t+190*t*t)))*pow(t/1.6,2.2)':d=1.6:s=48000[a];"
             "anoisesrc=d=1.6:c=pink:a=0.7,highpass=f=300,volume='pow(t/1.6,2.6)':eval=frame,"
             "lowpass=f=6000[b];[a][b]amix=inputs=2:normalize=0,afade=t=out:st=1.55:d=0.05",
    # impact doux : coup sourd et rond avec un peu d'air, sans claquement agressif
    "impact_doux": "aevalsrc='0.9*sin(2*PI*(62-18*t)*t)*exp(-5*t)*(1-exp(-200*t))+0.25*(random(0)-0.5)*exp(-30*t)':d=0.9:s=48000,lowpass=f=1800",
    # whoosh court : passage d'air rapide (changements de plan, entrees d'animations)
    "whoosh_court": "anoisesrc=d=0.32:c=pink:a=0.9,bandpass=f=1200:width_type=o:w=2,"
                    "volume='pow(sin(PI*t/0.32),3)':eval=frame,lowpass=f=6000",
}
# charte v2 : quel son pour quel effet (plus doux que pop / tic / montee)
SONS_V2 = {"etiquettes": "page", "badge": "bulle", "teinte": "souffle", "courbe": "souffle", "barres": "bulle",
           "coches": "clic", "compteur": "basse", "titre": "souffle", "icone": "bulle", "jauge": "souffle",
           "tampon": "basse", "surligneur": "souffle", "calendrier": "page"}
# volume de chaque son doux, mesure pour qu'il reste 2 a 4 dB SOUS la voix (charte : jamais plus de +6 dB)
VOLUMES_V2 = {"souffle": 0.32, "bulle": 0.28, "basse": 0.106, "cloche": 0.124, "page": 0.19, "clic": 0.26,
              "riser": 0.13, "impact_doux": 0.12, "whoosh_court": 0.42}

def deplier_dynamisme(effets):
    """Un effet "riser" {fin, duree, impact, flash, secousse} devient : son qui monte jusqu'a "fin",
    poussee lente de la camera, puis (au choix) impact sonore, flash blanc et secousse au moment "fin"."""
    plus = []
    for e in effets:
        if e["type"] != "riser": continue
        d = e.get("duree", 1.6); e["debut"] = round(e["fin"] - d, 3)
        if e.get("impact", True): plus.append({"type": "son", "fichier": "impact_doux", "temps": e["fin"], "volume": e.get("volume_impact")})
        if e.get("flash"): plus.append({"type": "flash", "temps": e["fin"], "force": e.get("flash") if isinstance(e.get("flash"), (int, float)) and not isinstance(e.get("flash"), bool) else 0.45})
        if e.get("secousse"): plus.append({"type": "secousse", "debut": e["fin"], "fin": round(e["fin"] + 0.35, 3), "force": 18})
    effets.extend(plus)

def fabriquer_sfx():
    os.makedirs(os.path.join(PUBLIC, "sfx"), exist_ok=True)
    for nom, f in SFX.items():
        out = os.path.join(PUBLIC, "sfx", f"{nom}.wav")
        if not os.path.exists(out):
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f, "-ac", "2", "-ar", "48000", out])

def fabriquer_musique_test(duree, out):
    """Nappe d'ambiance minimaliste (accords doux) pour tester le ducking."""
    accords = [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 311.13)]
    parts = []
    for i, (a, b, c) in enumerate(accords):
        st = i * 2.5
        env = f"(gte(mod(t,10),{st})*lt(mod(t,10),{st + 2.5}))*sin(PI*(mod(t,10)-{st})/2.5)"
        parts.append(f"{env}*(sin(2*PI*{a}*t)+0.7*sin(2*PI*{b}*t)+0.6*sin(2*PI*{c}*t)+0.3*sin(2*PI*{a/2}*t))")
    expr = "0.12*(" + "+".join(parts) + ")"
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc='{expr}':d={duree:.2f}:s=48000",
         "-af", "lowpass=f=1600,aecho=0.8:0.7:120|240:0.35|0.2", "-ac", "2", out])

def lufs(path):
    out = run(["ffmpeg", "-v", "info", "-i", path, "-vn", "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", out)
    return float(m[-1]) if m else -70.0

# ----------------------------------------------------------------------------- mots / sous-titres
def norm(w):
    w = unicodedata.normalize("NFC", w).replace("\u2019", "'").lower()
    return re.sub(r"[^\w'\-]", "", w).strip("-'")

def corriger(texte, charte):
    ponct = re.match(r"^(.*?)([.,;:!?…]*)$", texte)
    coeur, fin = ponct.group(1), ponct.group(2)
    n = norm(coeur)
    for bon, mauvais in charte.get("mots_a_corriger", {}).items():
        cands = [norm(m) for m in mauvais] + [norm(bon)]
        if n in cands or difflib.SequenceMatcher(None, n, norm(bon)).ratio() >= 0.7:
            return bon + fin
    return texte

def grouper(mots, max_mots=4, max_car=22):
    groupes, cur = [], []
    def fermer():
        if cur:
            groupes.append({"debut": mots[cur[0]]["debut"], "fin": mots[cur[-1]]["fin"], "mots": list(cur),
                            "mode": "fort" if any(mots[i]["cle"] for i in cur) else "normal"})
            cur.clear()
    for i, m in enumerate(mots):
        if cur:
            prev = mots[cur[-1]]
            long = sum(len(mots[k]["texte"]) + 1 for k in cur) + len(m["texte"])
            if (m["debut"] - prev["fin"] > 0.35 or len(cur) >= max_mots or long > max_car
                    or re.search(r"[.!?…]$", prev["texte"])):
                fermer()
        cur.append(i)
        if m["cle"]: fermer()          # un mot-cle termine son groupe (mise en page en escalier)
    fermer()
    return groupes

# ----------------------------------------------------------------------------- texte deja affiche en gros
SYMBOLES = {"€": " euros ", "×": " fois ", "&": " et ", "%": " pour cent "}
def _jetons(x):
    for k, v in SYMBOLES.items(): x = x.replace(k, v)
    return [norm(w) for w in re.split(r"[\s\u00a0]+", x) if norm(w)]

def textes_affiches(e):
    """Expressions ecrites en gros par un effet (listes de mots normalises)."""
    T = []
    ty = e["type"]
    if ty == "etiquettes": T += [it.get("texte", "") for it in e.get("items", [])]
    if ty in ("titre", "tampon", "surligneur", "accroche"): T += [e.get("texte", ""), e.get("titre", "")]
    if ty == "compteur":
        v = e.get("valeur", 0); ent = f"{int(v):,}".replace(",", " ") if float(v).is_integer() else str(v)
        T += [f"{e.get('prefixe', '')}{ent}{e.get('suffixe', '')}"]
    if ty == "barres": T += [it.get("label", "") for it in e.get("items", [])]
    if ty == "jauge": T += [e.get("valeur_txt", ""), e.get("texte", "")]
    return [j for j in (_jetons(x) for x in T) if j]

def cacher_mots_affiches(mots, effets):
    """Retire des sous-titres une expression affichee en gros, seulement si elle est prononcee EN ENTIER et dans l'ordre
    pendant l'effet (evite de cacher un petit mot isole comme « a » ou « de »). masquer_mots : mots retires un par un."""
    for e in effets:
        if e.get("garder_sous_titres"): continue
        a, b = e.get("debut", 0) - 0.4, e.get("fin", e.get("debut", 0) + 1)
        idx = [i for i, m in enumerate(mots) if a <= m["debut"] <= b]
        nm = [norm(mots[i]["texte"]) for i in idx]
        for expr in textes_affiches(e):
            L = len(expr)
            for k in range(len(nm) - L + 1):
                if nm[k:k + L] == expr:
                    for i in idx[k:k + L]: mots[i]["cache"] = True
        for w in _jetons(e.get("masquer_mots", "")):
            for i, n in zip(idx, nm):
                if n == w: mots[i]["cache"] = True

# ----------------------------------------------------------------------------- sous-titres en blocs (style Marketing-rapporte)
def blocs_sous_titres(mots, st):
    """Decoupe en lignes (1 a 3 mots) puis en blocs (1 a 3 lignes, une phrase). Lignes longues : fines et petites ;
    lignes courtes : plus grandes ; ligne avec un mot cle : en gras, encore plus grande."""
    cfg = st.get("blocs", {})
    T = {"petit": cfg.get("taille_petite_px", 56), "moyen": cfg.get("taille_moyenne_px", 74), "fort": cfg.get("taille_forte_px", 92)}
    P = {"petit": cfg.get("police_fine", "Figtree Regular"), "moyen": cfg.get("police_fine", "Figtree Regular"), "fort": cfg.get("police_forte", "Figtree Bold")}
    DX = cfg.get("decalages_px", [0]) or [0]
    PETITS = {"un", "une", "le", "la", "les", "l'", "de", "des", "du", "d'", "à", "au", "aux", "en", "et", "ou", "qui", "que",
              "qu'", "pour", "sur", "par", "a", "on", "ce", "se", "son", "sa", "ses", "est", "c'est", "avec", "dans", "plus", "ça"}
    lignes, cur = [], []
    def fermer(reporter=False):
        report = []
        # ne jamais finir une ligne coupee par manque de place sur un petit mot : il passe a la ligne suivante
        while reporter and len(cur) > 1 and norm(mots[cur[-1]]["texte"]) in PETITS:
            report.insert(0, cur.pop())
        if cur: lignes.append(list(cur))
        cur.clear(); cur.extend(report)
    for i, m in enumerate(mots):
        if cur:
            prev = mots[cur[-1]]
            n_car = sum(len(mots[k]["texte"]) + 1 for k in cur) + len(m["texte"])
            if m["debut"] - prev["fin"] > 0.35 or re.search(r"[,.;:!?…]\s*»?$", prev["texte"]) or m["cle"] or prev["cle"]:
                fermer()
            elif len(cur) >= cfg.get("max_mots_ligne", 3) or n_car > cfg.get("max_car_ligne", 20):
                fermer(reporter=True)
        cur.append(i)
    fermer()
    # un mot seul en fin de phrase rejoint la ligne d'avant s'il y a la place (ex. « mois. »)
    fus = []
    for L in lignes:
        if fus and len(L) == 1 and not mots[L[0]]["cle"] and not mots[fus[-1][-1]]["cle"] \
                and mots[L[0]]["debut"] - mots[fus[-1][-1]]["fin"] < 0.35 \
                and not re.search(r"[.!?…]\s*»?$", mots[fus[-1][-1]]["texte"]) \
                and len(fus[-1]) < cfg.get("max_mots_ligne", 3) \
                and sum(len(mots[k]["texte"]) + 1 for k in fus[-1] + L) <= cfg.get("max_car_ligne", 20) + 2:
            fus[-1] = fus[-1] + L
        else:
            fus.append(L)
    lignes = fus
    blocs, b = [], []
    vie = cfg.get("vie_premiere_ligne_s", 1.0)
    for li, L in enumerate(lignes):
        if b:
            prev = mots[b[-1][-1]]
            # nouveau bloc : fin de phrase ou de proposition, pause, 3 lignes, ou premiere ligne dite depuis plus de 1 s
            # (un sous-titre ne reste pas affiche quand on est passe a autre chose)
            if (len(b) >= cfg.get("max_lignes_bloc", 2) or re.search(r"[.,;:!?…]\s*»?$", prev["texte"]) or mots[L[0]]["debut"] - prev["fin"] > 0.45
                    or mots[L[0]]["debut"] - mots[b[0][-1]]["fin"] > vie):
                blocs.append(b); b = []
        b.append(L)
    if b: blocs.append(b)
    out = []
    for B in blocs:
        ls = []
        for j, L in enumerate(B):
            txt = " ".join(mots[k]["texte"] for k in L)
            role = "fort" if any(mots[k]["cle"] for k in L) else ("moyen" if len(txt) <= 11 else "petit")
            ls.append({"mots": L, "debut": mots[L[0]]["debut"], "taille": T[role], "police": P[role], "dx": DX[j % len(DX)], "role": role})
        if len(ls) >= 2 and all(l["role"] == "petit" for l in ls):     # au moins une ligne mise en valeur par bloc
            ls[-1]["taille"], ls[-1]["role"] = T["moyen"], "moyen"
        out.append({"debut": ls[0]["debut"], "fin": mots[B[-1][-1]]["fin"], "lignes": ls})
    return out

# ----------------------------------------------------------------------------- sons par animation
def sons_des_effets(effets, v2=False):
    S = []
    add = lambda f, t, v: S.append({"fichier": f"sfx/{f}.wav", "debut": round(max(0, t), 3),
                                    "volume": VOLUMES_V2.get(f, v) if v2 else v})
    for e in effets:
        ty = e["type"]
        if ty == "riser":
            if e.get("son") is not False: add("riser", e["fin"] - 1.6, 0); S[-1]["volume"] = e.get("volume_son", VOLUMES_V2["riser"])
            continue
        if ty == "son":
            add(e["fichier"], e["temps"], 0.3)
            if e.get("volume"): S[-1]["volume"] = e["volume"]
            continue
        if ty in ("flash", "secousse"): continue
        if v2 and ty in SONS_V2 and e.get("son") is not False and not isinstance(e.get("son"), str):
            n0 = len(S); son = SONS_V2[ty]
            if ty == "etiquettes":
                for i, it in enumerate(e.get("items", [])): add(son, e["debut"] + it.get("apparition", i * 0.15), 0.3)
            elif ty == "coches":
                for i, it in enumerate(e.get("items", [])): add(son, it.get("temps", e["debut"] + i * 0.5), 0.3)
            elif ty == "barres":
                for i, it in enumerate(e.get("items", [])): add(son, e["debut"] + it.get("apparition", 0.15 + i * 0.35), 0.3)
            elif ty == "compteur": add(son, e["debut"] + e.get("duree_defilement", 0.9), 0.3)
            elif ty == "jauge":
                add(son, e["debut"], 0.3); add("cloche", e["debut"] + e.get("duree_remplissage", 1.2), 0.3)
            elif ty == "tampon": add(son, e["debut"] + 0.12, 0.3)
            else: add(son, e["debut"] - (0.1 if son == "souffle" else 0), 0.3)
            if "volume_son" in e:
                for x in S[n0:]: x["volume"] = e["volume_son"]
            continue
        # "son": false -> aucun bruitage ; "son": "impact" -> seulement ce bruitage ; "volume_son" -> volume impose
        if e.get("son") is False: continue
        n0 = len(S)
        if ty == "accroche": add("montee", e["debut"], 0.22); add("tic", e["debut"] + 0.35, 0.12)
        elif ty == "titre": add("whoosh", e["debut"] - 0.12, 0.22); add("impact", e["debut"] + 0.28, 0.28)
        elif ty == "icone": add("pop", e["debut"], 0.3); add("scintillement", e["debut"] + 0.08, 0.14)
        elif ty == "compteur": add("montee", e["debut"], 0.14); add("impact", e["debut"] + e.get("duree_defilement", 0.9), 0.22)
        elif ty == "carte":
            add("whoosh", e["debut"], 0.2)
            a = e.get("animation"); t0 = e["debut"] + 0.25
            if a == "chat_ia":
                q = e.get("message", "Comment tripler mes ventes ?")
                add("pop", t0 + 0.35 + len(q) * e.get("vitesse_frappe", 0.04) + 0.15 + e.get("attente", 0.7), 0.25)
            elif a == "checklist":
                for i, _ in enumerate(e.get("items", ["a", "b", "c"])): add("tic", t0 + 0.15 + i * e.get("intervalle", 0.45) + 0.3, 0.25)
            elif a == "entonnoir":
                for i, _ in enumerate(e.get("etapes", [1, 2, 3])): add("pop", t0 + 0.12 + i * 0.18, 0.16)
            elif a == "gros_chiffre": add("impact", t0 + e.get("duree_defilement", 0.9), 0.22)
        elif ty == "zoom": add("whoosh_doux", e["debut"] - 0.05, 0.2)
        elif ty == "transition":
            if e.get("style") == "panoramique": add("whoosh", e["temps"] - 0.25, 0.25)
            else: add("scintillement", e["temps"] - 0.3, 0.12); add("whoosh_doux", e["temps"] - 0.3, 0.12)
        elif ty == "fin": add("impact", e["debut"] + 0.2, 0.18); add("scintillement", e["debut"] + 0.45, 0.12)
        elif ty == "etiquettes":
            for i, it in enumerate(e.get("items", [])):
                add("pop", e["debut"] + it.get("apparition", i * 0.15), 0.3)
                if "barre" in it: add("tic", e["debut"] + it["barre"], 0.3)
        elif ty == "badge": add("pop", e["debut"], 0.25)
        elif ty == "teinte": add("whoosh", e["debut"] - 0.1, 0.25)
        elif ty == "courbe": add("montee", e["debut"], 0.2)
        elif ty == "barres":
            for i, it in enumerate(e.get("items", [])): add("montee", e["debut"] + it.get("apparition", 0.15 + i * 0.35), 0.2)
        elif ty == "calendrier":
            for i, _ in enumerate(e.get("pages", [1])): add("pop", e["debut"] + i * e.get("intervalle", 0.6), 0.25)
        elif ty == "coches":
            for i, it in enumerate(e.get("items", [])): add("tic", it.get("temps", e["debut"] + i * 0.5), 0.3)
        if isinstance(e.get("son"), str):
            S[n0:] = [x for x in S[n0:] if x["fichier"] == f"sfx/{e['son']}.wav"]
        if "volume_son" in e:
            for x in S[n0:]: x["volume"] = e["volume_son"]
    return S

# ----------------------------------------------------------------------------- apercus a verifier
def apercus(effets):
    A = []
    for k, e in enumerate(effets):
        ty = e["type"]; d = e.get("debut", e.get("temps", 0)); f = e.get("fin", d + 0.6)
        nom = f"{k + 1:02d}-{ty}" + (f"-{e['animation']}" if ty == "carte" else "") + (f"-{e['style']}" if ty == "transition" else "")
        if ty == "accroche": pts = [d + 0.25, min(f - 0.1, d + 0.35 + len(e.get("titre", "")) * e.get("vitesse", 0.045) * 0.5), f - 0.15]
        elif ty == "transition": pts = [e["temps"] - 0.08, e["temps"]]
        elif ty == "titre": pts = [d + 0.15, d + 0.7]
        elif ty == "icone": pts = [d + 0.12, d + 0.35]
        elif ty == "compteur": pts = [d + 0.35, d + e.get("duree_defilement", 0.9) + 0.15]
        elif ty == "carte": pts = [d + 0.6, (d + f) / 2 + 0.3, f - 0.1]
        elif ty == "zoom": pts = [d + 0.15, (d + f) / 2]
        elif ty == "fin": pts = [d + 0.3, d + 1.0]
        elif ty in ("etiquettes", "coches", "barres", "courbe", "calendrier", "badge", "teinte", "jauge", "surligneur", "tampon"): pts = [d + 0.35, (d + f) / 2, f - 0.12]
        elif ty == "assombrir": pts = [d + 0.4]
        else: pts = [(d + f) / 2]
        for j, t in enumerate(pts): A.append({"nom": f"{nom}-{j + 1}", "temps": round(t, 3)})
    return A

# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("effets"); ap.add_argument("--video", action="store_true")
    ap.add_argument("--sortie"); args = ap.parse_args()
    ch = json.load(open(CHARTE)); fx = json.load(open(args.effets))
    base = os.path.dirname(os.path.abspath(args.effets))
    chemin = lambda p: p if os.path.isabs(p) else os.path.join(base, p)

    fabriquer_sfx()
    os.makedirs(os.path.join(PUBLIC, "media"), exist_ok=True)
    src = chemin(fx["video"]); nomv = "media/" + os.path.basename(src)
    shutil.copy(src, os.path.join(PUBLIC, nomv))
    pr = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-of", "json", src]))
    duree_video = float(pr["format"]["duration"])

    # transcription (Scribe) : fichier fourni, sinon on la fait avec l'outil de derush
    tr_path = chemin(fx["transcription"]) if fx.get("transcription") else None
    if tr_path and os.path.exists(tr_path):
        tr = json.load(open(tr_path))
    else:
        sys.path.insert(0, os.path.join(RACINE, "derush")); import derush
        tr = derush.scribe(src, os.path.splitext(src)[0] + "_scribe.json")
    couls = ch.get("couleurs", {})
    teinte_de = lambda c: couls.get(c, c) if c else None
    mc = fx.get("mots_cles", [])
    cles = {norm(k): v for k, v in mc.items()} if isinstance(mc, dict) else {norm(k): None for k in mc}
    inline = {norm(k): v for k, v in fx.get("mots_couleur", {}).items()}
    mots = []
    for w in tr["words"]:
        if w.get("type") != "word" or w["start"] >= fx.get("duree", 1e9): continue
        txt = corriger(w["text"].replace("«", "").replace("»", "").strip(), ch)   # guillemets de la transcription retires
        if not norm(txt):
            if mots and re.search(r"[?!.,;:…]", txt): mots[-1]["texte"] += (" " if re.search(r"[?!:;]", txt) else "") + txt.strip()
            continue
        n = norm(txt)
        m = {"texte": txt, "debut": round(w["start"], 3), "fin": round(w["end"], 3), "cle": n in cles}
        c = teinte_de(cles.get(n)) if n in cles else teinte_de(inline.get(n))
        if c: m["couleur"] = c
        mots.append(m)
    # ponctuation du script valide recopiee sur la transcription (virgules, points) : les sous-titres
    # s'arretent ainsi a la fin de chaque partie de phrase, meme si la transcription a oublie la virgule
    if fx.get("script") and os.path.exists(chemin(fx["script"])):
        brut = open(chemin(fx["script"]), encoding="utf-8").read()
        brut = re.sub(r"«\s*", "«", brut); brut = re.sub(r"\s*»", "»", brut)          # guillemets colles a leur mot
        brut = re.sub(r"[ \t]+([:;?!])", "\u00a0\\1", brut)                          # : ; ? ! colles au mot d'avant
        sc = [w for w in re.split(r"[ \t\r\n]+", brut) if norm(w)]
        sm = difflib.SequenceMatcher(None, [norm(w) for w in sc], [norm(m["texte"]) for m in mots], autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal": continue
            for k in range(i2 - i1):
                sw, m = sc[i1 + k], mots[j1 + k]
                if sw.startswith("«") and not m["texte"].startswith("«"): m["texte"] = "« " + m["texte"]
                p_ = re.search(r"[,.;:!?…]+", re.sub(r"^.*?(?=[\u00a0,.;:!?…»]*$)", "", sw))
                if p_ and not re.search(r"[,.;:!?…]", m["texte"][-3:]):
                    m["texte"] += (" " if p_.group(0)[0] in ":;!?" else "") + p_.group(0)
                if sw.endswith("»") and not m["texte"].endswith("»"): m["texte"] += " »"
    v2 = "jaune" in couls
    mpg = re.findall(r"\d+", str(ch["sous_titres"]["mode_normal"].get("mots_par_groupe", "2 a 4")))
    effets = fx["effets"]
    deplier_dynamisme(effets)
    # charte (09/12/2026) : tout est sous-titre, meme les mots affiches en gros par une animation
    if ch["sous_titres"].get("cacher_mots_animes", False): cacher_mots_affiches(mots, effets)
    mots_st = [m for m in mots if not m.get("cache")]      # mots du sous-titre (sans ceux deja affiches en gros)
    groupes = grouper(mots_st, max_mots=int(mpg[-1]) if mpg else 4)

    for e in effets:   # les animations des cartes doivent tenir dans la duree de la carte
        if e["type"] == "carte":
            dispo = e["fin"] - e["debut"] - 0.25 - 0.35
            if e.get("animation") == "chat_ia":
                q = e.get("message", "Comment tripler mes ventes ?"); v = e.get("vitesse_frappe", 0.04); att = e.get("attente", 0.7)
                besoin = 0.35 + len(q) * v + 0.15 + att + 0.9      # +0.9 s pour lire la reponse
                if besoin > dispo:
                    f = max(0.35, (dispo - 0.35 - 0.15 - 0.9) / (len(q) * v + att))
                    e["vitesse_frappe"] = round(v * f, 4); e["attente"] = round(att * f, 3)
                    print(f"  chat_ia : frappe acceleree x{1/f:.2f} pour tenir dans la carte")
            if e.get("animation") == "checklist":
                n = len(e.get("items", [1, 2, 3])); iv = e.get("intervalle", 0.45)
                if 0.15 + n * iv + 0.6 > dispo: e["intervalle"] = round(max(0.2, (dispo - 0.75) / n), 3)
    fin = next((e for e in effets if e["type"] == "fin"), None)
    duree = fx.get("duree") or duree_video
    if fin: duree = max(duree, fin["debut"] + fin.get("duree", 1.8)); fin["fin"] = duree

    # theme depuis la charte
    st = ch["sous_titres"]; om = st["ombre"]; coul = ch["couleurs"]
    rgba = f"rgba(0,0,0,{om['opacite']})"
    accent = coul.get("accent_video", coul.get("orange", "#FFFFFF"))
    theme = {"texte": coul.get("couleur_texte_video", "#FFFFFF"), "accent": accent, "noir": coul["noir"],
             "lumiere": coul.get("lumiere_video", accent if accent.upper() != "#FFFFFF" else "#FFE6CF"),
             "opaciteAutres": 1.0 if v2 else (0.72 if accent.upper() == "#FFFFFF" else 1.0),
             "jaune": couls.get("jaune", "#F8D000"), "rouge": couls.get("rouge", "#E8202A"), "rougeFonce": couls.get("rouge_fonce_teinte", "#6E0010"),
             "dispositionFort": "empile" if "EMPILE" in str(st["mode_mot_fort"].get("disposition", "")).upper() else "escalier",
             "ombre": f"{om['decalage_x_px']}px {om['decalage_y_px']}px {om['flou_px']}px {rgba}",
             "police": {"normal": st["mode_normal"].get("police", "Figtree Medium"), "titre": "Figtree ExtraBold", "black": "Figtree Black"},
             "tailles": {"normal": st["mode_normal"]["taille_px"], "petit": st["mode_mot_fort"]["petits_mots"]["taille_px"],
                         "fort": st["mode_mot_fort"]["mot_fort"]["taille_px"], "titre": ch["titres_et_chiffres"]["taille_titre_px"]},
             "ySousTitres": st["position"]["hauteur_px"]}
    polices = [{"famille": "Figtree Medium", "fichier": "polices/Figtree-Medium.ttf", "graisse": "400"},
               {"famille": "Figtree SemiBold", "fichier": "polices/Figtree-SemiBold.ttf", "graisse": "400"},
               {"famille": "Figtree Bold", "fichier": "polices/Figtree-Bold.ttf", "graisse": "400"},
               {"famille": "Figtree Regular", "fichier": "polices/Figtree-Regular.ttf", "graisse": "400"},
               {"famille": "Figtree ExtraBold", "fichier": "polices/Figtree-ExtraBold.ttf", "graisse": "400"},
               {"famille": "Figtree Black", "fichier": "polices/Figtree-Black.ttf", "graisse": "400"}]

    # musique facultative : 20 dB sous la voix pendant la parole, remonte un peu dans les silences
    musique = None
    if fx.get("musique"):
        mp = os.path.join(PUBLIC, "media", "musique.wav")
        if fx["musique"] == "test": fabriquer_musique_test(duree + 1, mp)
        else: run(["ffmpeg", "-v", "error", "-y", "-i", chemin(fx["musique"]), "-ac", "2", "-ar", "48000", mp])
        voix, mus = lufs(src), lufs(mp)
        sous = abs(ch.get("son", {}).get("musique", {}).get("niveau_sous_la_voix_db", -20))
        g_parole = (voix - sous) - mus
        g_pause = g_parole + fx.get("musique_remontee_db", 6)
        n = int(math.ceil(duree * FPS)) + 1
        parle = np.zeros(n)
        for m in mots:
            parle[max(0, int((m["debut"] - 0.15) * FPS)): int((m["fin"] + 0.25) * FPS) + 1] = 1
        cible = np.where(parle > 0, g_parole, g_pause)
        lisse = np.copy(cible)
        for i in range(1, n):  # rampe max 2 dB / image (descente rapide, remontee douce)
            d = cible[i] - lisse[i - 1]
            lisse[i] = lisse[i - 1] + (max(d, -3.0) if d < 0 else min(d, 0.6))
        vol = 10 ** (lisse / 20)
        if fin: vol[int(fin["debut"] * FPS):] *= np.linspace(1, 0, n - int(fin["debut"] * FPS)) ** 2
        else:   # fondu de la musique sur la derniere seconde
            k = int(1.0 * FPS); vol[-k:] *= np.linspace(1, 0, k) ** 2
        musique = {"fichier": "media/musique.wav", "volumes": [round(float(v), 5) for v in vol],
                   "info": {"voix_lufs": voix, "musique_lufs": mus, "gain_parole_db": round(g_parole, 1)}}

    props = {"fps": FPS, "duree": round(duree, 3), "largeur": 1080, "hauteur": 1920, "video": nomv, "dureeVideo": duree_video,
             "theme": theme, "polices": polices, "mots": mots_st, "groupes": groupes,
             "blocs": blocs_sous_titres(mots_st, st) if st.get("style") == "blocs" else None, "effets": effets,
             "coupes": fx.get("coupes", []), "chapitres": fx.get("chapitres", []), "sons": sons_des_effets(effets, v2),
             "cadrages": fx.get("cadrages"), "teteY": fx.get("haut_de_tete_px"), "margeTete": fx.get("marge_tete_px", 80),
             "musique": musique, "apercus": apercus(effets),
             "ambiance": {"grain": fx.get("grain", 0.07), "vignette": fx.get("vignette", 0.35),
                          "etalonnage": fx.get("etalonnage", "contrast(1.07) saturate(0.9) brightness(1.02) sepia(0.06)")}}
    travail = os.path.join(base, "rendu"); os.makedirs(travail, exist_ok=True)
    pp = os.path.join(travail, "props.json"); json.dump(props, open(pp, "w"), ensure_ascii=False)

    if not args.video:
        out = os.path.join(travail, "apercus")
        shutil.rmtree(out, ignore_errors=True)
        lancer(["node", os.path.join(ICI, "rendu.mjs"), pp, "images", out])
        print(f"\nImages d'apercu : {out}  ({len(props['apercus'])} images) -> a verifier avant le rendu complet")
        return
    brut = os.path.join(travail, "video_brute.mp4")
    lancer(["node", os.path.join(ICI, "rendu.mjs"), pp, "video", brut])
    sortie = args.sortie or os.path.join(base, "video_finale.mp4")
    # volume final : -14 LUFS (2 passes), pic -1 dBTP
    m = run(["ffmpeg", "-v", "info", "-i", brut, "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"])
    j = json.loads(m[m.rfind("{"): m.rfind("}") + 1])
    run(["ffmpeg", "-v", "error", "-y", "-i", brut, "-c:v", "copy", "-af",
         f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
         f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", sortie])
    print(f"\nVideo finale : {sortie}  (volume mesure : {lufs(sortie):.1f} LUFS)")

def lancer(cmd):
    p = subprocess.run(cmd, cwd=ICI, text=True, capture_output=True)
    print(p.stdout[-4000:])
    if p.returncode:
        err = p.stderr[-4000:]
        if "Target closed" in err or "icudtl.dat" in err:
            print("\n!!! Le navigateur de rendu a plante au demarrage (Target closed / icudtl.dat).\n"
                  "    Relancer avec MODE_CHROME=chrome-for-testing, et si cela echoue encore,\n"
                  "    le rendu doit etre lance en dehors de l'environnement isole (autorisation requise).")
        raise SystemExit(err)

if __name__ == "__main__":
    main()
