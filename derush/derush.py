#!/usr/bin/env python3
"""
DERUSH AUTOMATIQUE - videos face camera (LOCALISY)

Usage :
    python3 derush.py VIDEO SCRIPT.txt [-o sortie.mp4] [--charte ma-charte.json]

Etapes :
 1. Transcription ElevenLabs Scribe (scribe_v1, mot par mot, hesitations gardees)
 2. Alignement mot a mot avec le script prevu. Mot en trop = reprise a couper.
    Phrase repetee -> on garde la DERNIERE prise.
 3. Seuil de silence calibre sur le fichier lui-meme ; chaque coupe tombe dans un silence.
 4. Aucun mot du script n'est coupe (meme prononce doucement). Coupes calees sur les images.
 5. Verifications : niveau sonore a chaque raccord, synchro image, retranscription de la
    video coupee + comparaison mot a mot. Correction automatique si un mot manque.
"""
import argparse, json, os, re, subprocess, sys, unicodedata, difflib, math
import numpy as np
import requests

API = "https://api.elevenlabs.io/v1"
# La cle est injectee par le proxy reseau de l'environnement ; en local, mettre ELEVENLABS_API_KEY.
KEY = os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")
SR = 48000          # frequence audio de travail
HOP = 0.005         # pas de l'enveloppe sonore (5 ms)
WIN = 0.020         # fenetre RMS (20 ms)

# --------------------------------------------------------------------------- outils
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(" ".join(cmd[:4]) + "...\n" + r.stderr[-2000:])
    return r.stdout

def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["r_frame_rate"].split("/"))
    return {"fps": num / den, "fps_txt": v["r_frame_rate"], "duree": float(j["format"]["duration"]),
            "v_duree": float(v.get("duration", j["format"]["duration"])),
            "a_duree": float(a.get("duration", 0)) if a else 0.0, "w": v["width"], "h": v["height"]}

def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)

def envelope_db(x):
    hop, win = int(HOP * SR), int(WIN * SR)
    n = max(1, (len(x) - win) // hop + 1)
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    idx = np.clip(idx, 0, len(x) - 1)
    rms = np.sqrt(np.mean(x[idx] ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-10)        # valeur k = fenetre centree sur k*HOP + WIN/2

def env_at(env, t):
    k = int(round((t - WIN / 2) / HOP)); return env[min(max(k, 0), len(env) - 1)]

def level_db(x, t0, t1):
    a, b = max(0, int(t0 * SR)), min(len(x), int(t1 * SR))
    if b <= a: return -120.0
    return float(20 * np.log10(np.sqrt(np.mean(x[a:b] ** 2) + 1e-12)))

# --------------------------------------------------------------------------- 1. Scribe
def scribe(media, cache_json):
    if cache_json and os.path.exists(cache_json):
        return json.load(open(cache_json))
    wav = cache_json.replace(".json", ".wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", media, "-vn", "-ac", "1", "-ar", "16000", wav])
    with open(wav, "rb") as f:
        r = requests.post(f"{API}/speech-to-text", headers={"xi-api-key": KEY},
                          data={"model_id": "scribe_v1", "timestamps_granularity": "word",
                                "tag_audio_events": "true", "language_code": "fr", "diarize": "false"},
                          files={"file": (os.path.basename(wav), f, "audio/wav")}, timeout=600)
    os.remove(wav)
    if r.status_code != 200:
        raise RuntimeError(f"Scribe a refuse la demande (HTTP {r.status_code}) : {r.text[:300]}")
    data = r.json()
    json.dump(data, open(cache_json, "w"), ensure_ascii=False, indent=1)
    return data

# --------------------------------------------------------------------------- normalisation
HESITATIONS = {"euh", "heu", "hum", "hmm", "mmh", "bah", "ben", "eh", "ah", "oh", "uh", "um", "hein"}
def norm(w, corrections):
    w = unicodedata.normalize("NFC", w).replace("’", "'").lower()
    w = re.sub(r"[^\w'\-]", "", w).strip("-'")
    return corrections.get(w, w)

def tokens_script(text, corrections):
    out = []
    for raw in re.split(r"\s+", text.strip()):
        n = norm(raw, corrections)
        if n: out.append(n)
    return out

def similarity(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()

def same(a, b):
    return a == b or similarity(a, b) >= 0.8

def sub_cost_of(a, b):
    """Cout d'association d'un mot du script (a) avec un mot entendu (b).
    0 = meme mot ; 0.5 = mot proche (erreur de transcription, ex. Localazy/Localisy) ;
    1.2 = mot different ; une hesitation (euh...) ne peut JAMAIS remplacer un mot du script."""
    if same(a, b): return 0.0
    if (b in HESITATIONS) != (a in HESITATIONS): return 99.0
    return 0.5 if similarity(a, b) >= 0.6 else 1.2

# --------------------------------------------------------------------------- 2. alignement
def align(ref, hyp):
    """Needleman-Wunsch. Retour : liste d'operations (type, i_ref, j_hyp).
    Le chemin est remonte depuis la FIN en preferant les correspondances :
    en cas de phrase repetee, c'est donc la DERNIERE prise qui est associee au script."""
    n, m = len(ref), len(hyp)
    C = np.array([[sub_cost_of(r, h) for h in hyp] for r in ref]).reshape(n, m)
    D = np.zeros((n + 1, m + 1)); D[:, 0] = np.arange(n + 1); D[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i, j] = min(D[i - 1, j - 1] + C[i - 1, j - 1], D[i - 1, j] + 1, D[i, j - 1] + 1)
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            c = C[i - 1, j - 1]
            if abs(D[i, j] - (D[i - 1, j - 1] + c)) < 1e-9:
                ops.append(("ok" if c == 0 else "different", i - 1, j - 1)); i -= 1; j -= 1; continue
        if j > 0 and abs(D[i, j] - (D[i, j - 1] + 1)) < 1e-9:
            ops.append(("en_trop", None, j - 1)); j -= 1; continue
        ops.append(("manquant", i - 1, None)); i -= 1
    return ops[::-1]

# --------------------------------------------------------------------------- 3. calibration du silence
def calibrate(env, words, dur):
    t = np.arange(len(env)) * HOP + WIN / 2
    speech = np.zeros(len(env), bool)
    for w in words:
        speech |= (t >= w["start"] - 0.12) & (t <= w["end"] + 0.12)
    noise = env[~speech] if (~speech).sum() > 20 else np.sort(env)[: max(20, len(env) // 10)]
    n50, n95 = float(np.percentile(noise, 50)), float(np.percentile(noise, 95))
    peaks = []
    for w in words:
        seg = env[(t >= w["start"]) & (t <= w["end"])]
        if len(seg): peaks.append(float(seg.max()))
    sp_med, sp_min = float(np.median(peaks)), float(min(peaks))
    thr = max(n95 + 3.0, n50 + 6.0)                 # au-dessus du bruit de fond de CE fichier
    plafond = sp_min - 8.0                          # sous le mot le plus faible
    alerte = None
    if thr > plafond:
        alerte = "Le mot le plus faible est proche du bruit de fond : seuil place a mi-chemin."
        thr = (n95 + sp_min) / 2
    else:
        thr = min(thr + 0.25 * (plafond - thr), plafond)   # petite marge vers le haut, jamais au-dessus du plafond
    return {"bruit_median_db": round(n50, 1), "bruit_p95_db": round(n95, 1),
            "parole_pic_median_db": round(sp_med, 1), "mot_le_plus_faible_pic_db": round(sp_min, 1),
            "seuil_silence_db": round(thr, 1), "alerte": alerte}

def silence_runs(env, thr, t0, t1, min_len=0.03):
    """Plages de silence (enveloppe < seuil) dans [t0, t1]."""
    k0 = max(0, int(math.floor((t0 - WIN / 2) / HOP))); k1 = min(len(env) - 1, int(math.ceil((t1 - WIN / 2) / HOP)))
    runs, start = [], None
    for k in range(k0, k1 + 1):
        tk = k * HOP + WIN / 2
        if env[k] < thr:
            if start is None: start = tk
        else:
            if start is not None and tk - start >= min_len: runs.append((start, tk))
            start = None
    if start is not None:
        tk = k1 * HOP + WIN / 2
        if tk - start >= min_len: runs.append((start, tk))
    return [(max(a, t0), min(b, t1)) for a, b in runs if min(b, t1) - max(a, t0) >= min_len]

def refine(env, thr, w, prev_end, next_start):
    """Etend les bornes Scribe d'un mot tant que le son est au-dessus du seuil (syllabes douces,
    consonnes finales). Ne retrecit jamais un mot."""
    s, e = w["start"], w["end"]
    lim_s, lim_e = max(prev_end, s - 0.25), min(next_start, e + 0.35)
    while s - HOP > lim_s and env_at(env, s - HOP) >= thr: s -= HOP
    while e + HOP < lim_e and env_at(env, e + HOP) >= thr: e += HOP
    return s, e

# --------------------------------------------------------------------------- 4. decisions de coupe
def snap_in(t_want, lo, hi, fps, prefer):
    """Borne d'image (k/fps) dans [lo, hi] la plus proche de t_want. None si aucune."""
    k_lo, k_hi = math.ceil(lo * fps - 1e-6), math.floor(hi * fps + 1e-6)
    if k_lo > k_hi: return None
    k = min(max(round(t_want * fps), k_lo), k_hi)
    return k / fps

def plan_cuts(words, keep, env, thr, fps, dur, max_pause, pad, protect_extra):
    """words : mots Scribe (avec bornes affinees rs/re). keep[i] : garder le mot i ?
    Renvoie la liste des intervalles a supprimer [(a, b, raison, details)]."""
    cuts, alerts = [], []
    kept = [i for i, k in enumerate(keep) if k]
    if not kept: raise RuntimeError("Aucun mot a garder.")

    def cut_between(i_prev, i_next, removed, reason):
        # zone autorisee : apres la fin (affinee) du mot garde precedent, avant le debut du suivant
        lo = words[i_prev]["re"] if i_prev is not None else 0.0
        hi = words[i_next]["rs"] if i_next is not None else dur
        pe = pad + protect_extra.get(i_prev, 0.0) if i_prev is not None else 0.0
        ne = pad + protect_extra.get(i_next, 0.0) if i_next is not None else 0.0
        first_rm = words[removed[0]]["rs"] if removed else None
        last_rm = words[removed[-1]]["re"] if removed else None
        # --- debut de coupe : dans le silence qui suit le mot garde precedent
        if i_prev is None: a = 0.0
        else:
            zone_end = first_rm if first_rm is not None else hi
            runs = silence_runs(env, thr, lo, zone_end)
            if runs:
                r0, r1 = runs[0]
                want = min(r0 + pe, r0 + (r1 - r0) / 2)
                a = snap_in(want, r0, r1, fps, "after")
                if a is None:
                    a = snap_in(want, r0 - 0.5 / fps, r1 + 0.5 / fps, fps, "after")
                    alerts.append(f"Silence tres court apres « {words[i_prev]['text']} » ({(r1-r0)*1000:.0f} ms) : raccord au plus pres.")
            else:
                ks = np.arange(int(lo / HOP), max(int(lo / HOP) + 1, int(zone_end / HOP)))
                tmin = lo if len(ks) == 0 else ks[np.argmin([env_at(env, k * HOP) for k in ks])] * HOP
                a = round(tmin * fps) / fps
                alerts.append(f"Pas de vrai silence apres « {words[i_prev]['text']} » : coupe au point le plus calme.")
        # --- fin de coupe : dans le silence qui precede le mot garde suivant
        if i_next is None: b = dur
        else:
            zone_start = last_rm if last_rm is not None else lo
            runs = silence_runs(env, thr, max(zone_start, a if a else 0), hi)
            if runs:
                r0, r1 = runs[-1]
                want = max(r1 - ne, r0 + (r1 - r0) / 2)
                b = snap_in(want, r0, r1, fps, "before")
                if b is None:
                    b = snap_in(want, r0 - 0.5 / fps, r1 + 0.5 / fps, fps, "before")
                    alerts.append(f"Silence tres court avant « {words[i_next]['text']} » ({(r1-r0)*1000:.0f} ms) : raccord au plus pres.")
            else:
                ks = np.arange(int(zone_start / HOP), max(int(zone_start / HOP) + 1, int(hi / HOP)))
                tmin = hi if len(ks) == 0 else ks[np.argmin([env_at(env, k * HOP) for k in ks])] * HOP
                b = round(tmin * fps) / fps
                alerts.append(f"Pas de vrai silence avant « {words[i_next]['text']} » : coupe au point le plus calme.")
        if b - a >= 1.0 / fps - 1e-9:
            cuts.append({"debut": round(a, 6), "fin": round(b, 6), "raison": reason,
                         "mots_coupes": [words[k]["text"] for k in removed]})

    # debut de fichier
    cut_between(None, kept[0], [k for k in range(kept[0])], "debut (avant le premier mot)")
    for p, q in zip(kept, kept[1:]):
        removed = list(range(p + 1, q))
        if removed:
            cut_between(p, q, removed, "reprise / mot en trop")
        else:
            gap = words[q]["rs"] - words[p]["re"]
            if max_pause and gap > max_pause:
                cut_between(p, q, [], f"pause trop longue ({gap:.2f} s)")
    cut_between(kept[-1], None, list(range(kept[-1] + 1, len(words))), "fin (apres le dernier mot)")
    return cuts, alerts

def keep_segments(cuts, dur, fps):
    segs, t = [], 0.0
    for c in sorted(cuts, key=lambda c: c["debut"]):
        if c["debut"] > t + 1e-9: segs.append((t, c["debut"]))
        t = max(t, c["fin"])
    end = math.floor(dur * fps + 1e-6) / fps
    if end > t + 1e-9: segs.append((t, end))
    return segs

def src_to_out(t, cuts):
    off = 0.0
    for c in sorted(cuts, key=lambda c: c["debut"]):
        if t >= c["fin"]: off += c["fin"] - c["debut"]
        elif t > c["debut"]: return None
    return t - off

# --------------------------------------------------------------------------- rendu
def render(src, segs, out, fps_txt):
    parts, labels = [], []
    for i, (a, b) in enumerate(segs):
        d = b - a; f = min(0.004, d / 4)
        parts.append(f"[0:v]trim=start={a:.6f}:end={b:.6f},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d={f:.4f},afade=t=out:st={d - f:.6f}:d={f:.4f}[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(segs)}:v=1:a=1[v][a]"
    fcf = out + ".filtre.txt"; open(fcf, "w").write(fc)
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex_script", fcf, "-map", "[v]", "-map", "[a]",
         "-r", fps_txt, "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), out])
    os.remove(fcf)

# --------------------------------------------------------------------------- 5. verifications
def gray_frame(path, t, w=96, h=170):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t,0):.6f}", "-i", path, "-frames:v", "1",
                          "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(np.float32) if len(raw) == w * h else None

def verify_joins(src, out, x_src, x_out, cuts, thr, fps):
    res = []
    out_t = 0.0
    for c in sorted(cuts, key=lambda c: c["debut"]):
        j = src_to_out(c["fin"], cuts)
        if j is None or c["debut"] <= 1e-9 or c["fin"] >= len(x_src) / SR - 1.0 / fps:
            continue   # coupes de debut/fin de fichier : pas de raccord
        lv_out = level_db(x_out, j - 0.02, j + 0.02)
        lv_a = level_db(x_src, c["debut"] - 0.02, c["debut"])
        lv_b = level_db(x_src, c["fin"], c["fin"] + 0.02)
        # synchro image : la 1re image apres le raccord doit etre l'image source c["fin"] (decalage 0)
        fo = gray_frame(out, j + 0.5 / fps)
        best, scores = None, {}
        for off in (-2, -1, 0, 1, 2):
            fs = gray_frame(src, c["fin"] + (off + 0.5) / fps)
            if fo is not None and fs is not None:
                scores[off] = float(np.mean(np.abs(fo - fs)))
        if scores: best = min(scores, key=scores.get)
        ok_son = max(lv_out, lv_a, lv_b) < thr
        res.append({"raccord_a_s": round(j, 3), "source": f"{c['debut']:.3f}->{c['fin']:.3f}",
                    "niveau_raccord_db": round(lv_out, 1), "niveau_avant_db": round(lv_a, 1),
                    "niveau_apres_db": round(lv_b, 1), "son_ok": bool(ok_son),
                    "decalage_image": best, "image_ok": best == 0})
    return res

def compare_words(expected, got):
    ops = align(expected, got)
    missing = [i for t, i, j in ops if t == "manquant"]
    extra = [j for t, i, j in ops if t == "en_trop"]
    diff = [(i, j) for t, i, j in ops if t == "different"]
    return missing, extra, diff

# --------------------------------------------------------------------------- programme principal
def main():
    ap = argparse.ArgumentParser(description="Derush automatique face camera")
    ap.add_argument("video"); ap.add_argument("script")
    ap.add_argument("-o", "--sortie"); ap.add_argument("--charte", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ma-charte.json"))
    ap.add_argument("--pause-max", type=float, default=None, help="raccourcir les pauses plus longues (s)")
    ap.add_argument("--marge", type=float, default=0.06, help="silence garde autour de chaque mot (s)")
    args = ap.parse_args()

    video = os.path.abspath(args.video)
    base = os.path.splitext(video)[0]
    out = args.sortie or base + "_derush.mp4"
    work = base + "_derush_travail"; os.makedirs(work, exist_ok=True)

    corrections = {}
    max_pause = args.pause_max
    if os.path.exists(args.charte):
        ch = json.load(open(args.charte))
        for good, bads in ch.get("mots_a_corriger", {}).items():
            for b in bads + [good]:
                corrections[norm(b, {})] = norm(good, {})
        if max_pause is None:
            max_pause = 0.35
    log = lambda *a: print(*a, flush=True)

    info = probe(video); fps = info["fps"]
    log(f"Video : {info['w']}x{info['h']}, {info['fps_txt']} im/s, {info['duree']:.2f} s")
    x = load_audio(video); env = envelope_db(x); dur = len(x) / SR

    # 1. transcription
    log("1/5 Transcription ElevenLabs Scribe (scribe_v1)...")
    tr = scribe(video, os.path.join(work, "transcription_originale.json"))
    words = [dict(w) for w in tr["words"] if w.get("type") == "word"]
    for w in words: w["n"] = norm(w["text"], corrections)
    words = [w for w in words if w["n"]]

    # 3. calibration
    cal = calibrate(env, words, dur)
    thr = cal["seuil_silence_db"]
    log(f"3/5 Seuil de silence calibre sur ce fichier : {thr} dB "
        f"(bruit de fond {cal['bruit_median_db']} dB, mot le plus faible {cal['mot_le_plus_faible_pic_db']} dB)")
    for i, w in enumerate(words):
        pe = words[i - 1]["end"] if i else 0.0
        ns = words[i + 1]["start"] if i + 1 < len(words) else dur
        w["rs"], w["re"] = refine(env, thr, w, pe, ns)

    # 2. alignement
    script_txt = open(args.script, encoding="utf-8").read()
    ref = tokens_script(script_txt, corrections)
    hyp = [w["n"] for w in words]
    ops = align(ref, hyp)
    keep = [False] * len(words)
    for t, i, j in ops:
        if j is not None and t in ("ok", "different"): keep[j] = True
    non_dits = [ref[i] for t, i, j in ops if t == "manquant"]
    differents = [(ref[i], words[j]["text"]) for t, i, j in ops if t == "different"]
    log(f"2/5 Alignement : {sum(keep)} mots gardes, {len(words) - sum(keep)} mots en trop a couper")

    # 4 + 5. coupe, rendu, verifications (boucle de correction)
    protect_extra, history = {}, []
    for tour in range(1, 4):
        cuts, alerts = plan_cuts(words, keep, env, thr, fps, dur, max_pause, args.marge, protect_extra)
        segs = keep_segments(cuts, dur, fps)
        log(f"4/5 Tour {tour} : {len(cuts)} coupes, rendu de {len(segs)} morceaux...")
        render(video, segs, out, info["fps_txt"])

        log("5/5 Verifications...")
        xo = load_audio(out); io = probe(out)
        joins = verify_joins(video, out, x, xo, cuts, thr, fps)
        # aucun mot garde ne doit chevaucher une coupe
        overlap = [words[i]["text"] for i, k in enumerate(keep) if k and
                   any(c["debut"] < words[i]["re"] and c["fin"] > words[i]["rs"] for c in cuts)]
        tr2 = scribe(out, os.path.join(work, f"transcription_coupee_tour{tour}.json"))
        got = [norm(w["text"], corrections) for w in tr2["words"] if w.get("type") == "word"]
        got = [g for g in got if g]
        expected_idx = [i for i, k in enumerate(keep) if k]
        expected = [words[i]["n"] for i in expected_idx]
        missing, extra, diff = compare_words(expected, got)
        missing_words = [expected_idx[m] for m in missing]
        # mot absent de la retranscription : est-il vraiment coupe ? on mesure son energie dans la video coupee
        vraiment_manquants = []
        for wi in missing_words:
            w = words[wi]; a, b = src_to_out(w["rs"], cuts), src_to_out(w["re"], cuts)
            present = a is not None and b is not None and level_db(xo, a, b) > thr + 6
            if not present: vraiment_manquants.append(wi)
        # controle independant : la video coupee comparee directement au SCRIPT
        ops_s = align(ref, got)
        script_absent = [ref[i] for t, i, j in ops_s if t == "manquant"]
        script_en_trop = [got[j] for t, i, j in ops_s if t == "en_trop"]
        sync = abs(io["v_duree"] - io["a_duree"])
        attendu = sum(b - a for a, b in segs)
        rep = {"tour": tour, "coupes": cuts, "alertes": alerts, "raccords": joins,
               "mots_gardes_chevauches": overlap,
               "retranscription": {"mots_attendus": len(expected), "mots_retrouves": len(got),
                                   "manquants": [words[i]["text"] for i in missing_words],
                                   "manquants_confirmes_par_le_son": [words[i]["text"] for i in vraiment_manquants],
                                   "en_plus": [got[j] for j in extra],
                                   "orthographe_differente": [(expected[i], got[j]) for i, j in diff],
                                   "script_mots_absents": script_absent, "script_mots_en_trop": script_en_trop},
               "synchro": {"duree_video_s": round(io["v_duree"], 3), "duree_audio_s": round(io["a_duree"], 3),
                           "ecart_ms": round(sync * 1000, 1), "duree_attendue_s": round(attendu, 3)}}
        history.append(rep)
        bad_joins = [j for j in joins if not j["son_ok"]]
        if not missing_words and not bad_joins and not overlap:
            break
        # correction : on elargit la marge autour des mots manquants / des raccords bruyants
        fixed = False
        for wi in missing_words:
            for nb in (wi - 1, wi, wi + 1):
                if 0 <= nb < len(words) and keep[nb]:
                    protect_extra[nb] = protect_extra.get(nb, 0) + 0.08; fixed = True
        for j in bad_joins:
            log(f"   raccord bruyant a {j['raccord_a_s']} s -> marge elargie")
            for i, k in enumerate(keep):
                if k and abs(words[i]["re"] - float(j["source"].split("->")[0])) < 0.4:
                    protect_extra[i] = protect_extra.get(i, 0) + 0.04; fixed = True
        if not fixed:
            break
        log(f"   Correction necessaire -> nouveau tour")

    final = history[-1]
    rapport = {"video": video, "sortie": out, "fps": info["fps_txt"], "duree_originale_s": round(info["duree"], 3),
               "duree_finale_s": final["synchro"]["duree_video_s"], "calibration": cal,
               "script_mots": len(ref), "mots_du_script_non_dits": non_dits,
               "mots_dits_differemment": differents,
               "transcription_originale": [{"mot": w["text"], "debut": w["start"], "fin": w["end"],
                                            "garde": keep[i]} for i, w in enumerate(words)],
               "tours": history}
    json.dump(rapport, open(os.path.join(work, "rapport.json"), "w"), ensure_ascii=False, indent=1)
    write_md(rapport, os.path.join(work, "rapport.md"))
    ok = (not final["retranscription"]["manquants_confirmes_par_le_son"] and
          all(j["son_ok"] and j["image_ok"] for j in final["raccords"]) and
          not final["mots_gardes_chevauches"] and final["synchro"]["ecart_ms"] <= 1000 / fps and
          not final["retranscription"]["script_mots_absents"] and
          not any(w in HESITATIONS for w in final["retranscription"]["script_mots_en_trop"]))
    log(("\nRESULTAT : TOUT EST BON" if ok else "\nRESULTAT : A VERIFIER (voir rapport)") +
        f"\nVideo : {out}\nRapport : {os.path.join(work, 'rapport.md')}")
    return 0 if ok else 1

def write_md(r, path):
    f = r["tours"][-1]; c = r["calibration"]
    L = [f"# Rapport de dérush", "",
         f"- Vidéo : `{os.path.basename(r['video'])}` → `{os.path.basename(r['sortie'])}`",
         f"- Durée : {r['duree_originale_s']} s → {r['duree_finale_s']} s ({r['fps']} images/s)",
         f"- Tours de correction : {len(r['tours'])}", "",
         "## Seuil de silence (calibré sur ce fichier)",
         f"- Bruit de fond : {c['bruit_median_db']} dB (95 % sous {c['bruit_p95_db']} dB)",
         f"- Mot le plus faible : pic à {c['mot_le_plus_faible_pic_db']} dB · parole typique : {c['parole_pic_median_db']} dB",
         f"- **Seuil retenu : {c['seuil_silence_db']} dB**" + (f" ⚠️ {c['alerte']}" if c["alerte"] else ""), "",
         "## Coupes", "| # | De → à (s) | Raison | Mots retirés |", "|---|---|---|---|"]
    for i, k in enumerate(f["coupes"], 1):
        L.append(f"| {i} | {k['debut']:.3f} → {k['fin']:.3f} | {k['raison']} | {' '.join(k['mots_coupes']) or '(silence)'} |")
    L += ["", "## Vérification 1 : son à chaque raccord", "| Raccord (s) | Niveau au raccord | Avant | Après | Son | Image calée |", "|---|---|---|---|---|---|"]
    for j in f["raccords"]:
        L.append(f"| {j['raccord_a_s']} | {j['niveau_raccord_db']} dB | {j['niveau_avant_db']} dB | {j['niveau_apres_db']} dB | "
                 f"{'✅' if j['son_ok'] else '❌'} | {'✅' if j['image_ok'] else '❌ décalage ' + str(j['decalage_image'])} |")
    t = f["retranscription"]
    L += ["", "## Vérification 2 : retranscription de la vidéo coupée",
          f"- Mots attendus : {t['mots_attendus']} · retrouvés : {t['mots_retrouves']}",
          f"- Mots manquants : {', '.join(t['manquants']) or 'aucun ✅'}",
          f"- Manquants confirmés par la mesure du son : {', '.join(t['manquants_confirmes_par_le_son']) or 'aucun ✅'}",
          f"- Mots en plus : {', '.join(t['en_plus']) or 'aucun'}",
          f"- Simples différences d'écriture : {', '.join(f'{a}/{b}' for a, b in t['orthographe_differente']) or 'aucune'}",
          f"- Mots gardés touchés par une coupe : {', '.join(f['mots_gardes_chevauches']) or 'aucun ✅'}", "",
          "## Vérification 3 : vidéo coupée comparée directement au script",
          f"- Mots du script absents : {', '.join(t['script_mots_absents']) or 'aucun ✅'}",
          f"- Mots hors script restés dans la vidéo : {', '.join(t['script_mots_en_trop']) or 'aucun ✅'}", "",
          "## Vérification 4 : synchronisation",
          f"- Durée image {f['synchro']['duree_video_s']} s · durée son {f['synchro']['duree_audio_s']} s · écart {f['synchro']['ecart_ms']} ms", ""]
    if r["mots_du_script_non_dits"]:
        L.append(f"⚠️ Mots du script jamais prononcés : {', '.join(r['mots_du_script_non_dits'])}")
    if f["alertes"]:
        L += ["## Alertes"] + [f"- {a}" for a in f["alertes"]]
    open(path, "w").write("\n".join(L) + "\n")

if __name__ == "__main__":
    sys.exit(main())
