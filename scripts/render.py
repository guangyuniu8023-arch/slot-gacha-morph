#!/usr/bin/env python3
"""
Morph Trigger Studio — 4-Engine 1080x1920 60fps Viral AI Transformation Compositor
==================================================================================
Shares one proven viral kernel (identity-locked subject + intuitive visual trigger
+ high-contrast controlled transformation), delivered via 4 visually & interactively
DISTINCT 60fps engines:

  1. item-card-tryon        : Real visual product/wig/outfit cards fly onto the subject & fuse
  2. swatch-wipe-look       : Pantone color-swatch ribbon sweeps across frame (live split-screen wipe)
  3. slot-gacha-morph       : Arcade neon slot-machine reel spins, decelerates, locks + SSR gold burst
  4. casting-grid-spotlight : 2x3 cinema casting monitor wall — develops B&W -> full-screen hero zoom -> all-6 finale

Supports seamless mixing of AI-edited images and AI-generated video clips (I2V / FLF)
with automatic bounded alignment, procedural per-engine audio/SFX synthesis, and QA export.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

W, H = 1080, 1920


# =============================================================================
# Shared Utilities: FFmpeg, Fonts, Alignment, Video Clips, Math
# =============================================================================

def find_ffmpeg() -> Optional[str]:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass

    here = Path(__file__).resolve()
    roots = [here.parent, Path.cwd()] + list(here.parents)[:5]
    seen = set()
    for root in roots:
        if root in seen or not root.exists():
            continue
        seen.add(root)
        for pat in (
            str(root / ".venv*" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries" / "ffmpeg*"),
            str(root / ".venv*" / "lib" / "python*" / "site-packages" / "imageio_ffmpeg" / "binaries" / "ffmpeg*"),
        ):
            for m in sorted(glob.glob(pat)):
                if os.path.isfile(m):
                    return m
    return None


def find_cjk_font(custom_font: Optional[str] = None) -> Optional[str]:
    candidates: List[str] = []
    if custom_font:
        candidates.append(custom_font)
    win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    candidates.extend([
        str(win_fonts / "msyhbd.ttc"),
        str(win_fonts / "NotoSansSC-VF.ttf"),
        str(win_fonts / "Dengb.ttf"),
        str(win_fonts / "simhei.ttf"),
        str(win_fonts / "msyh.ttc"),
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ])
    for p in candidates:
        if p and os.path.isfile(p):
            return p
    return None


def load_font(font_path: Optional[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path:
        try:
            f = ImageFont.truetype(font_path, size=size)
            if hasattr(f, "set_variation_by_name"):
                for name in ("Bold", "SemiBold", "Heavy"):
                    try:
                        f.set_variation_by_name(name)
                        break
                    except Exception:
                        pass
            return f
        except Exception:
            pass
    return ImageFont.load_default()


def resolve_path(manifest_dir: Path, raw_path: str) -> str:
    p = Path(raw_path)
    if p.is_absolute():
        return str(p)
    cand = (manifest_dir / p).resolve()
    return str(cand) if cand.exists() else str(p.resolve())


def load_rgb(path: str) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    return np.asarray(im, dtype=np.uint8)


def fit_cover(img: np.ndarray, tw: int, th: int) -> np.ndarray:
    h, w = img.shape[:2]
    if w == tw and h == th:
        return img.copy()
    scale = max(tw / w, th / h)
    nw = max(tw, int(round(w * scale)))
    nh = max(th, int(round(h * scale)))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LANCZOS4
    resized = cv2.resize(img, (nw, nh), interpolation=interp)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return resized[y0 : y0 + th, x0 : x0 + tw].copy()


def safe_align(base_rgb: np.ndarray, var_rgb: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float]]:
    h, w = base_rgb.shape[:2]
    y1, y2 = int(h * 0.12), int(h * 0.88)
    x1, x2 = int(w * 0.12), int(w * 0.88)
    gb = cv2.cvtColor(base_rgb[y1:y2, x1:x2], cv2.COLOR_RGB2GRAY).astype(np.float32)
    gv = cv2.cvtColor(var_rgb[y1:y2, x1:x2], cv2.COLOR_RGB2GRAY).astype(np.float32)
    eb = cv2.magnitude(cv2.Sobel(gb, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(gb, cv2.CV_32F, 0, 1, ksize=3))
    ev = cv2.magnitude(cv2.Sobel(gv, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(gv, cv2.CV_32F, 0, 1, ksize=3))
    win = cv2.createHanningWindow((eb.shape[1], eb.shape[0]), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(ev * win, eb * win)
    if abs(dx) > w * 0.045 or abs(dy) > h * 0.045 or math.hypot(dx, dy) < 1.2 or resp < 0.08:
        return var_rgb, (0.0, 0.0)

    def ncc(a: np.ndarray, b: np.ndarray) -> float:
        am, bm = a - a.mean(), b - b.mean()
        return float(np.sum(am * bm) / (np.linalg.norm(am) * np.linalg.norm(bm) + 1e-6))

    s0 = ncc(eb, ev)
    M = np.array([[1.0, 0.0, dx], [0.0, 1.0, dy]], dtype=np.float32)
    shifted = cv2.warpAffine(var_rgb, M, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    gs = cv2.cvtColor(shifted[y1:y2, x1:x2], cv2.COLOR_RGB2GRAY).astype(np.float32)
    es = cv2.magnitude(cv2.Sobel(gs, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(gs, cv2.CV_32F, 0, 1, ksize=3))
    s1 = ncc(eb, es)
    if s1 > s0 + 0.015 and s1 > 0.25:
        return shifted, (float(dx), float(dy))
    return var_rgb, (0.0, 0.0)


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    s = hex_str.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return (220, 220, 220)
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2.0


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_out_quart(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 4


def ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def make_rounded_mask(w: int, h: int, radius: int) -> np.ndarray:
    if radius <= 0:
        return np.ones((h, w), dtype=np.float32)
    sc = 2
    im = Image.new("L", (w * sc, h * sc), 0)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * sc - 1, h * sc - 1], radius=radius * sc, fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0


def alpha_blit(
    dst: np.ndarray,
    sprite_rgba: np.ndarray,
    cx: float,
    cy: float,
    scale: float = 1.0,
    angle_deg: float = 0.0,
    opacity: float = 1.0,
) -> None:
    if opacity <= 0.005 or scale <= 0.02:
        return
    sp = sprite_rgba
    sh, sw = sp.shape[:2]
    if abs(scale - 1.0) > 0.004 or abs(angle_deg) > 0.15:
        pil_sp = Image.fromarray(sp, mode="RGBA")
        if abs(scale - 1.0) > 0.004:
            pil_sp = pil_sp.resize((max(2, int(round(sw * scale))), max(2, int(round(sh * scale)))), Image.BILINEAR)
        if abs(angle_deg) > 0.15:
            pil_sp = pil_sp.rotate(-angle_deg, resample=Image.BICUBIC, expand=True)
        sp = np.asarray(pil_sp, dtype=np.uint8)
        sh, sw = sp.shape[:2]
    dh, dw = dst.shape[:2]
    x0 = int(round(cx - sw / 2.0))
    y0 = int(round(cy - sh / 2.0))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(dw, x0 + sw), min(dh, y0 + sh)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    patch = sp[sy0 : sy0 + (dy1 - dy0), sx0 : sx0 + (dx1 - dx0)]
    a = (patch[:, :, 3:4].astype(np.float32) / 255.0) * float(opacity)
    fg = patch[:, :, :3].astype(np.float32)
    bg = dst[dy0:dy1, dx0:dx1].astype(np.float32)
    dst[dy0:dy1, dx0:dx1] = np.clip(fg * a + bg * (1.0 - a), 0, 255).astype(np.uint8)


def paste_rounded_rgb(dst: np.ndarray, img_rgb: np.ndarray, x: int, y: int, mask_f32: np.ndarray) -> None:
    ih, iw = img_rgb.shape[:2]
    dh, dw = dst.shape[:2]
    dx0, dy0 = max(0, x), max(0, y)
    dx1, dy1 = min(dw, x + iw), min(dh, y + ih)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sx0, sy0 = dx0 - x, dy0 - y
    sx1, sy1 = sx0 + (dx1 - dx0), sy0 + (dy1 - dy0)
    m = mask_f32[sy0:sy1, sx0:sx1, None]
    fg = img_rgb[sy0:sy1, sx0:sx1].astype(np.float32)
    bg = dst[dy0:dy1, dx0:dx1].astype(np.float32)
    dst[dy0:dy1, dx0:dx1] = np.clip(fg * m + bg * (1.0 - m), 0, 255).astype(np.uint8)


def zoom_crop(rgb: np.ndarray, zoom: float) -> np.ndarray:
    if zoom <= 1.0008:
        return rgb
    h, w = rgb.shape[:2]
    zw = max(w, int(round(w * zoom)))
    zh = max(h, int(round(h * zoom)))
    z = cv2.resize(rgb, (zw, zh), interpolation=cv2.INTER_LINEAR)
    ox = (zw - w) // 2
    oy = (zh - h) // 2
    return z[oy : oy + h, ox : ox + w]


def render_badge_rgba(
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    bg_rgba: Tuple[int, int, int, int],
    text_rgba: Tuple[int, int, int, int],
    border_rgba: Optional[Tuple[int, int, int, int]] = None,
    pad_x: int = 24,
    pad_y: int = 12,
    radius: int = 16,
    border_w: int = 2,
) -> np.ndarray:
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    bb = d0.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = int(tw + pad_x * 2), int(th + pad_y * 2)
    m = 16
    cv = Image.new("RGBA", (pw + m * 2, ph + m * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([m, m + 4, m + pw, m + ph + 4], radius=radius, fill=(0, 0, 0, 115))
    cv = Image.alpha_composite(cv, sh.filter(ImageFilter.GaussianBlur(6)))
    dr = ImageDraw.Draw(cv)
    dr.rounded_rectangle([m, m, m + pw, m + ph], radius=radius, fill=bg_rgba, outline=border_rgba, width=border_w if border_rgba else 0)
    dr.text((m + (pw - tw) / 2.0 - bb[0], m + (ph - th) / 2.0 - bb[1] - 1), text, font=font, fill=text_rgba)
    return np.asarray(cv, dtype=np.uint8)


class VideoClip:
    def __init__(self, path: str, tw: int, th: int):
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open video clip: {path}")
        self.fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if self.fps < 1.0 or self.fps > 240.0:
            self.fps = 30.0
        self.frames: List[np.ndarray] = []
        while True:
            ok, bgr = cap.read()
            if not ok:
                break
            self.frames.append(fit_cover(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), tw, th))
        cap.release()
        if not self.frames:
            raise RuntimeError(f"Empty video clip: {path}")
        self.duration = len(self.frames) / self.fps

    def at(self, local_t: float, loop: bool = False) -> np.ndarray:
        if local_t <= 0.0:
            return self.frames[0]
        idx = int(round(local_t * self.fps))
        if loop:
            return self.frames[idx % len(self.frames)]
        return self.frames[min(idx, len(self.frames) - 1)]


# =============================================================================
# Procedural Per-Engine Audio & Tactile SFX Synthesizer (Pure NumPy)
# =============================================================================

def _mix(buf: np.ndarray, start: int, sig: np.ndarray) -> None:
    if start >= buf.shape[0] or sig.shape[0] == 0:
        return
    if start < 0:
        sig = sig[-start:]
        start = 0
    end = min(buf.shape[0], start + sig.shape[0])
    n = end - start
    if n > 0:
        buf[start:end] += sig[:n]


def _sfx_whoosh(sr: int, rng: np.random.Generator, dur: float = 0.42, amp: float = 0.20, pitch_lo: float = 340.0, pitch_hi: float = 1350.0) -> np.ndarray:
    n = int(sr * dur)
    t = np.arange(n) / sr
    u = t / max(dur, 1e-6)
    sm = np.convolve(rng.standard_normal(n), np.ones(9) / 9.0, mode="same")
    car = np.sin(2.0 * np.pi * np.cumsum(pitch_lo + (pitch_hi - pitch_lo) * (u ** 1.7)) / sr)
    env = np.sin(u * math.pi) ** 1.4
    m = (sm * 0.45 + sm * car * 0.75) * env * amp
    return np.column_stack([m * 0.94, m * 1.06])


def _sfx_snap(sr: int, idx: int, is_finale: bool = False, amp: float = 0.48) -> np.ndarray:
    dur = 0.62 if is_finale else 0.32
    t = np.arange(int(sr * dur)) / sr
    pop = np.sin(2.0 * np.pi * np.cumsum(105.0 + 280.0 * np.exp(-t * 50.0)) / sr) * np.exp(-t * 32.0) * 0.75
    notes = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    fc = notes[idx % len(notes)]
    chime = (np.sin(2.0 * np.pi * fc * t) * 0.42 + np.sin(3.0 * np.pi * fc * t) * 0.16) * np.exp(-t * (5.5 if is_finale else 11.0))
    m = (pop + chime) * amp
    return np.column_stack([m, m])


def _sfx_tick(sr: int, pitch: float = 1150.0, amp: float = 0.30) -> np.ndarray:
    """Crisp mechanical slot-machine ratchet click."""
    n = int(sr * 0.026)
    t = np.arange(n) / sr
    sig = (np.sin(2.0 * np.pi * pitch * t) + 0.5 * np.sin(2.0 * np.pi * pitch * 2.3 * t)) * np.exp(-t * 165.0) * amp
    return np.column_stack([sig, sig])


def _sfx_ding_ssr(sr: int, is_ssr: bool = False, amp: float = 0.54) -> np.ndarray:
    dur = 1.25 if is_ssr else 0.48
    t = np.arange(int(sr * dur)) / sr
    if not is_ssr:
        m = (np.sin(2.0 * np.pi * 1046.5 * t) * 0.55 + np.sin(2.0 * np.pi * 1568.0 * t) * 0.32) * np.exp(-t * 8.5) * amp
        return np.column_stack([m, m])
    # Blazing SSR golden bell arpeggio + deep sub drop
    sub = np.sin(2.0 * np.pi * np.cumsum(44.0 + 95.0 * np.exp(-t * 9.0)) / sr) * np.exp(-t * 3.0) * 0.62
    ch = (
        np.sin(2.0 * np.pi * 523.25 * t)
        + np.sin(2.0 * np.pi * 659.25 * t)
        + np.sin(2.0 * np.pi * 783.99 * t)
        + np.sin(2.0 * np.pi * 1046.50 * t)
        + np.sin(2.0 * np.pi * 1318.51 * t) * 0.7
    ) * 0.15 * np.exp(-t * 2.4) * np.minimum(1.0, t / 0.015)
    L = (sub + ch * 1.06) * amp
    R = (sub + ch * 0.94) * amp
    return np.column_stack([L, R])


def _sfx_shutter(sr: int, rng: np.random.Generator, amp: float = 0.44) -> np.ndarray:
    """Realistic dual-blade DSLR mechanical camera shutter click."""
    n = int(sr * 0.095)
    t = np.arange(n) / sr
    noise = np.diff(rng.standard_normal(n), prepend=0.0)
    blade1 = noise * np.exp(-t * 140.0) * 0.75 + np.sin(2.0 * np.pi * 920.0 * t) * np.exp(-t * 120.0) * 0.35
    d2 = np.maximum(0.0, t - 0.032)
    mask2 = (t >= 0.032).astype(np.float64)
    blade2 = mask2 * (noise * np.exp(-d2 * 130.0) * 0.55 + np.sin(2.0 * np.pi * 680.0 * d2) * np.exp(-d2 * 110.0) * 0.30)
    m = (blade1 + blade2) * amp
    return np.column_stack([m, m])


def build_audio_wav(
    wav_path: str,
    total_sec: float,
    beat_sec: float,
    audio_mode: str,
    sfx_events: List[Tuple[str, float, Dict[str, Any]]],
    ffmpeg_exe: Optional[str] = None,
) -> None:
    """Synthesize pure tactile motion SFX (no background music by default).
    If `audio_mode` points to an existing local audio file (.mp3/.wav/.m4a/.mp4),
    mixes it cleanly underneath the motion SFX.
    """
    sr = 44100
    n_samples = int(math.ceil(total_sec * sr))
    buf = np.zeros((n_samples, 2), dtype=np.float64)
    rng = np.random.default_rng(202614)

    has_custom_bgm = False
    if audio_mode and audio_mode not in ("sfx-only", "none", "mute") and os.path.isfile(audio_mode):
        if ffmpeg_exe:
            raw_wav = wav_path + ".bgm.wav"
            subprocess.run(
                [ffmpeg_exe, "-y", "-stream_loop", "-1", "-i", audio_mode, "-t", f"{total_sec:.3f}", "-ar", str(sr), "-ac", "2", "-f", "wav", raw_wav],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
            )
            with wave.open(raw_wav, "rb") as wf:
                raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
            try:
                os.remove(raw_wav)
            except OSError:
                pass
            if raw.size >= 2:
                st = raw.reshape(-1, 2)
                m = min(n_samples, st.shape[0])
                buf[:m] += st[:m] * 0.78
                has_custom_bgm = True

    # Layer crisp, studio-punchy motion SFX (boosted cleanly when standalone without BGM)
    sfx_gain = 1.0 if has_custom_bgm else 1.32
    if audio_mode not in ("none", "mute"):
        for kind, t_ev, meta in sfx_events:
            idx_s = int(round(t_ev * sr))
            if kind == "whoosh":
                _mix(buf, idx_s, _sfx_whoosh(sr, rng, dur=float(meta.get("dur", 0.42)), amp=float(meta.get("amp", 0.20)) * sfx_gain))
            elif kind == "snap":
                _mix(buf, idx_s, _sfx_snap(sr, int(meta.get("idx", 0)), is_finale=bool(meta.get("finale", False)), amp=0.50 * sfx_gain))
            elif kind == "tick":
                _mix(buf, idx_s, _sfx_tick(sr, pitch=float(meta.get("pitch", 1150.0)), amp=float(meta.get("amp", 0.28)) * sfx_gain))
            elif kind == "ding":
                _mix(buf, idx_s, _sfx_ding_ssr(sr, is_ssr=bool(meta.get("ssr", False)), amp=0.56 * sfx_gain))
            elif kind == "shutter":
                _mix(buf, idx_s, _sfx_shutter(sr, rng, amp=0.48 * sfx_gain))

    fade_n = min(n_samples, int(0.45 * sr))
    if fade_n > 0:
        buf[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]

    peak = float(np.max(np.abs(buf)))
    if peak > 0.88:
        buf = np.tanh(buf / peak * 1.15) * 0.88

    pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# =============================================================================
# ENGINE 3: slot-gacha-morph (Neon Slot-Machine Reel + Deceleration + SSR Burst)
# =============================================================================

def render_slot_cell_pil(
    w: int,
    h: int,
    label: str,
    rarity: str,
    thumb_rgb: np.ndarray,
    font_lbl: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    font_rar: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> Image.Image:
    is_ssr = rarity.upper() == "SSR"
    is_sr = rarity.upper() == "SR"
    bg = (48, 30, 8, 255) if is_ssr else ((26, 22, 46, 255) if is_sr else (22, 24, 34, 255))
    border = (255, 210, 64, 255) if is_ssr else ((168, 120, 255, 255) if is_sr else (95, 165, 245, 255))
    badge_bg = (255, 196, 36, 255) if is_ssr else ((145, 85, 255, 255) if is_sr else (55, 130, 225, 255))
    badge_txt = (24, 14, 0, 255) if is_ssr else (255, 255, 255, 255)

    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([6, 6, w - 6, h - 6], radius=18, fill=bg, outline=border, width=4 if is_ssr else 2)

    # Mini thumbnail on left inside slot item
    th_s = h - 28
    th_img = Image.fromarray(fit_cover(thumb_rgb, th_s, th_s), mode="RGB").convert("RGBA")
    tm = Image.new("L", (th_s, th_s), 0)
    ImageDraw.Draw(tm).rounded_rectangle([0, 0, th_s - 1, th_s - 1], radius=12, fill=255)
    th_img.putalpha(tm)
    im.paste(th_img, (18, 14), th_img)

    # Rarity pill
    rx = 18 + th_s + 22
    rb = dr.textbbox((0, 0), rarity.upper(), font=font_rar)
    rw = max(72, (rb[2] - rb[0]) + 28)
    rh = (rb[3] - rb[1]) + 14
    ry = (h - rh) // 2
    dr.rounded_rectangle([rx, ry, rx + rw, ry + rh], radius=10, fill=badge_bg)
    dr.text((rx + (rw - (rb[2] - rb[0])) / 2.0 - rb[0], ry + (rh - (rb[3] - rb[1])) / 2.0 - rb[1] - 1), rarity.upper(), font=font_rar, fill=badge_txt)

    # Label text
    tx = rx + rw + 22
    lb = dr.textbbox((0, 0), label, font=font_lbl)
    ty = (h - (lb[3] - lb[1])) / 2.0 - lb[1] - 1
    dr.text((tx, ty), label, font=font_lbl, fill=(255, 232, 130, 255) if is_ssr else (248, 250, 255, 255))
    return im


def build_engine_slot_gacha(cfg: Dict[str, Any], manifest_dir: Path, font_path: Optional[str], fps: int):
    steps_cfg = cfg["steps"]
    N = len(steps_cfg)
    beat_sec = float(cfg.get("beat_sec", 2.25))
    hold_outro = float(cfg.get("hold_outro_sec", 3.4))
    align_mode = str(cfg.get("align", "auto")).lower()
    machine_title = str(cfg.get("machine_title", "命运盲盒抽签机 · GACHA")).strip()

    base_fit = fit_cover(load_rgb(resolve_path(manifest_dir, cfg["base"])), W, H)
    font_title = load_font(font_path, 30)
    font_lbl = load_font(font_path, 42)
    font_rar = load_font(font_path, 26)
    font_ssr = load_font(font_path, 52)

    cell_w, cell_h = 840, 128
    steps: List[Dict[str, Any]] = []
    for i, sc in enumerate(steps_cfg):
        v_img = fit_cover(load_rgb(resolve_path(manifest_dir, sc["image"])), W, H)
        if align_mode == "auto":
            v_img, shift = safe_align(base_fit, v_img)
            print(f"  [align] gacha {i + 1}: dx={shift[0]:+.1f} dy={shift[1]:+.1f}")
        rar = str(sc.get("rarity", "SSR" if i == N - 1 else ("SR" if i >= 1 else "R"))).upper()
        lbl = str(sc.get("label", f"款 {i + 1}"))
        vid = VideoClip(resolve_path(manifest_dir, sc["video"]), W, H) if sc.get("video") and os.path.isfile(resolve_path(manifest_dir, sc["video"])) else None
        cell_pil = render_slot_cell_pil(cell_w, cell_h, lbl, rar, v_img, font_lbl, font_rar)
        steps.append({
            "label": lbl,
            "rarity": rar,
            "is_ssr": rar == "SSR",
            "image": v_img,
            "video": vid,
            "cell": np.asarray(cell_pil, dtype=np.uint8),
        })

    if steps[-1]["video"] is not None:
        hold_outro = min(6.5, max(hold_outro, steps[-1]["video"].duration))

    # Build a looping reel strip image containing all N cells vertically (tiled x2 for seamless wrap)
    strip_h = N * cell_h
    reel_strip = np.zeros((strip_h * 2, cell_w, 4), dtype=np.uint8)
    for rep in range(2):
        for i in range(N):
            y0 = (rep * N + i) * cell_h
            reel_strip[y0 : y0 + cell_h, :, :] = steps[i]["cell"]

    # Pre-render SSR Golden Banner
    ssr_banner = render_badge_rgba(
        f"SSR 隐藏款 · {steps[-1]['label']}",
        font_ssr,
        bg_rgba=(42, 24, 4, 236),
        text_rgba=(255, 226, 98, 255),
        border_rgba=(255, 206, 52, 255),
        pad_x=38,
        pad_y=18,
        radius=22,
        border_w=4,
    )

    # Pre-render bottom dark gradient scrim so arcade console pops cleanly
    bot_scrim = np.zeros((560, W, 1), dtype=np.float32)
    bot_scrim[:, :, 0] = (np.linspace(0.0, 1.0, 560, dtype=np.float32) ** 1.5 * 0.86)[:, None]

    # Timeline: spin_dur + lock_hold per draw
    spin_dur = beat_sec * 0.62
    draw_starts = [i * beat_sec for i in range(N)]
    lock_times = [ds + spin_dur for ds in draw_starts]
    total_sec = lock_times[-1] + hold_outro

    # Compute exact spin distances & synthesize synced mechanical ticks for each cell passing center!
    sfx_events: List[Tuple[str, float, Dict[str, Any]]] = []
    spin_meta: List[Tuple[float, float]] = []  # (start_slot, total_delta_slots)
    cur_slot = 0.0
    for i in range(N):
        extra_loops = 3 if steps[i]["is_ssr"] else 2
        target_slot = cur_slot + extra_loops * N + ((i - int(round(cur_slot)) % N) % N)
        if target_slot <= cur_slot + N:
            target_slot += N
        delta = target_slot - cur_slot
        spin_meta.append((cur_slot, delta))

        # Schedule mechanical tick every time integer slot index increments during deceleration
        n_ticks = int(math.floor(delta))
        for tk in range(1, n_ticks + 1):
            frac = tk / delta
            # Inverse of ease_out_quart: u = 1 - (1 - frac)^(1/4)
            u_t = 1.0 - max(0.0, 1.0 - frac) ** 0.25
            t_tick = draw_starts[i] + u_t * spin_dur
            pitch = 950.0 + 420.0 * frac
            sfx_events.append(("tick", t_tick, {"pitch": pitch, "amp": 0.24 + 0.10 * frac}))

        sfx_events.append(("ding", lock_times[i], {"ssr": steps[i]["is_ssr"]}))
        cur_slot = float(i)

    # Pre-render console bezel frame (940 x 320 RGBA)
    box_w, box_h = 940, 316
    win_w, win_h = cell_w, 206  # viewport showing ~1.6 cells vertically
    win_x = (box_w - win_w) // 2
    win_y = 86

    def make_console_frame(draw_idx: int, is_locked: bool, is_ssr: bool) -> np.ndarray:
        cv = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(cv)
        border = (255, 208, 56, 255) if (is_locked and is_ssr) else ((110, 238, 255, 245) if is_locked else (160, 175, 210, 175))
        dr.rounded_rectangle([4, 4, box_w - 4, box_h - 4], radius=28, fill=(14, 16, 26, 236), outline=border, width=5 if (is_locked and is_ssr) else 3)
        # Header title & draw badge
        dr.text((34, 24), machine_title, font=font_title, fill=(255, 224, 110, 255) if is_ssr else (235, 242, 255, 250))
        cnt_txt = f"DRAW {min(N, draw_idx + 1):02d} / {N:02d}"
        cb = dr.textbbox((0, 0), cnt_txt, font=font_title)
        dr.text((box_w - 34 - (cb[2] - cb[0]), 24), cnt_txt, font=font_title, fill=(110, 238, 255, 255))
        # Recessed reel window frame
        dr.rounded_rectangle([win_x - 4, win_y - 4, win_x + win_w + 4, win_y + win_h + 4], radius=20, fill=(6, 7, 12, 255), outline=(255, 255, 255, 55), width=2)
        return np.asarray(cv, dtype=np.uint8)

    console_cache: Dict[Tuple[int, bool, bool], np.ndarray] = {}

    def get_console(di: int, lk: bool, ssr: bool) -> np.ndarray:
        key = (di, lk, ssr)
        if key not in console_cache:
            console_cache[key] = make_console_frame(di, lk, ssr)
        return console_cache[key]

    # Vertical vignette inside reel window for realistic 3D spinning drum illusion
    drum_shade = np.ones((win_h, 1, 1), dtype=np.float32)
    ys = np.linspace(-1.0, 1.0, win_h, dtype=np.float32)
    drum_shade[:, 0, 0] = np.clip(1.0 - 0.65 * (ys ** 4), 0.30, 1.0)

    # Deterministic sparkle seeds for SSR celebration
    rng_p = np.random.default_rng(777)
    sparks = [(float(rng_p.uniform(80, W - 80)), float(rng_p.uniform(160, 1380)), float(rng_p.uniform(0.5, 1.8)), float(rng_p.uniform(0, 6.28))) for _ in range(34)]

    def render_frame(f_idx: int) -> np.ndarray:
        t = f_idx / float(fps)

        # Active locked prize index (-1 until lock_times[0])
        locked_idx = -1
        for i, lt in enumerate(lock_times):
            if t >= lt:
                locked_idx = i

        # Active draw round (0..N-1)
        draw_i = 0
        for i, ds in enumerate(draw_starts):
            if t >= ds:
                draw_i = i

        # Select portrait visual
        if locked_idx < 0:
            p_rgb = base_fit
            dt_lock = 99.0
        else:
            st = steps[locked_idx]
            dt_lock = t - lock_times[locked_idx]
            if st["video"] is not None:
                vf = st["video"].at(dt_lock)
                p_rgb = cv2.addWeighted(vf, dt_lock / 0.08, st["image"], 1.0 - dt_lock / 0.08, 0) if dt_lock < 0.08 else vf
            else:
                p_rgb = st["image"]

        # Impact bounce & SSR zoom-in
        zoom = 1.0
        if 0.0 <= dt_lock < 0.36:
            amp = 0.055 if (locked_idx >= 0 and steps[locked_idx]["is_ssr"]) else 0.032
            zoom += amp * math.exp(-10.0 * dt_lock) * (0.5 + 0.5 * math.cos(15.0 * dt_lock))
        if locked_idx == N - 1 and steps[-1]["video"] is None and dt_lock > 0.36:
            zoom += 0.030 * min(1.0, (dt_lock - 0.36) / max(0.5, hold_outro - 0.36))

        frame = zoom_crop(p_rgb, zoom).copy()

        # Impact screen flash (gold for SSR, white for regular)
        if locked_idx >= 0 and dt_lock < 0.28:
            u_f = dt_lock / 0.28
            is_ssr = steps[locked_idx]["is_ssr"]
            f_col = np.array([255, 224, 120] if is_ssr else [255, 255, 255], dtype=np.float32)
            fa = (1.0 - u_f) ** 2.2 * (0.68 if is_ssr else 0.40)
            frame = np.clip(frame.astype(np.float32) * (1.0 - fa) + f_col[None, None, :] * fa, 0, 255).astype(np.uint8)

        # SSR Golden Celebration Particles & Banner!
        if locked_idx >= 0 and steps[locked_idx]["is_ssr"]:
            for sx, sy, spd, ph in sparks:
                cy = sy - dt_lock * 65.0 * spd
                cx = sx + math.sin(dt_lock * 3.0 + ph) * 18.0
                if 80 < cy < 1420:
                    rad = max(2, int(round(4 + 4 * (0.5 + 0.5 * math.sin(dt_lock * 7.0 + ph)))))
                    cv2.circle(frame, (int(cx), int(cy)), rad + 3, (255, 196, 48), -1, cv2.LINE_AA)
                    cv2.circle(frame, (int(cx), int(cy)), max(1, rad - 1), (255, 252, 220), -1, cv2.LINE_AA)
            b_pop = 0.72 + 0.28 * ease_out_back(min(1.0, dt_lock / 0.32))
            alpha_blit(frame, ssr_banner, W / 2.0, 178.0, scale=b_pop, opacity=min(1.0, dt_lock / 0.16))

        # Bottom dark scrim + Neon Slot Machine Console
        frame[H - 560 :, :, :] = (frame[H - 560 :, :, :].astype(np.float32) * (1.0 - bot_scrim)).astype(np.uint8)

        is_spinning = t < lock_times[draw_i]
        is_ssr_now = (not is_spinning) and steps[draw_i]["is_ssr"]
        console_rgba = get_console(draw_i, not is_spinning, is_ssr_now)
        bx0 = (W - box_w) // 2
        by0 = 1528
        alpha_blit(frame, console_rgba, W / 2.0, by0 + box_h / 2.0)

        # Compute exact vertical scroll position of the slot reel drum
        s0, delta = spin_meta[draw_i]
        if is_spinning:
            u_sp = max(0.0, min(1.0, (t - draw_starts[draw_i]) / spin_dur))
            slot_pos = s0 + delta * ease_out_quart(u_sp)
        else:
            slot_pos = float(draw_i)

        # Slice exact scrolling window from tiled reel_strip
        center_y = ((slot_pos % N) * cell_h + cell_h / 2.0)
        top_src = int(round(center_y - win_h / 2.0))
        if top_src < 0:
            top_src += strip_h
        top_src %= strip_h
        win_slice = reel_strip[top_src : top_src + win_h, :, :].copy()

        # Subtle vertical motion blur during high-speed spin
        if is_spinning:
            vel = delta * 4.0 * ((1.0 - min(1.0, (t - draw_starts[draw_i]) / spin_dur)) ** 3)
            blur_k = int(min(19, max(0, vel * 0.45)))
            if blur_k >= 3:
                blur_k |= 1
                win_slice = cv2.blur(win_slice, (1, blur_k))

        # Apply 3D cylindrical drum shading & composite inside console window
        wx0, wy0 = bx0 + win_x, by0 + win_y
        shaded_rgb = np.clip(win_slice[:, :, :3].astype(np.float32) * drum_shade, 0, 255).astype(np.uint8)
        a_w = win_slice[:, :, 3:4].astype(np.float32) / 255.0
        bg_w = frame[wy0 : wy0 + win_h, wx0 : wx0 + win_w].astype(np.float32)
        frame[wy0 : wy0 + win_h, wx0 : wx0 + win_w] = np.clip(shaded_rgb * a_w + bg_w * (1.0 - a_w), 0, 255).astype(np.uint8)

        # Center target selection highlight frame + crisp vector golden pointer triangles
        cy_mid = wy0 + win_h // 2
        hl_col = (255, 210, 56) if is_ssr_now else ((110, 240, 255) if not is_spinning else (255, 255, 255))
        cv2.rectangle(frame, (wx0 + 4, cy_mid - cell_h // 2 + 4), (wx0 + win_w - 4, cy_mid + cell_h // 2 - 4), hl_col, 3, cv2.LINE_AA)
        # Left ▶ and Right ◀ vector pointers
        tri_l = np.array([[wx0 - 24, cy_mid - 16], [wx0 - 24, cy_mid + 16], [wx0 + 2, cy_mid]], np.int32)
        tri_r = np.array([[wx0 + win_w + 24, cy_mid - 16], [wx0 + win_w + 24, cy_mid + 16], [wx0 + win_w - 2, cy_mid]], np.int32)
        cv2.fillPoly(frame, [tri_l, tri_r], hl_col, lineType=cv2.LINE_AA)

        return frame

    qa_targets = [("SPIN #1 MOTION", int((draw_starts[0] + spin_dur * 0.45) * fps))]
    for i, lt in enumerate(lock_times):
        qa_targets.append((f"LOCK #{i + 1} [{steps[i]['rarity']}]", int((lt + 0.22) * fps)))
    qa_targets.append(("SSR FINALE", int((total_sec - 0.35) * fps)))

    return {
        "total_sec": total_sec,
        "beat_sec": beat_sec,
        "default_audio": "sfx-only",
        "sfx_events": sfx_events,
        "render_frame": render_frame,
        "qa_targets": qa_targets,
        "cover_frame": int((lock_times[-1] + 0.55) * fps),
    }


# =============================================================================
# Standalone Skill Entrypoint
# =============================================================================

def render_video(manifest_path: str, out_dir: str, override_fps: Optional[int] = None) -> Dict[str, Any]:
    mf = Path(manifest_path).resolve()
    cfg = json.loads(mf.read_text(encoding="utf-8"))
    out_path = Path(out_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)

    fps = int(override_fps or cfg.get("fps", 60))
    font_path = find_cjk_font(cfg.get("font"))
    ffmpeg_exe = find_ffmpeg()

    plan = build_engine_slot_gacha(cfg, mf.parent, font_path, fps)
    total_sec = float(plan["total_sec"])
    total_frames = int(round(total_sec * fps))
    audio_mode = str(cfg.get("audio", plan["default_audio"]))

    wav_tmp = str(out_path / "_audio_tmp.wav")
    mp4_out = str(out_path / "output.mp4")
    build_audio_wav(wav_tmp, total_sec, float(plan["beat_sec"]), audio_mode, plan["sfx_events"], ffmpeg_exe)

    qa_targets: List[Tuple[str, int]] = [(lbl, max(0, min(total_frames - 1, fn))) for lbl, fn in plan["qa_targets"]]
    qa_needed = {fn for _, fn in qa_targets}
    qa_captured: Dict[int, np.ndarray] = {}
    cover_idx = max(0, min(total_frames - 1, int(plan["cover_frame"])))
    cover_rgb: Optional[np.ndarray] = None

    ff_proc: Optional[subprocess.Popen] = None
    cv_writer: Optional[cv2.VideoWriter] = None
    if ffmpeg_exe:
        ff_proc = subprocess.Popen(
            [
                ffmpeg_exe, "-y",
                "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                "-i", wav_tmp,
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                "-c:a", "aac", "-b:a", "192k", "-shortest",
                mp4_out,
            ],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
    else:
        cv_writer = cv2.VideoWriter(mp4_out, cv2.VideoWriter_fourcc(*"mp4v"), float(fps), (W, H))

    print(f"[slot-gacha-morph] Rendering {total_frames} frames ({total_sec:.2f}s @ {fps}fps) | audio={audio_mode}")
    render_fn = plan["render_frame"]

    try:
        for f_idx in range(total_frames):
            frame = render_fn(f_idx)
            if f_idx in qa_needed:
                qa_captured[f_idx] = frame.copy()
            if f_idx == cover_idx:
                cover_rgb = frame.copy()

            if ff_proc is not None and ff_proc.stdin is not None:
                ff_proc.stdin.write(frame.tobytes())
            elif cv_writer is not None:
                cv_writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

            if (f_idx + 1) % max(1, fps * 3) == 0 or f_idx == total_frames - 1:
                print(f"  [progress] {f_idx + 1}/{total_frames} ({(f_idx + 1) * 100.0 / total_frames:.0f}%)")
    finally:
        if ff_proc is not None:
            if ff_proc.stdin is not None:
                ff_proc.stdin.close()
            err = ff_proc.stderr.read() if ff_proc.stderr else b""
            rc = ff_proc.wait()
            if rc != 0:
                raise RuntimeError(f"ffmpeg failed (rc={rc}): {err.decode('utf-8', errors='ignore')[-800:]}")
        if cv_writer is not None:
            cv_writer.release()
        if os.path.exists(wav_tmp):
            try:
                os.remove(wav_tmp)
            except OSError:
                pass

    cover_path = str(out_path / "cover.jpg")
    if cover_rgb is not None:
        Image.fromarray(cover_rgb).save(cover_path, quality=94)

    qa_path = str(out_path / "qa_contact_sheet.jpg")
    n_t = len(qa_targets)
    cols = min(5, max(3, int(math.ceil(math.sqrt(n_t * 1.4)))))
    rows = int(math.ceil(n_t / cols))
    tw, th, hdr_h = 270, 480, 34
    sheet = Image.new("RGB", (cols * tw, rows * (th + hdr_h)), (18, 18, 22))
    dr = ImageDraw.Draw(sheet)
    qa_font = load_font(font_path, 18)
    for idx, (lbl, fn) in enumerate(qa_targets):
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, r * (th + hdr_h)
        dr.rectangle([x0, y0, x0 + tw, y0 + hdr_h], fill=(12, 12, 16))
        dr.text((x0 + 8, y0 + 6), f"{lbl} ({fn / fps:.2f}s)", font=qa_font, fill=(255, 224, 96))
        if fn in qa_captured:
            sheet.paste(Image.fromarray(qa_captured[fn]).resize((tw, th), Image.LANCZOS), (x0, y0 + hdr_h))
    sheet.save(qa_path, quality=90)

    summary = {
        "skill": "slot-gacha-morph",
        "output_mp4": mp4_out,
        "qa_contact_sheet": qa_path,
        "cover": cover_path,
        "duration_sec": round(total_sec, 3),
        "fps": fps,
        "resolution": f"{W}x{H}",
        "encoder": "ffmpeg-libx264-aac" if ffmpeg_exe else "opencv-mp4v",
        "font_used": font_path or "PIL-default",
    }
    print("[slot-gacha-morph] DONE:", json.dumps(summary, ensure_ascii=False))
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="slot-gacha-morph 1080x1920 60fps Renderer")
    ap.add_argument("--manifest", required=True, help="Path to manifest.json")
    ap.add_argument("--out", required=True, help="Output directory")
    ap.add_argument("--fps", type=int, default=None, help="Optional FPS override")
    args = ap.parse_args()
    render_video(args.manifest, args.out, override_fps=args.fps)


if __name__ == "__main__":
    main()
