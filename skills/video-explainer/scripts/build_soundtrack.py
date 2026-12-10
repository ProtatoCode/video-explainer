#!/usr/bin/env python3
"""Procedural Kurzgesagt-style synth soundtrack & SFX builder for VideoExplainer v2.

Zero API billing: synthesizes dreamy synth pads + twinkling pentatonic arpeggio
plucks (--ambient kurzgesagt), cosmic/soft beds, and rich editorial/cinematic SFX
(whoosh, pop, draw, chime, impact, sparkle, supernova_boom, warp_hum) in NumPy,
then mixes with sidechain ducking and -14 LUFS loudness mastering via FFmpeg.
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
    low_band = one_pole_lowpass(one_pole_highpass(noise, 180.0), 650.0)
    mid_band = one_pole_lowpass(one_pole_highpass(noise, 450.0), 1600.0)
    env = np.sin(math.pi * t) ** 1.7
    sweep = (1.0 - np.sin(math.pi * t) * 0.6) * low_band + (np.sin(math.pi * t) * 0.85) * mid_band
    mono = sweep * env * 0.55
    pan = np.linspace(-0.28, 0.28, n)
    return np.stack([mono * np.sqrt(0.5 * (1.0 - pan)), mono * np.sqrt(0.5 * (1.0 + pan))], axis=1)


def synth_pop(duration_s: float = 0.095) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    freq = 320.0 + 300.0 * (1.0 - np.exp(-t / 0.022))
    phase = 2.0 * math.pi * np.cumsum(freq) / SAMPLE_RATE
    env = np.exp(-t / 0.024) * np.minimum(1.0, t / 0.004)
    mono = (np.sin(phase) * 0.8 + np.sin(phase * 2.0) * 0.15) * env * 0.48
    return np.stack([mono, mono], axis=1)


def synth_draw(rng: np.random.Generator, duration_s: float = 0.44) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    noise = rng.normal(0.0, 1.0, n)
    band = one_pole_lowpass(one_pole_highpass(noise, 1200.0), 3600.0)
    texture = 0.65 + 0.35 * np.sin(2.0 * math.pi * 17.0 * t * duration_s)
    env = np.sin(math.pi * t) ** 0.8
    mono = band * texture * env * 0.26
    return np.stack([mono * 0.95, mono], axis=1)


def synth_chime(duration_s: float = 0.68) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    attack = np.minimum(1.0, t / 0.008)
    decay = np.exp(-t / 0.21)
    sig = (
        0.52 * np.sin(2.0 * math.pi * 554.37 * t)  # C#5
        + 0.30 * np.sin(2.0 * math.pi * 830.61 * t)  # G#5
        + 0.18 * np.sin(2.0 * math.pi * 1108.73 * t)  # C#6
    )
    mono = sig * attack * decay * 0.36
    return np.stack([mono, mono], axis=1)


def synth_sparkle(duration_s: float = 0.72) -> np.ndarray:
    """Crisp rising 4-note Kurzgesagt bell shimmer."""
    n = int(SAMPLE_RATE * duration_s)
    stereo = np.zeros((n, 2), dtype=np.float64)
    notes = [739.99, 987.77, 1108.73, 1479.98]  # F#5, B5, C#6, F#6
    for idx, freq in enumerate(notes):
        offset = int(idx * 0.075 * SAMPLE_RATE)
        rem = n - offset
        if rem <= 0:
            continue
        t = np.arange(rem, dtype=np.float64) / SAMPLE_RATE
        env = np.minimum(1.0, t / 0.005) * np.exp(-t / 0.16)
        tone = (0.7 * np.sin(2.0 * math.pi * freq * t) + 0.22 * np.sin(4.0 * math.pi * freq * t)) * env * 0.25
        pan = -0.35 + 0.7 * (idx / max(1, len(notes) - 1))
        stereo[offset:, 0] += tone * math.sqrt(0.5 * (1.0 - pan))
        stereo[offset:, 1] += tone * math.sqrt(0.5 * (1.0 + pan))
    return stereo


def synth_impact(rng: np.random.Generator, duration_s: float = 0.78) -> np.ndarray:
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    freq = 36.0 + 72.0 * np.exp(-t / 0.11)
    phase = 2.0 * math.pi * np.cumsum(freq) / SAMPLE_RATE
    sub = np.sin(phase) * np.minimum(1.0, t / 0.012) * np.exp(-t / 0.28) * 0.75
    noise = rng.normal(0.0, 1.0, n)
    low_air = one_pole_lowpass(noise, 340.0) * np.minimum(1.0, t / 0.02) * np.exp(-t / 0.24) * 0.35
    mono = sub + low_air
    return np.stack([mono, mono], axis=1)


def synth_supernova_boom(rng: np.random.Generator, duration_s: float = 1.45) -> np.ndarray:
    """Deep cinematic sub-drop + wide cosmic roar for climax beats."""
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    freq = 32.0 + 110.0 * np.exp(-t / 0.09)
    phase = 2.0 * math.pi * np.cumsum(freq) / SAMPLE_RATE
    sub = np.sin(phase) * np.minimum(1.0, t / 0.01) * np.exp(-t / 0.48) * 0.85

    noise_l = rng.normal(0.0, 1.0, n)
    noise_r = rng.normal(0.0, 1.0, n)
    roar_l = one_pole_lowpass(noise_l, 900.0) * np.minimum(1.0, t / 0.04) * np.exp(-t / 0.42) * 0.42
    roar_r = one_pole_lowpass(noise_r, 900.0) * np.minimum(1.0, t / 0.04) * np.exp(-t / 0.42) * 0.42
    return np.stack([sub + roar_l, sub + roar_r], axis=1)


def synth_warp_hum(duration_s: float = 1.15) -> np.ndarray:
    """Dreamy pitch-bending sci-fi gravity swell."""
    n = int(SAMPLE_RATE * duration_s)
    t = np.linspace(0.0, duration_s, n, endpoint=False)
    env = np.sin(math.pi * (t / duration_s)) ** 1.3
    freq = 146.83 - 36.0 * (t / duration_s) + 8.0 * np.sin(2.0 * math.pi * 4.5 * t)
    phase = 2.0 * math.pi * np.cumsum(freq) / SAMPLE_RATE
    sig = (0.55 * np.sin(phase) + 0.35 * np.sin(phase * 1.5) + 0.15 * np.sin(phase * 2.0)) * env * 0.42
    return np.stack([sig, sig * 0.96], axis=1)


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
        "sparkle": synth_sparkle(),
        "warp_hum": synth_warp_hum(),
    }

    def get_clip(sfx_type: str) -> np.ndarray:
        kind = sfx_type.lower().strip()
        if kind == "whoosh":
            return synth_whoosh(rng)
        if kind == "draw":
            return synth_draw(rng)
        if kind == "impact":
            return synth_impact(rng)
        if kind == "supernova_boom":
            return synth_supernova_boom(rng)
        if kind in cache:
            return cache[kind]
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

    peak = float(np.max(np.abs(track))) if total_samples > 0 else 0.0
    if peak > 0.85:
        track *= 0.85 / peak
    return track


def build_kurzgesagt_synth_bed(total_samples: int) -> np.ndarray:
    """Dreamy Kurzgesagt-style synth chords (F#m9 -> Dmaj7 -> Aadd9 -> E6) + soft arp plucks."""
    duration_s = total_samples / SAMPLE_RATE
    t = np.arange(total_samples, dtype=np.float64) / SAMPLE_RATE

    # 4-chord cycle, 4.0 seconds per chord = 16s loop
    chords = [
        [92.50, 138.59, 185.00, 220.00, 329.63],   # F#m9
        [73.42, 146.83, 185.00, 220.00, 277.18],   # Dmaj7
        [110.00, 164.81, 220.00, 277.18, 329.63],  # Aadd9
        [82.41, 164.81, 207.65, 246.94, 329.63],   # E6
    ]
    arp_notes = [
        [369.99, 440.00, 554.37, 659.25],  # F#4 A4 C#5 E5
        [293.66, 369.99, 440.00, 554.37],  # D4 F#4 A4 C#5
        [329.63, 440.00, 554.37, 659.25],  # E4 A4 C#5 E5
        [329.63, 415.30, 493.88, 659.25],  # E4 G#4 B4 E5
    ]

    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)

    chord_dur = 4.0
    fade_x = 0.45
    step_s = 0.5  # gentle eighth/quarter-note ambient pulse

    for c_idx in range(int(math.ceil(duration_s / chord_dur))):
        c_start_s = c_idx * chord_dur
        s0 = max(0, int((c_start_s - fade_x * 0.5) * SAMPLE_RATE))
        s1 = min(total_samples, int((c_start_s + chord_dur + fade_x * 0.5) * SAMPLE_RATE))
        if s1 <= s0:
            continue
        seg_t = t[s0:s1]
        local_t = seg_t - c_start_s
        # Smooth raised-cosine crossfade window
        win = np.ones(s1 - s0, dtype=np.float64)
        in_mask = local_t < fade_x
        out_mask = local_t > (chord_dur - fade_x)
        if np.any(in_mask):
            win[in_mask] = np.clip((local_t[in_mask] + fade_x * 0.5) / fade_x, 0.0, 1.0)
        if np.any(out_mask):
            win[out_mask] = np.clip(1.0 - (local_t[out_mask] - (chord_dur - fade_x)) / fade_x, 0.0, 1.0)

        chord = chords[c_idx % len(chords)]
        pad_l = np.zeros(s1 - s0, dtype=np.float64)
        pad_r = np.zeros(s1 - s0, dtype=np.float64)
        for n_idx, f in enumerate(chord):
            w = [0.34, 0.25, 0.18, 0.13, 0.10][n_idx]
            shimmer = 0.78 + 0.22 * np.sin(2.0 * math.pi * 0.25 * seg_t + n_idx)
            pad_l += w * shimmer * np.sin(2.0 * math.pi * (f * 0.9992) * seg_t)
            pad_r += w * shimmer * np.sin(2.0 * math.pi * (f * 1.0008) * seg_t)

        left[s0:s1] += pad_l * win * 0.36
        right[s0:s1] += pad_r * win * 0.36

    # Delicate stereo twinkling synth plucks
    num_plucks = int(duration_s / step_s)
    for p_idx in range(num_plucks):
        p_time_s = p_idx * step_s
        chord_idx = int(p_time_s // chord_dur) % len(arp_notes)
        notes = arp_notes[chord_idx]
        freq = notes[p_idx % len(notes)]
        p_start = int(p_time_s * SAMPLE_RATE)
        p_len = min(total_samples - p_start, int(0.85 * SAMPLE_RATE))
        if p_len <= 10:
            continue
        pt = np.arange(p_len, dtype=np.float64) / SAMPLE_RATE
        pluck_env = np.minimum(1.0, pt / 0.012) * np.exp(-pt / 0.24)
        pluck = (0.75 * np.sin(2.0 * math.pi * freq * pt) + 0.25 * np.sin(4.0 * math.pi * freq * pt)) * pluck_env * 0.14
        pan = -0.35 if p_idx % 2 == 0 else 0.35
        left[p_start : p_start + p_len] += pluck * math.sqrt(0.5 * (1.0 - pan))
        right[p_start : p_start + p_len] += pluck * math.sqrt(0.5 * (1.0 + pan))

    # Gentle stereo echo delay (~375ms) on plucks/pad
    delay_samples = int(0.375 * SAMPLE_RATE)
    if total_samples > delay_samples:
        left[delay_samples:] += 0.22 * right[:-delay_samples]
        right[delay_samples:] += 0.22 * left[:-delay_samples]

    fade_in_n = min(total_samples, int(1.0 * SAMPLE_RATE))
    fade_out_n = min(total_samples, int(1.8 * SAMPLE_RATE))
    env = np.ones(total_samples, dtype=np.float64)
    if fade_in_n > 0:
        env[:fade_in_n] = np.linspace(0.0, 1.0, fade_in_n)
    if fade_out_n > 0:
        env[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)

    return np.stack([left * env, right * env], axis=1)


def build_ambient_track(total_samples: int, mode: str) -> np.ndarray:
    if total_samples <= 0 or mode == "none":
        return np.zeros((total_samples, 2), dtype=np.float64)
    if mode == "kurzgesagt":
        return build_kurzgesagt_synth_bed(total_samples)

    t = np.arange(total_samples, dtype=np.float64) / SAMPLE_RATE
    if mode == "cosmic":
        freqs_l = [73.42, 110.00, 164.81, 220.00, 293.66]
        freqs_r = [73.55, 110.18, 164.60, 220.25, 293.35]
        weights = [0.34, 0.28, 0.18, 0.12, 0.08]
    else:
        freqs_l = [130.81, 196.00, 293.66, 329.63]
        freqs_r = [131.02, 195.80, 293.95, 329.30]
        weights = [0.38, 0.30, 0.18, 0.14]

    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)

    for idx, (fl, fr, w) in enumerate(zip(freqs_l, freqs_r, weights)):
        lfo = 0.72 + 0.28 * np.sin(2.0 * math.pi * (0.09 + idx * 0.023) * t + idx * 1.1)
        left += w * lfo * np.sin(2.0 * math.pi * fl * t)
        right += w * lfo * np.sin(2.0 * math.pi * fr * t)

    fade_in_n = min(total_samples, int(1.2 * SAMPLE_RATE))
    fade_out_n = min(total_samples, int(1.8 * SAMPLE_RATE))
    env = np.ones(total_samples, dtype=np.float64)
    if fade_in_n > 0:
        env[:fade_in_n] = np.linspace(0.0, 1.0, fade_in_n)
    if fade_out_n > 0:
        env[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)

    return np.stack([left * env * 0.45, right * env * 0.45], axis=1)


def mix_audio(
    narration_wav: Path,
    sfx_wav: Path,
    ambient_wav: Path | None,
    out_wav: Path,
    out_mp3: Path,
    ambient_db: float,
    sfx_db: float,
    ambient_mode: str,
) -> None:
    if ambient_wav is not None:
        lp_cutoff = 1500 if ambient_mode == "kurzgesagt" else 750
        filter_complex = (
            "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[narr][sc];"
            f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={sfx_db}dB[sfx];"
            f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={ambient_db}dB,"
            f"lowpass=f={lp_cutoff}[amb_lp];"
            "[amb_lp][sc]sidechaincompress=threshold=0.018:ratio=6:attack=35:release=340[amb_duck];"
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
    parser = argparse.ArgumentParser(description="Build procedural Kurzgesagt synth soundtrack & SFX mix.")
    parser.add_argument("--narration", required=True, help="Path to narration.wav")
    parser.add_argument("--manifest", required=True, help="Path to timing_manifest.json")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument(
        "--ambient",
        choices=["kurzgesagt", "soft", "cosmic", "none"],
        default="kurzgesagt",
        help="Procedural ambient soundtrack style (default: kurzgesagt)",
    )
    parser.add_argument(
        "--ambient-db",
        type=float,
        default=-20.0,
        help="Ambient bed level in dB before ducking (default: -20.0)",
    )
    parser.add_argument(
        "--sfx-db",
        type=float,
        default=-13.0,
        help="SFX track level in dB relative to narration (default: -13.0)",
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
        ambient_mode=args.ambient,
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
