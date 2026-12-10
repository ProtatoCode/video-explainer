#!/usr/bin/env python3
"""Audio-first narration & word-level timing synthesizer for VideoExplainer.

Zero API billing: uses edge-tts (default free neural voices + WordBoundary
timings) with optional local offline fallback (kokoro-onnx / espeak-ng),
measures exact per-scene clip durations with ffprobe, and emits:
  - narration.wav
  - timing_manifest.json
  - captions.json (@remotion/captions Caption[] format)
  - <slug>.srt
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "explainer-video"


def normalize_word(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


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
    raw_tokens = [t for t in text.strip().split() if t and re.search(r"[a-zA-Z0-9]", t)]
    if not raw_tokens:
        raw_tokens = [t for t in text.strip().split() if t]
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


def align_punctuation(boundary_words: list[dict[str, Any]], raw_text: str) -> list[dict[str, Any]]:
    """Re-attach punctuation from the original script onto WordBoundary tokens."""
    if not boundary_words:
        return boundary_words

    raw_tokens = raw_text.strip().split()
    cleaned_raw: list[str] = []
    for tok in raw_tokens:
        if re.search(r"[a-zA-Z0-9]", tok):
            cleaned_raw.append(tok)
        elif cleaned_raw and tok in {",", ".", "!", "?", ";", ":", "—", "–", "-"}:
            # Attach trailing punctuation if space-separated
            cleaned_raw[-1] = cleaned_raw[-1] + tok

    result = [dict(w) for w in boundary_words]
    r_idx = 0
    for w in result:
        wn = normalize_word(w["text"])
        if not wn:
            continue
        # Look ahead a few tokens for matching word to copy exact casing/punctuation
        for look in range(r_idx, min(len(cleaned_raw), r_idx + 4)):
            rn = normalize_word(cleaned_raw[look])
            if rn == wn or (len(wn) >= 3 and (rn.startswith(wn) or wn.startswith(rn))):
                if rn == wn:
                    w["text"] = cleaned_raw[look]
                    r_idx = look + 1
                break
    return result


async def synth_edge_tts(
    text: str,
    voice: str,
    rate: str,
    out_mp3: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, boundary="WordBoundary")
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
                    {
                        "text": chunk["text"],
                        "startMs": start_ms,
                        "endMs": start_ms + dur_ms,
                    }
                )
            elif ctype == "SentenceBoundary":
                start_ms = int(round(chunk["offset"] / 10000.0))
                dur_ms = max(100, int(round(chunk["duration"] / 10000.0)))
                sentence_events.append(
                    {
                        "text": chunk["text"],
                        "startMs": start_ms,
                        "endMs": start_ms + dur_ms,
                    }
                )
    return word_events, sentence_events


def synth_kokoro_tts(text: str, out_wav: Path, voice: str = "af_heart") -> None:
    """Optional offline TTS via kokoro-onnx if installed + model cached."""
    import soundfile as sf  # type: ignore
    from kokoro_onnx import Kokoro  # type: ignore

    cache_dir = Path.home() / ".cache" / "video-explainer" / "kokoro"
    model_path = cache_dir / "kokoro-v1.0.onnx"
    voices_path = cache_dir / "voices-v1.0.bin"
    if not model_path.exists() or not voices_path.exists():
        raise FileNotFoundError(
            f"Kokoro models not found in {cache_dir}. Download kokoro-v1.0.onnx and voices-v1.0.bin there."
        )
    kokoro = Kokoro(str(model_path), str(voices_path))
    samples, sample_rate = kokoro.create(text, voice=voice, speed=1.0, lang="en-us")
    sf.write(str(out_wav), samples, sample_rate)


def synth_espeak_fallback(text: str, out_wav: Path) -> None:
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if not espeak:
        raise RuntimeError("Neither edge-tts, kokoro-onnx, nor espeak-ng is available.")
    subprocess.run([espeak, "-w", str(out_wav), text], check=True)


def synthesize_scene(
    text: str,
    voice: str,
    rate: str,
    engine: str,
    scene_audio_raw: Path,
    scene_wav_48k: Path,
) -> tuple[list[dict[str, Any]], int, str]:
    used_engine = engine
    word_events: list[dict[str, Any]] = []
    sentence_events: list[dict[str, Any]] = []

    if engine in ("auto", "edge"):
        try:
            word_events, sentence_events = asyncio.run(
                synth_edge_tts(text=text, voice=voice, rate=rate, out_mp3=scene_audio_raw)
            )
            used_engine = "edge"
        except Exception as exc:
            if engine == "edge":
                raise RuntimeError(f"edge-tts failed: {exc}") from exc
            print(f"Warning: edge-tts failed ({exc}); trying offline fallback...", file=sys.stderr)

    if used_engine != "edge":
        try:
            synth_kokoro_tts(text=text, out_wav=scene_audio_raw)
            used_engine = "kokoro"
        except Exception as k_exc:
            if engine == "kokoro":
                raise RuntimeError(f"kokoro-onnx failed: {k_exc}") from k_exc
            synth_espeak_fallback(text=text, out_wav=scene_audio_raw)
            used_engine = "espeak"

    # Normalize each scene clip to 48kHz stereo WAV
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(scene_audio_raw),
            "-ar",
            "48000",
            "-ac",
            "2",
            str(scene_wav_48k),
        ],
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
        lead_pad = min(80, speech_ms // 10)
        tail_pad = min(100, speech_ms // 10)
        aligned = distribute_words_proportionally(text, lead_pad, max(lead_pad + 100, speech_ms - tail_pad))

    # Clamp word timings strictly within [0, speech_ms] and monotonic
    prev_start = 0
    for w in aligned:
        s = max(prev_start, min(speech_ms - 30, int(w["startMs"])))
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

        if cur and (projected > 74 or len(cur) >= 12 or gap_ms > 550 or span_ms > 3800):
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

        # Balance into max 2 lines (~42 chars)
        joined = " ".join(x["text"].strip() for x in blk)
        if len(joined) > 40 and len(blk) >= 4:
            best_split = len(blk) // 2
            best_diff = 10**9
            for split in range(1, len(blk)):
                l1 = " ".join(x["text"].strip() for x in blk[:split])
                l2 = " ".join(x["text"].strip() for x in blk[split:])
                diff = abs(len(l1) - len(l2))
                if len(l1) <= 44 and len(l2) <= 44 and diff < best_diff:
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
    parser = argparse.ArgumentParser(description="Synthesize audio-first narration & word timings.")
    parser.add_argument("--storyboard", required=True, help="Path to storyboard.json")
    parser.add_argument("--out-dir", required=True, help="Directory for audio & timing artifacts")
    parser.add_argument(
        "--engine",
        choices=["auto", "edge", "kokoro"],
        default="auto",
        help="TTS engine (default: auto)",
    )
    parser.add_argument(
        "--voice",
        default=None,
        help="Override voice (default: storyboard.voice or en-US-AndrewMultilingualNeural)",
    )
    parser.add_argument("--rate", default="+0%", help='Speaking rate adjustment, e.g. "+5%%"')
    parser.add_argument(
        "--pause-ms",
        type=int,
        default=450,
        help="Pause between scenes in ms (default: 450)",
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
    voice = args.voice or str(sb.get("voice") or "en-US-AndrewMultilingualNeural")
    rate = str(sb.get("rate") or args.rate)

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

        raw_file = scenes_audio_dir / f"scene_{idx:02d}_{sc_id}.mp3"
        wav_file = scenes_audio_dir / f"scene_{idx:02d}_{sc_id}.wav"

        local_words, speech_ms, eng = synthesize_scene(
            text=narration,
            voice=voice,
            rate=rate,
            engine=args.engine,
            scene_audio_raw=raw_file,
            scene_wav_48k=wav_file,
        )
        used_engines.add(eng)
        concat_parts.append(wav_file)

        # Trailing silence pad (longer after final scene for clean end card)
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

            # @remotion/captions Caption[] format: prefix every word after the first with a leading space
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
                "durationFrames": 0,  # filled cleanly below so frames tile with zero gaps
                "words": global_words,
                "resolvedSfx": resolved_sfx,
            }
        )
        cursor_ms = scene_end_ms

    narration_wav = out_dir / "narration.wav"
    concat_wavs(concat_parts, narration_wav)
    actual_total_ms = get_audio_duration_ms(narration_wav)
    total_frames = max(1, int(math.ceil((actual_total_ms / 1000.0) * fps)))

    # Ensure scene startFrame + durationFrames tile [0, total_frames) contiguously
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
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
