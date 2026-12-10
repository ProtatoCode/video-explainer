#!/usr/bin/env python3
"""Audio-first expressive narration & word-level timing synthesizer for VideoExplainer v2.

Zero API billing by default:
  - Default engine: Kokoro-82M (kokoro-onnx) with expressive storyteller voice blends
    (e.g., `kurzgesagt` = 55% bm_fable + 45% bm_george) + local faster-whisper word alignment.
  - Cloud zero-key fallback: edge-tts with WordBoundary timings.
  - Optional paid adapter: --engine elevenlabs (uses ELEVENLABS_API_KEY env var).

Emits:
  - narration.wav (48kHz stereo PCM)
  - timing_manifest.json
  - captions.json (@remotion/captions Caption[] format)
  - <slug>.srt
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import difflib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path
from typing import Any

KOKORO_PRESETS: dict[str, dict[str, Any]] = {
    "kurzgesagt": {
        "blend": "bm_fable:0.55+bm_george:0.45",
        "lang": "en-gb",
        "speed": 1.02,
    },
    "warm-storyteller": {
        "blend": "af_heart:0.70+af_bella:0.30",
        "lang": "en-us",
        "speed": 1.02,
    },
    "bold-cinematic": {
        "blend": "am_fenrir:0.60+am_michael:0.40",
        "lang": "en-us",
        "speed": 1.0,
    },
}

NUMBER_ALIASES = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "twenty": "20",
    "thirty": "30",
    "forty": "40",
    "fifty": "50",
    "hundred": "100",
    "thousand": "1000",
    "million": "1000000",
    "billion": "1000000000",
}


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "explainer-video"


def normalize_word(w: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]", "", w.lower())
    return NUMBER_ALIASES.get(cleaned, cleaned)


def tokenize_script_words(text: str) -> list[str]:
    """Split spoken text into display word tokens while preserving punctuation."""
    # Split em/en-dashes joined to words into separate spoken units with dash attached to first half
    prepared = re.sub(r"([a-zA-Z0-9])([—–])([a-zA-Z0-9])", r"\1\2 \3", text.strip())
    raw = prepared.split()
    tokens: list[str] = []
    for tok in raw:
        if re.search(r"[a-zA-Z0-9]", tok):
            tokens.append(tok)
        elif tokens and tok in {",", ".", "!", "?", ";", ":", "—", "–", "-"}:
            tokens[-1] = tokens[-1] + tok
    return tokens


def get_audio_duration_ms(path: Path) -> int:
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(res.stdout)
    sec = float(info["format"]["duration"])
    return max(1, int(round(sec * 1000.0)))


def distribute_words_proportionally(
    text: str,
    window_start_ms: int,
    window_end_ms: int,
) -> list[dict[str, Any]]:
    raw_tokens = tokenize_script_words(text)
    if not raw_tokens:
        return []

    total_span = max(len(raw_tokens) * 120, window_end_ms - window_start_ms)
    weights = [max(2.0, len(normalize_word(tok)) + 1.5) for tok in raw_tokens]
    weight_sum = sum(weights)

    cursor = float(window_start_ms)
    out: list[dict[str, Any]] = []
    for tok, w in zip(raw_tokens, weights):
        dur = total_span * (w / weight_sum)
        start = int(round(cursor))
        end = int(round(cursor + dur))
        out.append({"text": tok, "startMs": start, "endMs": max(start + 40, end)})
        cursor += dur
    if out:
        out[-1]["endMs"] = max(out[-1]["startMs"] + 40, window_end_ms)
    return out


def align_script_to_whisper(
    raw_text: str,
    whisper_words: list[dict[str, Any]],
    speech_ms: int,
) -> list[dict[str, Any]]:
    """Map Whisper's measured word timestamps back onto exact script spelling & punctuation."""
    script_tokens = tokenize_script_words(raw_text)
    if not script_tokens:
        return []
    if not whisper_words:
        return distribute_words_proportionally(raw_text, 40, max(160, speech_ms - 60))

    s_norm = [normalize_word(t) for t in script_tokens]
    w_norm = [normalize_word(w["text"]) for w in whisper_words]

    matcher = difflib.SequenceMatcher(None, s_norm, w_norm, autojunk=False)
    matched: list[tuple[int, int] | None] = [None] * len(script_tokens)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                matched[i1 + offset] = (
                    int(whisper_words[j1 + offset]["startMs"]),
                    int(whisper_words[j1 + offset]["endMs"]),
                )
        elif tag == "replace" and (i2 - i1) == (j2 - j1):
            for offset in range(i2 - i1):
                matched[i1 + offset] = (
                    int(whisper_words[j1 + offset]["startMs"]),
                    int(whisper_words[j1 + offset]["endMs"]),
                )

    # Interpolate any unmatched gaps cleanly between matched anchor boundaries
    n = len(script_tokens)
    idx = 0
    while idx < n:
        if matched[idx] is not None:
            idx += 1
            continue
        gap_start = idx
        while idx < n and matched[idx] is None:
            idx += 1
        gap_end = idx

        left_ms = matched[gap_start - 1][1] if gap_start > 0 and matched[gap_start - 1] else 20
        right_ms = (
            matched[gap_end][0]
            if gap_end < n and matched[gap_end]
            else max(left_ms + 120 * (gap_end - gap_start), speech_ms - 40)
        )
        right_ms = max(left_ms + 50 * (gap_end - gap_start), right_ms)
        gap_text = " ".join(script_tokens[gap_start:gap_end])
        sub = distribute_words_proportionally(gap_text, left_ms, right_ms)
        for k, item in enumerate(sub):
            if gap_start + k < gap_end:
                matched[gap_start + k] = (item["startMs"], item["endMs"])

    out: list[dict[str, Any]] = []
    for tok, span in zip(script_tokens, matched):
        s_ms, e_ms = span if span is not None else (0, 120)
        out.append({"text": tok, "startMs": s_ms, "endMs": max(s_ms + 40, e_ms)})
    return out


def align_punctuation(boundary_words: list[dict[str, Any]], raw_text: str) -> list[dict[str, Any]]:
    """Re-attach punctuation from the original script onto Edge WordBoundary tokens."""
    if not boundary_words:
        return boundary_words

    cleaned_raw = tokenize_script_words(raw_text)
    result = [dict(w) for w in boundary_words]
    r_idx = 0
    for w in result:
        wn = normalize_word(w["text"])
        if not wn:
            continue
        for look in range(r_idx, min(len(cleaned_raw), r_idx + 4)):
            rn = normalize_word(cleaned_raw[look])
            if rn == wn or (len(wn) >= 3 and (rn.startswith(wn) or wn.startswith(rn))):
                if rn == wn:
                    w["text"] = cleaned_raw[look]
                    r_idx = look + 1
                break
    return result


class KokoroSession:
    def __init__(self) -> None:
        # Initialize faster-whisper (ctranslate2/MKL) BEFORE numpy/onnxruntime
        from faster_whisper import WhisperModel

        self.whisper = WhisperModel("tiny.en", device="cpu", compute_type="int8")

        import numpy as np
        from kokoro_onnx import Kokoro

        self._np = np
        cache_root = Path(os.environ.get("VIDEO_EXPLAINER_CACHE", Path.home() / ".cache" / "video-explainer"))
        kokoro_dir = cache_root / "kokoro"
        model_path = kokoro_dir / "kokoro-v1.0.onnx"
        voices_path = kokoro_dir / "voices-v1.0.bin"
        if not model_path.exists() or not voices_path.exists():
            raise FileNotFoundError(
                f"Kokoro model weights not found in {kokoro_dir}. Run setup.sh first."
            )
        self.kokoro = Kokoro(str(model_path), str(voices_path))

    def resolve_voice(self, voice_spec: str) -> tuple[Any, str, float]:
        spec = (voice_spec or "kurzgesagt").strip()
        lang = "en-us"
        speed = 1.02

        if spec in KOKORO_PRESETS:
            preset = KOKORO_PRESETS[spec]
            blend_expr = preset["blend"]
            lang = preset["lang"]
            speed = float(preset["speed"])
        else:
            blend_expr = spec

        # Auto-infer British English if blending bm_/bf_ voices
        if "+" in blend_expr or ":" in blend_expr:
            parts = [p.strip() for p in blend_expr.split("+") if p.strip()]
            style_acc = None
            total_w = 0.0
            first_voice = ""
            for p in parts:
                if ":" in p:
                    vname, w_str = p.split(":", 1)
                    weight = float(w_str)
                else:
                    vname, weight = p, 1.0
                vname = vname.strip()
                if not first_voice:
                    first_voice = vname
                vec = self.kokoro.get_voice_style(vname) * weight
                style_acc = vec if style_acc is None else (style_acc + vec)
                total_w += weight
            if style_acc is None or total_w <= 0:
                raise ValueError(f"Invalid Kokoro voice blend: {voice_spec}")
            style_acc = style_acc / total_w
            if first_voice.startswith(("bf_", "bm_")) and spec not in KOKORO_PRESETS:
                lang = "en-gb"
            return style_acc, lang, speed

        # Single named voice (handle Edge voice accidental pass-through gracefully)
        available = set(self.kokoro.get_voices())
        if blend_expr not in available:
            preset = KOKORO_PRESETS["kurzgesagt"]
            return self.resolve_voice(preset["blend"])
        if blend_expr.startswith(("bf_", "bm_")):
            lang = "en-gb"
        return blend_expr, lang, speed

    def synthesize(
        self,
        text: str,
        voice_spec: str,
        rate_str: str,
        out_raw_wav: Path,
    ) -> tuple[list[dict[str, Any]], int]:
        import soundfile as sf

        voice_arg, lang, base_speed = self.resolve_voice(voice_spec)
        # Allow optional "+10%" or "-5%" speed tweak
        speed = base_speed
        m_rate = re.match(r"^([+-]?\d+)%$", rate_str.strip())
        if m_rate:
            pct = int(m_rate.group(1))
            speed = max(0.75, min(1.35, base_speed * (1.0 + pct / 100.0)))

        samples, sr = self.kokoro.create(
            text,
            voice=voice_arg,
            speed=speed,
            lang=lang,
            trim=True,
        )
        samples = self._np.asarray(samples, dtype=self._np.float32)
        sf.write(str(out_raw_wav), samples, sr)
        speech_ms = max(1, int(round((len(samples) / sr) * 1000.0)))

        # Resample 24kHz -> 16kHz in memory to bypass PyAV file decoding
        n16 = max(1, int(round(len(samples) * 16000.0 / sr)))
        samples_16k = self._np.interp(
            self._np.linspace(0, len(samples) - 1, n16),
            self._np.arange(len(samples)),
            samples,
        ).astype(self._np.float32)

        segs, _ = self.whisper.transcribe(samples_16k, word_timestamps=True)
        w_words: list[dict[str, Any]] = []
        for s in segs:
            for wd in s.words or []:
                s_ms = int(round(float(wd.start) * 1000.0))
                e_ms = max(s_ms + 30, int(round(float(wd.end) * 1000.0)))
                w_words.append({"text": wd.word.strip(), "startMs": s_ms, "endMs": e_ms})

        aligned = align_script_to_whisper(text, w_words, speech_ms)
        return aligned, speech_ms


async def synth_edge_tts(
    text: str,
    voice: str,
    rate: str,
    out_mp3: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    import edge_tts

    edge_voice = voice if "Neural" in voice else "en-GB-RyanNeural"
    comm = edge_tts.Communicate(text=text, voice=edge_voice, rate=rate, boundary="WordBoundary")
    word_events: list[dict[str, Any]] = []
    sentence_events: list[dict[str, Any]] = []

    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_ms = int(round(chunk["offset"] / 10000.0))
                dur_ms = max(40, int(round(chunk["duration"] / 10000.0)))
                word_events.append(
                    {"text": chunk["text"], "startMs": start_ms, "endMs": start_ms + dur_ms}
                )
            elif ctype == "SentenceBoundary":
                start_ms = int(round(chunk["offset"] / 10000.0))
                dur_ms = max(100, int(round(chunk["duration"] / 10000.0)))
                sentence_events.append(
                    {"text": chunk["text"], "startMs": start_ms, "endMs": start_ms + dur_ms}
                )
    return word_events, sentence_events


def synth_elevenlabs_tts(text: str, voice_id: str, out_mp3: Path) -> list[dict[str, Any]]:
    """Optional paid ElevenLabs adapter using ELEVENLABS_API_KEY env var."""
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set.")
    vid = voice_id if len(voice_id) >= 12 and voice_id.isalnum() else "pNInz6obpgDQGcFmaJgB"
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps"
    payload = json.dumps(
        {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.35},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    audio_b64 = data["audio_base64"]
    out_mp3.write_bytes(base64.b64decode(audio_b64))

    align = data.get("alignment") or {}
    chars = align.get("characters", [])
    starts = align.get("character_start_times_seconds", [])
    ends = align.get("character_end_times_seconds", [])
    words: list[dict[str, Any]] = []
    cur = ""
    cur_s = None
    cur_e = 0.0
    for ch, s_t, e_t in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append(
                    {
                        "text": cur,
                        "startMs": int(round(cur_s * 1000.0)),
                        "endMs": int(round(cur_e * 1000.0)),
                    }
                )
                cur = ""
                cur_s = None
        else:
            if cur_s is None:
                cur_s = s_t
            cur += ch
            cur_e = e_t
    if cur and cur_s is not None:
        words.append(
            {
                "text": cur,
                "startMs": int(round(cur_s * 1000.0)),
                "endMs": int(round(cur_e * 1000.0)),
            }
        )
    return words


def synthesize_scene(
    text: str,
    voice: str,
    rate: str,
    engine: str,
    kokoro_session: KokoroSession | None,
    scene_audio_raw: Path,
    scene_wav_48k: Path,
) -> tuple[list[dict[str, Any]], int, str]:
    used_engine = ""
    aligned: list[dict[str, Any]] = []

    if engine == "elevenlabs":
        raw_mp3 = scene_audio_raw.with_suffix(".mp3")
        raw_words = synth_elevenlabs_tts(text, voice, raw_mp3)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_mp3), "-ar", "48000", "-ac", "2", str(scene_wav_48k)],
            capture_output=True,
            check=True,
        )
        speech_ms = get_audio_duration_ms(scene_wav_48k)
        aligned = (
            align_punctuation(raw_words, text)
            if raw_words
            else distribute_words_proportionally(text, 40, max(160, speech_ms - 60))
        )
        used_engine = "elevenlabs"

    if not used_engine and engine in ("auto", "kokoro") and kokoro_session is not None:
        try:
            raw_wav = scene_audio_raw.with_suffix(".raw.wav")
            aligned, speech_ms = kokoro_session.synthesize(text, voice, rate, raw_wav)
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(raw_wav), "-ar", "48000", "-ac", "2", str(scene_wav_48k)],
                capture_output=True,
                check=True,
            )
            speech_ms = get_audio_duration_ms(scene_wav_48k)
            used_engine = "kokoro"
        except Exception as exc:
            if engine == "kokoro":
                raise RuntimeError(f"Kokoro TTS failed: {exc}") from exc
            print(f"Warning: Kokoro TTS failed ({exc}); falling back to edge-tts...", file=sys.stderr)

    if not used_engine and engine in ("auto", "edge"):
        raw_mp3 = scene_audio_raw.with_suffix(".mp3")
        word_events, sentence_events = asyncio.run(
            synth_edge_tts(text=text, voice=voice, rate=rate, out_mp3=raw_mp3)
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_mp3), "-ar", "48000", "-ac", "2", str(scene_wav_48k)],
            capture_output=True,
            check=True,
        )
        speech_ms = get_audio_duration_ms(scene_wav_48k)
        if word_events:
            aligned = align_punctuation(word_events, text)
        elif sentence_events:
            aligned = []
            for s in sentence_events:
                aligned.extend(distribute_words_proportionally(s["text"], s["startMs"], s["endMs"]))
            aligned = align_punctuation(aligned, text)
        else:
            aligned = distribute_words_proportionally(text, 40, max(160, speech_ms - 60))
        used_engine = "edge"

    if not used_engine:
        raise RuntimeError("No TTS engine succeeded (Kokoro / Edge / ElevenLabs).")

    # Clamp word timings strictly within [0, speech_ms] and monotonic
    prev_start = 0
    for w in aligned:
        s = max(prev_start, min(max(0, speech_ms - 30), int(w["startMs"])))
        e = max(s + 30, min(speech_ms, int(w["endMs"])))
        w["startMs"] = s
        w["endMs"] = e
        prev_start = s

    return aligned, speech_ms, used_engine


def write_silence_wav(path: Path, duration_ms: int, sample_rate: int = 48000) -> None:
    frames = int(round((duration_ms / 1000.0) * sample_rate))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00" * (frames * 4))


def concat_wavs(parts: list[Path], out_wav: Path) -> None:
    cmd = ["ffmpeg", "-y"]
    for p in parts:
        cmd.extend(["-i", str(p)])
    streams = "".join(f"[{i}:a]" for i in range(len(parts)))
    cmd.extend(
        [
            "-filter_complex",
            f"{streams}concat=n={len(parts)}:v=0:a=1[outa]",
            "-map",
            "[outa]",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(out_wav),
        ]
    )
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg concat failed:\n{res.stderr}")


def format_srt_time(ms: int) -> str:
    ms = max(0, int(ms))
    hours = ms // 3_600_000
    rem = ms % 3_600_000
    mins = rem // 60_000
    rem = rem % 60_000
    secs = rem // 1000
    millis = rem % 1000
    return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def build_srt(words: list[dict[str, Any]]) -> str:
    """Group word timestamps into readable 1-2 line SRT cues (~42 chars/line)."""
    if not words:
        return ""

    blocks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    cur_chars = 0

    for w in words:
        txt = w["text"].strip()
        projected = cur_chars + (1 if cur else 0) + len(txt)
        gap_ms = (w["startMs"] - cur[-1]["endMs"]) if cur else 0
        span_ms = (w["endMs"] - cur[0]["startMs"]) if cur else 0

        if cur and (projected > 64 or len(cur) >= 9 or gap_ms > 500 or span_ms > 3200):
            blocks.append(cur)
            cur = [w]
            cur_chars = len(txt)
        else:
            cur.append(w)
            cur_chars = projected

    if cur:
        blocks.append(cur)

    srt_lines: list[str] = []
    for idx, blk in enumerate(blocks, start=1):
        start_ms = blk[0]["startMs"]
        end_ms = blk[-1]["endMs"] + 120
        if idx < len(blocks):
            end_ms = min(end_ms, blocks[idx][0]["startMs"] - 20)
        end_ms = max(start_ms + 200, end_ms)

        joined = " ".join(x["text"].strip() for x in blk)
        if len(joined) > 38 and len(blk) >= 4:
            best_split = len(blk) // 2
            best_diff = 10**9
            for split in range(1, len(blk)):
                l1 = " ".join(x["text"].strip() for x in blk[:split])
                l2 = " ".join(x["text"].strip() for x in blk[split:])
                diff = abs(len(l1) - len(l2))
                if len(l1) <= 42 and len(l2) <= 42 and diff < best_diff:
                    best_diff = diff
                    best_split = split
            line1 = " ".join(x["text"].strip() for x in blk[:best_split])
            line2 = " ".join(x["text"].strip() for x in blk[best_split:])
            body = f"{line1}\n{line2}"
        else:
            body = joined

        srt_lines.append(f"{idx}\n{format_srt_time(start_ms)} --> {format_srt_time(end_ms)}\n{body}\n")

    return "\n".join(srt_lines)


def resolve_sfx_list(
    sfx_specs: list[dict[str, Any]],
    words: list[dict[str, Any]],
    scene_start_ms: int,
    fps: int,
) -> list[dict[str, Any]]:
    resolved: list[dict[str, Any]] = []
    for spec in sfx_specs:
        sfx_type = str(spec.get("type", "pop"))
        time_ms = scene_start_ms
        if "atOffsetMs" in spec:
            time_ms = scene_start_ms + int(spec["atOffsetMs"])
        elif "onWord" in spec:
            needle = normalize_word(str(spec["onWord"]))
            match = next((w for w in words if needle and needle in normalize_word(w["text"])), None)
            if match is not None:
                time_ms = int(match["startMs"])
        resolved.append(
            {
                "timeMs": max(0, time_ms),
                "frame": int(round((max(0, time_ms) / 1000.0) * fps)),
                "type": sfx_type,
            }
        )
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize expressive narration & word timings.")
    parser.add_argument("--storyboard", required=True, help="Path to storyboard.json")
    parser.add_argument("--out-dir", required=True, help="Directory for audio & timing artifacts")
    parser.add_argument(
        "--engine",
        choices=["auto", "kokoro", "edge", "elevenlabs"],
        default="auto",
        help="TTS engine (default: auto -> Kokoro-82M first, fallback edge)",
    )
    parser.add_argument(
        "--voice",
        default=None,
        help="Voice preset (kurzgesagt, warm-storyteller, bold-cinematic), Kokoro blend, or voice ID",
    )
    parser.add_argument("--rate", default="+0%", help='Speaking rate adjustment, e.g. "+5%%"')
    parser.add_argument(
        "--pause-ms",
        type=int,
        default=360,
        help="Pause between scenes in ms (default: 360)",
    )
    args = parser.parse_args()

    storyboard_path = Path(args.storyboard).resolve()
    out_dir = Path(args.out_dir).resolve()
    scenes_audio_dir = out_dir / "scene_audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes_audio_dir.mkdir(parents=True, exist_ok=True)

    sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
    scenes_in = sb.get("scenes", [])
    if not scenes_in:
        raise ValueError("Storyboard has no scenes.")

    title = str(sb.get("title", "Explainer Video"))
    slug = str(sb.get("slug") or slugify(title))
    fps = int(sb.get("fps", 30))
    voice = args.voice or str(sb.get("voice") or "kurzgesagt")
    rate = str(sb.get("rate") or args.rate)

    kokoro_session: KokoroSession | None = None
    if args.engine in ("auto", "kokoro"):
        try:
            kokoro_session = KokoroSession()
        except Exception as exc:
            if args.engine == "kokoro":
                raise
            print(f"Note: Kokoro unavailable ({exc}); using edge-tts fallback.", file=sys.stderr)

    concat_parts: list[Path] = []
    manifest_scenes: list[dict[str, Any]] = []
    all_words: list[dict[str, Any]] = []
    captions: list[dict[str, Any]] = []

    cursor_ms = 0
    used_engines: set[str] = set()

    for idx, sc in enumerate(scenes_in):
        sc_id = str(sc.get("id") or f"scene_{idx+1}")
        chapter = str(sc.get("chapter") or sc_id.replace("-", " ").title())
        narration = str(sc.get("narration") or "").strip()
        if not narration:
            raise ValueError(f"Scene '{sc_id}' has empty narration.")

        raw_stub = scenes_audio_dir / f"scene_{idx:02d}_{sc_id}"
        wav_file = scenes_audio_dir / f"scene_{idx:02d}_{sc_id}.wav"

        local_words, speech_ms, eng = synthesize_scene(
            text=narration,
            voice=voice,
            rate=rate,
            engine=args.engine,
            kokoro_session=kokoro_session,
            scene_audio_raw=raw_stub,
            scene_wav_48k=wav_file,
        )
        used_engines.add(eng)
        concat_parts.append(wav_file)

        is_last = idx == len(scenes_in) - 1
        pad_ms = 900 if is_last else max(0, args.pause_ms)
        if pad_ms > 0:
            pad_file = scenes_audio_dir / f"pad_{idx:02d}.wav"
            write_silence_wav(pad_file, pad_ms)
            concat_parts.append(pad_file)

        scene_start_ms = cursor_ms
        scene_duration_ms = speech_ms + pad_ms
        scene_end_ms = scene_start_ms + scene_duration_ms
        start_frame = int(round((scene_start_ms / 1000.0) * fps))

        global_words: list[dict[str, Any]] = []
        for w in local_words:
            g_start = scene_start_ms + w["startMs"]
            g_end = scene_start_ms + w["endMs"]
            entry = {
                "text": w["text"],
                "startMs": g_start,
                "endMs": g_end,
                "localStartMs": w["startMs"],
                "localEndMs": w["endMs"],
                "localStartFrame": int(round((w["startMs"] / 1000.0) * fps)),
                "globalStartFrame": int(round((g_start / 1000.0) * fps)),
            }
            global_words.append(entry)
            all_words.append(entry)

            cap_text = w["text"].strip() if len(captions) == 0 else f" {w['text'].strip()}"
            captions.append(
                {
                    "text": cap_text,
                    "startMs": g_start,
                    "endMs": g_end,
                    "timestampMs": int(round((g_start + g_end) / 2.0)),
                    "confidence": None,
                }
            )

        resolved_sfx = resolve_sfx_list(
            sc.get("sfx", []),
            words=global_words,
            scene_start_ms=scene_start_ms,
            fps=fps,
        )

        manifest_scenes.append(
            {
                "id": sc_id,
                "chapter": chapter,
                "narration": narration,
                "startMs": scene_start_ms,
                "endMs": scene_end_ms,
                "durationMs": scene_duration_ms,
                "speechDurationMs": speech_ms,
                "startFrame": start_frame,
                "durationFrames": 0,
                "words": global_words,
                "resolvedSfx": resolved_sfx,
            }
        )
        cursor_ms = scene_end_ms

    narration_wav = out_dir / "narration.wav"
    concat_wavs(concat_parts, narration_wav)
    actual_total_ms = get_audio_duration_ms(narration_wav)
    total_frames = max(1, int(math.ceil((actual_total_ms / 1000.0) * fps)))

    for i, sc in enumerate(manifest_scenes):
        next_start = manifest_scenes[i + 1]["startFrame"] if i + 1 < len(manifest_scenes) else total_frames
        sc["durationFrames"] = max(1, next_start - sc["startFrame"])
        if i == len(manifest_scenes) - 1:
            sc["endMs"] = actual_total_ms
            sc["durationMs"] = max(1, actual_total_ms - sc["startMs"])

    manifest = {
        "title": title,
        "slug": slug,
        "fps": fps,
        "voice": voice,
        "enginesUsed": sorted(used_engines),
        "totalDurationMs": actual_total_ms,
        "totalFrames": total_frames,
        "scenes": manifest_scenes,
    }

    manifest_path = out_dir / "timing_manifest.json"
    captions_path = out_dir / "captions.json"
    srt_path = out_dir / f"{slug}.srt"

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    captions_path.write_text(json.dumps(captions, indent=2), encoding="utf-8")
    srt_path.write_text(build_srt(all_words), encoding="utf-8")

    print(
        json.dumps(
            {
                "narrationWav": str(narration_wav),
                "timingManifest": str(manifest_path),
                "captionsJson": str(captions_path),
                "srtFile": str(srt_path),
                "totalDurationMs": actual_total_ms,
                "totalFrames": total_frames,
                "wordCount": len(all_words),
                "enginesUsed": sorted(used_engines),
                "voice": voice,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
