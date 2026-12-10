#!/usr/bin/env python3
"""Procedural SFX and auto-ducked ambient soundtrack builder for VideoExplainer.

Zero API billing: synthesizes subtle editorial SFX (whoosh, pop, draw, chime,
impact) and an optional ambient pad using NumPy, then mixes and loudness-
masters (-14 LUFS) with narration via FFmpeg sidechain ducking.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np

SAMPLE_RATE = 48000


def read_wav_duration_ms(wav_path: Path) -> int:
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
    return int(round((frames / rate) * 1000.0))


def write_stereo_wav(path: Path, stereo: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    """Write float32/float64 array of shape (N, 2) in [-1, 1] to 16-bit PCM WAV."""
    clipped = np.clip(stereo, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def one_pole_lowpass(x: np.ndarray, cutoff_hz: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / sr
    alpha = dt / (rc + dt)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = acc + alpha * (x[i] - acc)
        y[i] = acc
    return y


def one_pole_highpass(x: np.ndarray, cutoff_hz: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / sr
    alpha = rc / (rc + dt)
    y = np.empty_like(x)
    prev_x = 0.0
    prev_y = 0.0
    for i in range(len(x)):
        cur = alpha * (prev_y + x[i] - prev_x)
        y[i] = cur
        prev_x = x[i]
        prev_y = cur
    return y


def synth_whoosh(rng: np.random.Generator, duration_s: float = 0.34) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    noise = rng.normal(0.0, 1.0, n)
    # Time-varying resonant sweep simulated by crossfading low-mid and airy bands
    low_band = one_pole_lowpass(one_pole_highpass(noise, 180.0), 650.0)
    mid_band = one_pole_lowpass(one_pole_highpass(noise, 450.0), 1600.0)
    env = np.sin(math.pi * t) ** 1.7
    sweep = (1.0 - np.sin(math.pi * t) * 0.6) * low_band + (np.sin(math.pi * t) * 0.85) * mid_band
    mono = sweep * env * 0.55
    # Slight stereo width
    pan = np.linspace(-0.25, 0.25, n)
    left = mono * np.sqrt(0.5 * (1.0 - pan))
    right = mono * np.sqrt(0.5 * (1.0 + pan))
    return np.stack([left, right], axis=1)


def synth_pop(duration_s: float = 0.095) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    # Soft pitch rise 310 Hz -> 590 Hz
    freq = 310.0 + 280.0 * (1.0 - np.exp(-t / 0.025))
    phase = 2.0 * math.pi * np.cumsum(freq) / SAMPLE_RATE
    env = np.exp(-t / 0.024) * np.minimum(1.0, t / 0.004)
    mono = (np.sin(phase) * 0.8 + np.sin(phase * 2.0) * 0.15) * env * 0.48
    return np.stack([mono, mono], axis=1)


def synth_draw(rng: np.random.Generator, duration_s: float = 0.44) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    noise = rng.normal(0.0, 1.0, n)
    # Crisp pencil/chalk texture in 1.2kHz - 3.6kHz
    band = one_pole_lowpass(one_pole_highpass(noise, 1200.0), 3600.0)
    texture = 0.65 + 0.35 * np.sin(2.0 * math.pi * 17.0 * t * duration_s)
    env = np.sin(math.pi * t) ** 0.8
    mono = band * texture * env * 0.28
    return np.stack([mono * 0.95, mono * 1.0], axis=1)


def synth_chime(duration_s: float = 0.65) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    attack = np.minimum(1.0, t / 0.008)
    decay = np.exp(-t / 0.19)
    sig = (
        0.55 * np.sin(2.0 * math.pi * 523.25 * t)
        + 0.30 * np.sin(2.0 * math.pi * 783.99 * t)
        + 0.18 * np.sin(2.0 * math.pi * 1046.50 * t)
    )
    mono = sig * attack * decay * 0.36
    return np.stack([mono, mono], axis=1)


def synth_impact(rng: np.random.Generator, duration_s: float = 0.78) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    # Deep sub-bass pitch drop 105 Hz -> 36 Hz
    freq = 36.0 + 69.0 * np.exp(-t / 0.11)
    phase = 2.0 * math.pi * np.cumsum(freq) / SAMPLE_RATE
    sub_env = np.minimum(1.0, t / 0.012) * np.exp(-t / 0.28)
    sub = np.sin(phase) * sub_env * 0.75

    # Warm low-end air bloom
    noise = rng.normal(0.0, 1.0, n)
    low_air = one_pole_lowpass(noise, 320.0) * np.minimum(1.0, t / 0.02) * np.exp(-t / 0.24) * 0.35
    mono = sub + low_air
    return np.stack([mono, mono], axis=1)


def build_sfx_track(
    manifest: dict[str, Any],
    total_samples: int,
    seed: int = 42,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    track = np.zeros((total_samples, 2), dtype=np.float64)

    cache: dict[str, np.ndarray] = {
        "pop": synth_pop(),
        "chime": synth_chime(),
    }

    def get_clip(sfx_type: str) -> np.ndarray:
        kind = sfx_type.lower().strip()
        if kind == "whoosh":
            return synth_whoosh(rng)
        if kind == "draw":
            return synth_draw(rng)
        if kind == "impact":
            return synth_impact(rng)
        if kind == "chime":
            return cache["chime"]
        if kind == "pop":
            return cache["pop"]
        return cache["pop"]

    placed_times_ms: list[int] = []
    events: list[tuple[int, str]] = []

    for idx, scene in enumerate(manifest.get("scenes", [])):
        scene_start_ms = int(scene.get("startMs", 0))
        for item in scene.get("resolvedSfx", []):
            t_ms = int(item.get("timeMs", scene_start_ms))
            sfx_type = str(item.get("type", "pop"))
            events.append((t_ms, sfx_type))
            placed_times_ms.append(t_ms)

        # Automatic subtle whoosh on scene transitions (after scene 0) unless an SFX is already nearby
        if idx > 0:
            near_boundary = any(abs(t - scene_start_ms) < 450 for t in placed_times_ms)
            if not near_boundary:
                events.append((max(0, scene_start_ms - 80), "whoosh"))

    for time_ms, sfx_type in sorted(events, key=lambda e: e[0]):
        start_sample = max(0, int((time_ms / 1000.0) * SAMPLE_RATE))
        if start_sample >= total_samples:
            continue
        clip = get_clip(sfx_type)
        end_sample = min(total_samples, start_sample + len(clip))
        seg_len = end_sample - start_sample
        if seg_len > 0:
            track[start_sample:end_sample] += clip[:seg_len]

    # Soft peak limit so overlapping SFX never clip
    peak = float(np.max(np.abs(track))) if total_samples > 0 else 0.0
    if peak > 0.85:
        track *= 0.85 / peak
    return track


def build_ambient_track(total_samples: int, mode: str) -> np.ndarray:
    if total_samples <= 0 or mode == "none":
        return np.zeros((total_samples, 2), dtype=np.float64)

    t = np.arange(total_samples, dtype=np.float64) / SAMPLE_RATE

    if mode == "cosmic":
        # Warm D2/A2/E3/F#3 ambient harmonic pad (kept well below 700Hz so speech clarity stays pristine)
        freqs_l = [73.42, 110.00, 164.81, 220.00, 293.66]
        freqs_r = [73.55, 110.18, 164.60, 220.25, 293.35]
        weights = [0.34, 0.28, 0.18, 0.12, 0.08]
    else:
        # "soft": Gentle C3/G3/D4/E4 editorial pad
        freqs_l = [130.81, 196.00, 293.66, 329.63]
        freqs_r = [131.02, 195.80, 293.95, 329.30]
        weights = [0.38, 0.30, 0.18, 0.14]

    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)

    for idx, (fl, fr, w) in enumerate(zip(freqs_l, freqs_r, weights)):
        lfo = 0.72 + 0.28 * np.sin(2.0 * math.pi * (0.09 + idx * 0.023) * t + idx * 1.1)
        left += w * lfo * np.sin(2.0 * math.pi * fl * t)
        right += w * lfo * np.sin(2.0 * math.pi * fr * t)

    # Smooth fade-in (1.2s) and fade-out (1.8s)
    fade_in_n = min(total_samples, int(1.2 * SAMPLE_RATE))
    fade_out_n = min(total_samples, int(1.8 * SAMPLE_RATE))
    env = np.ones(total_samples, dtype=np.float64)
    if fade_in_n > 0:
        env[:fade_in_n] = np.linspace(0.0, 1.0, fade_in_n)
    if fade_out_n > 0:
        env[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)

    left *= env * 0.45
    right *= env * 0.45
    return np.stack([left, right], axis=1)


def mix_audio(
    narration_wav: Path,
    sfx_wav: Path,
    ambient_wav: Path | None,
    out_wav: Path,
    out_mp3: Path,
    ambient_db: float,
    sfx_db: float,
) -> None:
    if ambient_wav is not None:
        filter_complex = (
            "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[narr][sc];"
            f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={sfx_db}dB[sfx];"
            f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={ambient_db}dB,"
            "lowpass=f=750[amb_lp];"
            "[amb_lp][sc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=350[amb_duck];"
            "[narr][sfx][amb_duck]amix=inputs=3:duration=first:normalize=0,"
            "loudnorm=I=-14:TP=-1.5:LRA=11[outa]"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(narration_wav),
            "-i",
            str(sfx_wav),
            "-i",
            str(ambient_wav),
            "-filter_complex",
            filter_complex,
            "-map",
            "[outa]",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            str(out_wav),
        ]
    else:
        filter_complex = (
            "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[narr];"
            f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={sfx_db}dB[sfx];"
            "[narr][sfx]amix=inputs=2:duration=first:normalize=0,"
            "loudnorm=I=-14:TP=-1.5:LRA=11[outa]"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(narration_wav),
            "-i",
            str(sfx_wav),
            "-filter_complex",
            filter_complex,
            "-map",
            "[outa]",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            str(out_wav),
        ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg mix failed:\n{res.stderr}")

    mp3_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(out_wav),
        "-c:a",
        "libmp3lame",
        "-b:a",
        "192k",
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "2",
        str(out_mp3),
    ]
    res_mp3 = subprocess.run(mp3_cmd, capture_output=True, text=True)
    if res_mp3.returncode != 0:
        raise RuntimeError(f"FFmpeg MP3 encode failed:\n{res_mp3.stderr}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build procedural SFX & auto-ducked ambient mix.")
    parser.add_argument("--narration", required=True, help="Path to narration.wav")
    parser.add_argument("--manifest", required=True, help="Path to timing_manifest.json")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument(
        "--ambient",
        choices=["soft", "cosmic", "none"],
        default="soft",
        help="Procedural ambient pad style (default: soft)",
    )
    parser.add_argument(
        "--ambient-db",
        type=float,
        default=-22.0,
        help="Ambient bed level in dB before ducking (default: -22.0)",
    )
    parser.add_argument(
        "--sfx-db",
        type=float,
        default=-14.0,
        help="SFX track level in dB relative to narration (default: -14.0)",
    )
    args = parser.parse_args()

    narration_wav = Path(args.narration).resolve()
    manifest_path = Path(args.manifest).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    duration_ms = read_wav_duration_ms(narration_wav)
    total_samples = max(1, int(round((duration_ms / 1000.0) * SAMPLE_RATE)))

    sfx_track = build_sfx_track(manifest, total_samples)
    sfx_wav = out_dir / "sfx_track.wav"
    write_stereo_wav(sfx_wav, sfx_track)

    ambient_wav: Path | None = None
    if args.ambient != "none":
        ambient_track = build_ambient_track(total_samples, args.ambient)
        ambient_wav = out_dir / "ambient_track.wav"
        write_stereo_wav(ambient_wav, ambient_track)

    master_wav = out_dir / "master_audio.wav"
    master_mp3 = out_dir / "master_audio.mp3"
    mix_audio(
        narration_wav=narration_wav,
        sfx_wav=sfx_wav,
        ambient_wav=ambient_wav,
        out_wav=master_wav,
        out_mp3=master_mp3,
        ambient_db=args.ambient_db,
        sfx_db=args.sfx_db,
    )

    print(
        json.dumps(
            {
                "durationMs": duration_ms,
                "ambientMode": args.ambient,
                "masterWav": str(master_wav),
                "masterMp3": str(master_mp3),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
