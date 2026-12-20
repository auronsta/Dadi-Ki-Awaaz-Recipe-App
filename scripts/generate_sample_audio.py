#!/usr/bin/env python3
"""Generate offline Gajar ka Halwa Hinglish demo audio and timestamp-aligned JSON samples."""

from __future__ import annotations

import array
import json
import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = ROOT / "samples"
PUBLIC_SAMPLES_DIR = ROOT / "frontend" / "public" / "samples"
SAMPLE_RATE = 22050
PAUSE_MS = 350
VOICE = "Lekha"

# Each segment pairs natural Devanagari speech for macOS Lekha with romanized Hinglish for the transcript.
SEGMENTS = [
    {
        "id": "intro",
        "say": "नमस्ते बेटा! आज सर्दियों का असली गाजर का हलवा बनाते हैं। इसके लिए एक किलो लाल गाजर धोकर कद्दूकस कर लो।",
        "hinglish": "Namaste beta! Aaj sardiyon ka asli gajar ka halwa banate hain. Iske liye ek kilo laal gajar dhokar kaddukas kar lo.",
        "english": "Hello dear! Today we are making real winter gajar ka halwa. Wash and grate one kilo of red carrots.",
        "cues": [{"type": "look", "text": "Use deep red winter carrots, grated coarsely so they hold texture."}],
        "timer_seconds": None,
        "ingredients": [
            {
                "name": "Red winter carrots (gaajar)",
                "spoken_phrase": "ek kilo laal gajar",
                "estimated_amount": {"low": 950, "high": 1050, "unit": "g"},
                "confidence": 0.95,
            }
        ],
    },
    {
        "id": "ghee",
        "say": "अब भारी तले की कड़ाही गरम करो और उसमें थोड़ा सा देसी घी डालो। घी पिघलकर हल्की खुशबू देने लगे तो समझो तैयार है।",
        "hinglish": "Ab bhaari tale ki kadhai garam karo aur usmein thoda sa desi ghee dalo. Ghee pighalkar halki khushboo dene lage to samjho taiyaar hai.",
        "english": "Heat a heavy-bottomed kadhai and add a little desi ghee. It is ready when melted and lightly fragrant.",
        "cues": [
            {"type": "smell", "text": "Wait for a warm, nutty aroma from the melted ghee."},
            {"type": "sound", "text": "Ghee should shimmer quietly, not smoke or crackle loudly."},
        ],
        "timer_seconds": 60,
        "ingredients": [
            {
                "name": "Desi ghee",
                "spoken_phrase": "thoda sa desi ghee",
                "estimated_amount": {"low": 2, "high": 4, "unit": "tbsp"},
                "confidence": 0.45,
            }
        ],
    },
    {
        "id": "saute",
        "say": "इसमें कद्दूकस की हुई गाजर डालकर आठ से दस मिनट धीमी आंच पर भूनो, जब तक कच्ची महक चली जाए और रंग हल्का चमकीला हो जाए।",
        "hinglish": "Ismein kaddukas ki hui gajar daalkar 8 se 10 minute dheemi aanch par bhoono, jab tak kacchi mehak chali jaaye aur rang halka chamkila ho jaaye.",
        "english": "Add the grated carrots and sauté on low-medium heat for 8 to 10 minutes until the raw smell fades and the colour turns glossy.",
        "cues": [
            {"type": "look", "text": "Carrots turn a glossy, deeper orange-red and shrink slightly."},
            {"type": "smell", "text": "The raw earthy carrot smell fades into a sweet cooked aroma."},
        ],
        "timer_seconds": 540,
        "ingredients": [],
    },
    {
        "id": "milk",
        "say": "अब इसमें पूरा दो गिलास फुल क्रीम दूध डालो और उबाल आने दो। फिर आंच धीमी करके बीस मिनट पकाओ, बीच बीच में चलाते रहना।",
        "hinglish": "Ab ismein poora do glass full cream doodh dalo aur ubaal aane do. Phir aanch dheemi karke 20 minute pakao, beech beech mein chalate rehna.",
        "english": "Pour in two full glasses of full-cream milk and bring to a boil. Simmer on low for 20 minutes, stirring occasionally.",
        "cues": [
            {"type": "look", "text": "Cook until the milk reduces almost completely and looks thick around the edges."},
            {"type": "sound", "text": "Simmer drops from a rolling boil to soft, slow bubbles."},
        ],
        "timer_seconds": 1200,
        "ingredients": [
            {
                "name": "Full-cream milk (doodh)",
                "spoken_phrase": "do glass full cream doodh",
                "estimated_amount": {"low": 500, "high": 600, "unit": "ml"},
                "confidence": 0.72,
            }
        ],
    },
    {
        "id": "sugar",
        "say": "जब दूध सूखने लगे, तब अंदाज़ से चीनी डालो और अच्छे से मिलाओ। पांच मिनट और पकाओ जब तक गाजर हाथ से दबाने पर मुलायम लगे।",
        "hinglish": "Jab doodh sookhne lage, tab andaaz se cheeni dalo aur acche se milao. 5 minute aur pakao jab tak gajar haath se dabane par mulayam lage.",
        "english": "Once the milk has nearly dried up, add sugar to taste and mix well. Cook 5 more minutes until the carrots feel soft when pressed.",
        "cues": [
            {"type": "touch", "text": "Press a cooled strand between fingers—it should mash easily without crunch."},
            {"type": "look", "text": "Sugar briefly loosens the halwa before turning it rich and shiny."},
        ],
        "timer_seconds": 300,
        "ingredients": [
            {
                "name": "Sugar (cheeni)",
                "spoken_phrase": "andaaz se cheeni",
                "estimated_amount": {"low": 80, "high": 150, "unit": "g"},
                "confidence": 0.35,
            }
        ],
    },
    {
        "id": "finish",
        "say": "आखिर में एक मुट्ठी भुने हुए काजू बादाम और चुटकी भर इलायची पाउडर डालो। दो मिनट चलाओ, घी किनारे छोड़ दे तो गरमा गरम परोसो।",
        "hinglish": "Aakhir mein ek mutthi bhune hue kaju badaam aur chutki bhar elaichi powder dalo. Do minute chalao, ghee kinaare chhod de to garma garam paroso.",
        "english": "Finish with a handful of roasted cashews and almonds plus a pinch of cardamom powder. Stir for 2 minutes until ghee separates at the edges, then serve hot.",
        "cues": [
            {"type": "look", "text": "Tiny beads of ghee glisten along the edges of the kadhai."},
            {"type": "smell", "text": "Fresh cardamom aroma rises immediately as you stir it in."},
        ],
        "timer_seconds": 120,
        "ingredients": [
            {
                "name": "Roasted cashews & almonds (kaju badaam)",
                "spoken_phrase": "ek mutthi bhune hue kaju badaam",
                "estimated_amount": {"low": 25, "high": 40, "unit": "g"},
                "confidence": 0.52,
            },
            {
                "name": "Cardamom powder (elaichi)",
                "spoken_phrase": "chutki bhar elaichi powder",
                "estimated_amount": {"low": 0.25, "high": 0.5, "unit": "tsp"},
                "confidence": 0.55,
            },
        ],
    },
]


def read_wav_frames(path: Path) -> tuple[bytes, int]:
    with wave.open(str(path), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == SAMPLE_RATE
        frames = wf.readframes(wf.getnframes())
        duration_ms = round(wf.getnframes() * 1000 / SAMPLE_RATE)
        return frames, duration_ms


def synthesize_segments() -> tuple[list[dict], list[dict], list[dict], Path]:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    pause_frames = b"\x00\x00" * int(SAMPLE_RATE * PAUSE_MS / 1000)
    all_frames = bytearray()
    cursor_ms = 0

    transcript_items: list[dict] = []
    full_transcript_parts: list[str] = []
    steps: list[dict] = []
    ingredients: list[dict] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for idx, seg in enumerate(SEGMENTS, start=1):
            aiff_path = tmp_path / f"{idx}.aiff"
            wav_path = tmp_path / f"{idx}.wav"
            subprocess.run(
                ["say", "-v", VOICE, "-r", "165", "-o", str(aiff_path), seg["say"]],
                check=True,
            )
            subprocess.run(
                [
                    "afconvert",
                    "-f",
                    "WAVE",
                    "-d",
                    f"LEI16@{SAMPLE_RATE}",
                    "-c",
                    "1",
                    str(aiff_path),
                    str(wav_path),
                ],
                check=True,
            )
            frames, duration_ms = read_wav_frames(wav_path)
            start_ms = cursor_ms
            end_ms = start_ms + duration_ms

            all_frames.extend(frames)
            if idx < len(SEGMENTS):
                all_frames.extend(pause_frames)
                cursor_ms = end_ms + PAUSE_MS
            else:
                cursor_ms = end_ms

            words = seg["hinglish"].split()
            word_weights = [max(len(w.strip(".,!?-")), 1) for w in words]
            total_weight = sum(word_weights)
            w_cursor = start_ms
            for w_idx, (word, weight) in enumerate(zip(words, word_weights)):
                clean = word.strip(".,!?")
                punct = word[len(clean) :] if word.startswith(clean) else ""
                w_dur = (
                    end_ms - w_cursor
                    if w_idx == len(words) - 1
                    else max(60, round(duration_ms * weight / total_weight))
                )
                w_end = min(end_ms, w_cursor + w_dur)
                transcript_items.append(
                    {
                        "type": "pronunciation",
                        "start_time": f"{w_cursor / 1000:.2f}",
                        "end_time": f"{w_end / 1000:.2f}",
                        "alternatives": [{"confidence": "0.94", "content": clean}],
                    }
                )
                if punct:
                    transcript_items.append(
                        {
                            "type": "punctuation",
                            "alternatives": [{"confidence": "1.0", "content": punct}],
                        }
                    )
                w_cursor = w_end

            full_transcript_parts.append(seg["hinglish"])

            steps.append(
                {
                    "order": idx,
                    "instruction_en": seg["english"],
                    "instruction_hinglish": seg["hinglish"],
                    "cues": seg["cues"],
                    "timer_seconds": seg["timer_seconds"],
                    "audio_start_ms": start_ms,
                    "audio_end_ms": end_ms,
                }
            )

            for ing in seg["ingredients"]:
                ingredients.append(
                    {
                        **ing,
                        "needs_confirmation": ing["confidence"] < 0.6,
                        "audio_start_ms": start_ms,
                        "audio_end_ms": end_ms,
                    }
                )

        combined_wav = tmp_path / "combined.wav"
        with wave.open(str(combined_wav), "wb") as out_wf:
            out_wf.setnchannels(1)
            out_wf.setsampwidth(2)
            out_wf.setframerate(SAMPLE_RATE)
            out_wf.writeframes(bytes(all_frames))

        # Sanity-check audio is not silent.
        samples = array.array("h", all_frames)
        rms = math.sqrt(sum(s * s for s in samples[::10]) / max(len(samples[::10]), 1))
        assert rms > 50, f"Generated audio appears silent (rms={rms})"

        m4a_path = PUBLIC_SAMPLES_DIR / "gajar-ka-halwa.m4a"
        subprocess.run(
            [
                "afconvert",
                "-f",
                "m4af",
                "-d",
                "aac",
                "-b",
                "48000",
                str(combined_wav),
                str(m4a_path),
            ],
            check=True,
        )

    return transcript_items, full_transcript_parts, steps, ingredients, m4a_path


def main() -> None:
    transcript_items, full_parts, steps, ingredients, m4a_path = synthesize_segments()

    transcript = {
        "jobName": "dadi-sample-gajar-ka-halwa",
        "accountId": "000000000000",
        "status": "COMPLETED",
        "results": {
            "language_code": "hi-IN",
            "transcripts": [{"transcript": " ".join(full_parts)}],
            "items": transcript_items,
        },
    }

    recipe = {
        "title": "Dadi's Gajar ka Halwa",
        "servings_guess": "4–6 bowls",
        "ingredients": ingredients,
        "steps": steps,
        "ask_dadi_message": (
            "Namaste Dadi! Aapki Gajar ka Halwa recording se recipe likh li hai, "
            "bas 4 chhoti cheezein confirm karni thi:\n"
            "1. 'Thoda sa desi ghee' — lagbhag 2 ya 4 bade chammach?\n"
            "2. 'Andaaz se cheeni' — 1 kilo gajar ke liye aadha cup ya thodi zyada?\n"
            "3. 'Ek mutthi kaju badaam' — kitne gram ya kitni mutthi dalu, aur kishmish bhi dalni hai kya?\n"
            "4. 'Chutki bhar elaichi' — aadha chhota chammach kaafi hoga kya?\n"
            "Bata do to aapke jaisa perfect halwa banau!"
        ),
    }

    transcript_path = SAMPLES_DIR / "gajar-ka-halwa-transcript.json"
    recipe_path = SAMPLES_DIR / "gajar-ka-halwa-recipe.json"
    transcript_path.write_text(json.dumps(transcript, indent=2, ensure_ascii=False) + "\n")
    recipe_path.write_text(json.dumps(recipe, indent=2, ensure_ascii=False) + "\n")
    shutil.copy2(recipe_path, PUBLIC_SAMPLES_DIR / "gajar-ka-halwa-recipe.json")

    total_s = steps[-1]["audio_end_ms"] / 1000
    print(f"Generated {m4a_path} ({m4a_path.stat().st_size // 1024} KB, {total_s:.1f}s)")
    print(f"Wrote {transcript_path} ({len(transcript_items)} items)")
    print(f"Wrote {recipe_path} ({len(ingredients)} ingredients, {len(steps)} steps)")


if __name__ == "__main__":
    main()
