#!/usr/bin/env python3
"""Fabrique une courte video 'face camera' de test, avec des rates volontaires."""
import os, subprocess, numpy as np, requests

D = os.path.dirname(os.path.abspath(__file__)); os.makedirs(f"{D}/clips", exist_ok=True)
KEY = os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")
VOICE = "XrExE9yKIg1WjnnlVkGX"   # voix "Matilda" (premade)
SR = 48000

# (texte prononce, gain en dB, silence apres en s)
PRISE = [
    ("Bonjour et bienvenue chez Localisy.", 0, 0.65),
    ("Aujourd'hui, je vais vous montrer comment on a", 0, 0.75),          # rate -> reprise
    ("Euh...", 0, 0.55),                                                  # hesitation
    ("Aujourd'hui, je vais vous montrer comment on a triplé les ventes d'un client en trois mois.", 0, 0.85),
    ("Tout commence par une stratégie", 0, 0.10),
    ("vraiment", -20, 0.10),                                              # mot dit TRES doucement
    ("simple.", 0, 0.90),
    ("Et le résultat est", 0, 0.70),                                      # faux depart
    ("Et le résultat est impressionnant.", 0, 0.70),
]
SCRIPT = ("Bonjour et bienvenue chez LOCALISY. Aujourd'hui, je vais vous montrer comment on a triplé "
          "les ventes d'un client en trois mois. Tout commence par une stratégie vraiment simple. "
          "Et le résultat est impressionnant.")

def tts(text, path):
    if os.path.exists(path): return
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
                      headers={"xi-api-key": KEY, "Content-Type": "application/json"},
                      json={"text": text, "model_id": "eleven_multilingual_v2",
                            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}, timeout=120)
    r.raise_for_status(); open(path, "wb").write(r.content)

def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy()
    nz = np.where(np.abs(x) > 0.003)[0]                      # retire les blancs du TTS
    return x[max(0, nz[0] - 480): nz[-1] + 960] if len(nz) else x

audio = [np.zeros(int(0.6 * SR), np.float32)]
for k, (txt, gain, pause) in enumerate(PRISE):
    p = f"{D}/clips/{k:02d}.mp3"; tts(txt, p)
    audio += [load(p) * (10 ** (gain / 20)), np.zeros(int(pause * SR), np.float32)]
x = np.concatenate(audio)
x = x / np.max(np.abs(x)) * 0.5
rng = np.random.default_rng(1)
noise = np.cumsum(rng.standard_normal(len(x))).astype(np.float32); noise -= np.convolve(noise, np.ones(480) / 480, "same")
x += noise / np.std(noise) * 10 ** (-56 / 20)                # bruit de fond ~ -56 dBFS
x.astype(np.float32).tofile(f"{D}/voix.f32")
dur = len(x) / SR

font = os.path.join(D, "..", "..", "polices", "Figtree-Bold.ttf")
vf = (f"drawtext=fontfile={font}:text='VIDEO DE TEST':x=(w-tw)/2:y=200:fontsize=56:fontcolor=white,"
      f"drawtext=fontfile={font}:text='image %{{frame_num}}':x=(w-tw)/2:y=(h-th)/2:fontsize=110:fontcolor=white,"
      f"drawtext=fontfile={font}:text='%{{pts\\:hms}}':x=(w-tw)/2:y=h/2+120:fontsize=60:fontcolor=0xBBBBBB")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x202024:s=720x1280:r=25:d={dur:.3f}",
                "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", f"{D}/voix.f32", "-vf", vf,
                "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                "-shortest", f"{D}/video_test.mp4"], check=True)
os.remove(f"{D}/voix.f32")
open(f"{D}/script.txt", "w", encoding="utf-8").write(SCRIPT + "\n")
print(f"OK video_test.mp4 ({dur:.1f} s) + script.txt")
