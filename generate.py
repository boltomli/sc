#!/usr/bin/env python3
"""
Text to SuperCollider Soundscape Generator

Reads a text file and generates SuperCollider code that creates
a musical soundscape based on the text's characteristics.

Features match the HTML version: scales, key, BPM, swing, energy,
melody, bass, drum patterns, and ambient pad.

Usage:
    python generate.py <text_file_path> [output.scd]
"""

import sys
import os
import re


def read_text(file_path: str) -> str:
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()


def hash_str(s: str) -> int:
    h = 0
    for ch in s:
        h = ((h << 5) - h + ord(ch)) & 0xFFFFFFFF
    return abs(h)


def split_text_into_chunks(text: str, max_chars: int = 800, max_sentences: int = 8) -> list:
    """Split text into chunks by paragraph → sentence → char count fallback."""
    text = text.strip()
    if not text:
        return []

    # Step 1: Try splitting by paragraphs (double newline)
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]

    # Step 2: Merge short paragraphs (< 80 chars) into neighbors
    merged = []
    for para in paragraphs:
        if len(para) < 80 and merged:
            merged[-1] += '\n' + para
        else:
            merged.append(para)

    # Step 3: If any paragraph is too long, split by sentences
    chunks = []
    for para in merged:
        if len(para) <= max_chars:
            chunks.append(para)
            continue
        sentences = re.split(r'(?<=[.!?。！？])\s*', para)
        sentences = [s.strip() for s in sentences if s.strip()]
        buf = ''
        sent_count = 0
        for sent in sentences:
            if len(buf) + len(sent) > max_chars or sent_count >= max_sentences:
                if buf:
                    chunks.append(buf.strip())
                buf = sent
                sent_count = 1
            else:
                buf += (' ' if buf else '') + sent
                sent_count += 1
        if buf:
            chunks.append(buf.strip())

    # Step 4: Final fallback - split by char count
    final_chunks = []
    for chunk in chunks:
        if len(chunk) <= max_chars:
            final_chunks.append(chunk)
            continue
        for i in range(0, len(chunk), max_chars):
            final_chunks.append(chunk[i:i + max_chars].strip())

    return [c for c in final_chunks if c]


def generate_chunk_params(chunk: str, seed: int) -> dict:
    """Generate musical parameters for a single text chunk."""
    h = hash_str(chunk + str(seed))

    scale_names = list(SCALES.keys())
    scale_idx = h % len(scale_names)
    scale_name = scale_names[scale_idx]
    scale = SCALES[scale_name]

    key_idx = (h >> 4) % 12
    key = NOTE_NAMES[key_idx]

    words = chunk.strip().split()
    sentences = re.split(r'[.!?。！？]+', chunk)
    sentences = [s for s in sentences if s.strip()]
    avg_sent_len = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 10

    # Multi-factor energy calculation
    exclamations = len(re.findall(r'[!！]', chunk))
    questions = len(re.findall(r'[?？]', chunk))
    punctuation_energy = min(1.0, (exclamations + questions * 0.5) / max(1, len(sentences)) * 3)

    # Word diversity (unique words / total words)
    unique_words = set(w.lower() for w in words)
    word_diversity = len(unique_words) / len(words) if words else 0.5

    # Sentence length variation
    sent_lens = [len(s.split()) for s in sentences]
    if len(sent_lens) > 1:
        sent_variance = (sum((l - avg_sent_len) ** 2 for l in sent_lens) / len(sent_lens)) ** 0.5
        sent_variance = min(1.0, sent_variance / max(1, avg_sent_len))
    else:
        sent_variance = 0

    # Character density
    char_density = len(chunk.replace(' ', '')) / max(1, len(chunk))

    # Hash-based randomness
    chunk_random = ((h >> 12) & 0xFF) / 255

    # Combine factors
    raw_energy = (punctuation_energy * 0.3
                  + word_diversity * 0.25
                  + sent_variance * 0.25
                  + char_density * 0.1
                  + chunk_random * 0.1)

    # Map to 0.15-0.95 range
    energy_val = 0.15 + min(0.8, raw_energy) * 0.8

    # BPM: more varied
    sent_speed = min(1.0, avg_sent_len / 20)
    bpm = round(65 + (1 - sent_speed) * 40 + (h % 25))

    # Swing
    swing = 0.45 + ((h >> 8) % 6) * 0.06

    drum_keys = list(DRUM_PATTERNS.keys())
    drum_idx = h % len(drum_keys)

    # Melody density
    melody_density = 4 + int(chunk_random * 8)

    # Octave range
    octave_base = 3 + ((h >> 16) % 3)

    return {
        'scale': scale,
        'scale_name': scale_name,
        'key': key,
        'key_idx': key_idx,
        'bpm': bpm,
        'swing': swing,
        'energy': energy_val,
        'drum_idx': drum_idx,
        'hash': h,
        'words': len(words),
        'sentences': len(sentences),
        'melody_density': melody_density,
        'octave_base': octave_base,
    }


def analyze_text(text: str) -> dict:
    words = text.strip().split()
    words = [w for w in words if w]
    sentences = re.split(r'[.!?。！？]+', text)
    sentences = [s for s in sentences if s.strip()]
    paragraphs = re.split(r'\n\s*\n', text)
    paragraphs = [p for p in paragraphs if p.strip()]

    char_freq = {}
    for ch in text.lower():
        if 'a' <= ch <= 'z':
            char_freq[ch] = char_freq.get(ch, 0) + 1

    word_lens = []
    for w in words:
        clean = re.sub(r'[^\u4e00-\u9fff\w]', '', w)
        if clean:
            word_lens.append(len(clean))
    avg_word_len = sum(word_lens) / len(word_lens) if word_lens else 4

    sent_lens = [len(s.split()) for s in sentences]
    avg_sent_len = sum(sent_lens) / len(sent_lens) if sent_lens else 10

    exclamations = len(re.findall(r'[!！]', text))
    questions = len(re.findall(r'[?？]', text))
    energy = min(1.0, (exclamations + questions * 0.5) / max(1, len(sentences)) * 3)

    return {
        'total_chars': len(text),
        'total_words': len(words),
        'total_sentences': len(sentences),
        'total_paragraphs': len(paragraphs),
        'avg_word_len': avg_word_len,
        'avg_sent_len': avg_sent_len,
        'energy': energy,
        'char_freq': char_freq,
        'hash': hash_str(text),
    }


SCALES = {
    'major':      [0, 2, 4, 5, 7, 9, 11],
    'minor':      [0, 2, 3, 5, 7, 8, 10],
    'dorian':     [0, 2, 3, 5, 7, 9, 10],
    'mixolydian': [0, 2, 4, 5, 7, 9, 10],
    'pentatonic': [0, 2, 4, 7, 9],
    'blues':      [0, 3, 5, 6, 7, 10],
    'japanese':   [0, 1, 5, 7, 8],
    'arabic':     [0, 1, 4, 5, 7, 8, 11],
    'hungarian':  [0, 2, 3, 6, 7, 8, 11],
}

NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

DRUM_PATTERNS = {
    'basic': [
        [1, 0, 1, 0], [0, 0, 1, 0], [0, 1, 1, 0], [0, 0, 1, 0],
        [1, 0, 1, 0], [0, 0, 1, 0], [0, 1, 1, 1], [0, 0, 1, 0],
    ],
    'breakbeat': [
        [1, 0, 1, 0], [0, 0, 0, 0], [0, 1, 1, 0], [0, 0, 1, 0],
        [1, 0, 1, 0], [0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 1, 1],
    ],
    'minimal': [
        [1, 0, 1, 0], [0, 0, 0, 0], [0, 1, 1, 0], [0, 0, 0, 0],
        [1, 0, 1, 0], [0, 0, 0, 0], [0, 1, 1, 0], [0, 0, 1, 0],
    ],
}


def text_to_params(analysis: dict, text: str) -> dict:
    h = analysis['hash']

    scale_names = list(SCALES.keys())
    scale_idx = h % len(scale_names)
    scale_name = scale_names[scale_idx]
    scale = SCALES[scale_name]

    key_idx = (h >> 4) % 12
    key = NOTE_NAMES[key_idx]

    bpm = round(70 + (20 - min(20, analysis['avg_sent_len'])) * 3 + (h % 20))

    swing = 0.5 + (analysis['total_paragraphs'] % 5) * 0.05

    energy = 0.3 + analysis['energy'] * 0.7

    drum_keys = list(DRUM_PATTERNS.keys())
    drum_name = drum_keys[h % len(drum_keys)]
    drum_pattern = DRUM_PATTERNS[drum_name]

    # Melody pattern (16 steps) from text characters
    melody_pattern = []
    pattern_len = 16
    for i in range(pattern_len):
        char_code = ord(text[i % len(text)]) if text else 65
        degree = char_code % len(scale)
        octave = 4 + (char_code % 3)
        dur_options = [0.25, 0.5, 0.5, 1.0]
        dur = dur_options[(char_code >> 2) % 4]
        vel = 0.15 + (char_code % 40) / 100.0
        melody_pattern.append({
            'degree': degree,
            'octave': octave,
            'dur': dur,
            'vel': vel,
        })

    # Bass pattern (8 steps)
    bass_pattern = []
    for i in range(8):
        char_code = ord(text[(i * 7) % len(text)]) if text else 65
        degree = char_code % len(scale)
        bass_pattern.append({
            'degree': degree,
            'octave': 2,
            'dur': 0.5 if i % 2 == 0 else 0.25,
        })

    return {
        'scale': scale,
        'scale_name': scale_name,
        'key': key,
        'key_idx': key_idx,
        'bpm': bpm,
        'swing': swing,
        'energy': energy,
        'drum_pattern': drum_pattern,
        'drum_name': drum_name,
        'melody_pattern': melody_pattern,
        'bass_pattern': bass_pattern,
        'hash': h,
    }


def generate_scd(analysis: dict, params: dict, text: str, book_title: str = "Text") -> str:
    scale = params['scale']
    bpm = params['bpm']
    swing = params['swing']
    energy = params['energy']
    drum = params['drum_pattern']
    melody = params['melody_pattern']
    bass = params['bass_pattern']
    key_name = params['key']
    scale_name = params['scale_name']

    # Build SuperCollider scale array
    sc_scale = str(scale).replace('[', '[').replace(']', ']')

    scd = f'''// Auto-generated soundscape from: {book_title}
// Scale: {scale_name} in {key_name} | {bpm} BPM | Energy: {energy:.0%}
// Text: {analysis['total_words']} words, {analysis['total_sentences']} sentences

(
s.waitForBoot {{

    // === PARAMETERS ===
    ~bpm = {bpm};
    ~swing = {swing};
    ~energy = {energy};
    ~scale = {sc_scale};
    ~keyMIDI = {params['key_idx']};  // {key_name}

    // === UTILITY ===
    ~noteToFreq = {{ arg note, octave;
        var semitones = note - 9 + (octave - 4) * 12;
        440 * (2 ** (semitones / 12));
    }};

    ~getScaleNote = {{ arg degree, octave;
        var scaleLen = ~scale.size;
        var idx = ((degree % scaleLen) + scaleLen) % scaleLen;
        var octShift = (degree / scaleLen).floor.asInteger;
        ~noteToFreq.value(~scale[idx], octave + octShift);
    }};

    // === SYNTH DEFS ===

    // Kick drum
    SynthDef(\\kick, {{
        arg out=0, amp=0.8;
        var sig, env;
        sig = SinOsc.ar(XLine.kr(150, 40, 0.12));
        env = EnvGen.kr(Env.perc(0.001, 0.3), doneAction: 2);
        Out.ar(out, sig * env * amp);
    }}).add;

    // Snare (noise + tone)
    SynthDef(\\snare, {{
        arg out=0, amp=0.5;
        var noise, tone, env, filter;
        noise = WhiteNoise.ar;
        filter = BHiPass.ar(noise, 1000);
        env = EnvGen.kr(Env.perc(0.001, 0.15), doneAction: 2);
        tone = SinOsc.ar(180) * EnvGen.kr(Env.perc(0.001, 0.08));
        Out.ar(out, (filter * env * 0.5 + tone * 0.4) * amp);
    }}).add;

    // Hi-hat
    SynthDef(\\hihat, {{
        arg out=0, amp=0.15, dur=0.05;
        var sig, env, filter;
        sig = WhiteNoise.ar;
        filter = BPF.ar(sig, 8000, 0.5);
        env = EnvGen.kr(Env.perc(0.001, dur), doneAction: 2);
        Out.ar(out, filter * env * amp);
    }}).add;

    // Melody voice (sawtooth + square, filtered)
    SynthDef(\\melody, {{
        arg out=0, freq=440, amp=0.15, dur=0.5;
        var sig, sig2, env, filter;
        sig = Saw.ar(freq);
        sig2 = Pulse.ar(freq * 1.005, 0.5);
        filter = LPF.ar(sig + sig2 * 0.5, freq * 6);
        filter = RLPF.ar(filter, freq * 1.5 + (freq * 4.5 * EnvGen.kr(Env.linen(0.05, dur * 0.3, dur))), 2);
        env = EnvGen.kr(Env([0, amp, amp * 0.7, 0.001], [0.005, 0.05, dur - 0.055]), doneAction: 2);
        Out.ar(out, filter * env);
    }}).add;

    // Bass voice
    SynthDef(\\bass, {{
        arg out=0, freq=110, amp=0.3, dur=0.5;
        var sig, env, filter;
        sig = Saw.ar(freq);
        filter = RLPF.ar(sig, freq * 4, 0.3);
        env = EnvGen.kr(Env([0, 0.3, 0.25, 0.001], [0.01, 0.05, dur - 0.06]), doneAction: 2);
        Out.ar(out, filter * env * amp);
    }}).add;

    // Ambient pad
    SynthDef(\\pad, {{
        arg out=0, freq=110, amp=0.06;
        var sig, env;
        sig = SinOsc.ar(freq);
        sig = LPF.ar(sig, 400);
        Out.ar(out, sig * amp);
    }}).add;

    // === REVERB (convolution from noise) ===
    {{ // anonymous function for local scope
        var duration = 2.5;
        var sr = s.sampleRate;
        var len = (sr * duration).asInteger;
        var buf = Buffer.alloc(s, len, 2);
        buf.loadToFloatArray(0, len * 2, {{ arg data;
            var ch0 = data[0..len-1];
            var ch1 = data[len..];
            len.do {{ arg i;
                var val = (2.0.rand - 1.0) * ((1 - i / len) ** 2.5);
                ch0[i] = val;
                ch1[i] = val;
            }};
            buf.loadn(0, len, ch0);
            buf.loadn(len, len, ch1);
        }});
        ~reverbBuf = buf;
    }}.value;

    // === SCHEDULER ===
    Routine({{
        var beatDur, sixteenth, currentStep, nextNoteTime;
        var scheduleAhead = 0.1;

        thisThread.randSeed = {analysis['hash']};

        beatDur = 60.0 / ~bpm;
        sixteenth = beatDur / 4;
        currentStep = 0;
        nextNoteTime = thisThread.seconds + 0.1;

        // Start ambient pad
        Synth(\\pad, [
            \\freq, ~getScaleNote.value(0, 3) * 0.5,
            \\amp, 0.06
        ]);

        loop {{
            while {{ nextNoteTime < thisThread.seconds + scheduleAhead }} {{
                var stepInBar, beatInBar, subBeat;
                var swingOffset, time;
                var drumStep, drumHit;

                stepInBar = currentStep % 16;
                beatInBar = (stepInBar / 4).floor.asInteger;
                subBeat = stepInBar % 4;

                // Swing offset
                swingOffset = if(subBeat % 2 == 1, {{
                    sixteenth * (~swing - 0.5);
                }}, {{
                    0;
                }});
                time = nextNoteTime + swingOffset;

                // Drums
                drumStep = stepInBar % 8;
                drumHit = {drum};
                if(drumHit[drumStep][0] == 1) {{
                    Synth(\\kick, [\\out, 0, \\amp, 0.8], target: s, addAction: \\addToTail);
                }};
                if(drumHit[drumStep][1] == 1 && subBeat % 4 == 2) {{
                    Synth(\\snare, [\\out, 0, \\amp, 0.5], target: s, addAction: \\addToTail);
                }};
                if(drumHit[drumStep][2] == 1) {{
                    var hhDur = if(drumHit[drumStep][3] == 1, 0.15, 0.05);
                    Synth(\\hihat, [\\out, 0, \\amp, 0.15, \\dur, hhDur], target: s, addAction: \\addToTail);
                }};

                // Melody
                {{
                    var mel = {melody}[stepInBar];
                    var freq;
                    if(mel['dur'] >= 0.5 || subBeat % 2 == 0) {{
                        freq = ~getScaleNote.value(mel['degree'], mel['octave']);
                        Synth(\\melody, [
                            \\freq, freq,
                            \\amp, mel['vel'] * ~energy,
                            \\dur, mel['dur']
                        ], target: s, addAction: \\addToTail);
                    }};
                }}.value;

                // Bass
                if(subBeat % 4 == 0) {{
                    {{
                        var bassStep = (stepInBar / 2).floor.asInteger % {len(bass)};
                        var b = {bass}[bassStep];
                        var freq = ~getScaleNote.value(b['degree'], b['octave']);
                        Synth(\\bass, [
                            \\freq, freq,
                            \\amp, 0.3,
                            \\dur, b['dur']
                        ], target: s, addAction: \\addToTail);
                    }}.value;
                }};

                nextNoteTime = nextNoteTime + sixteenth;
                currentStep = currentStep + 1;
            }};

            (0.025).wait;
        }};
    }}).play;

    "Soundscape started. Press Cmd+. to stop.".postln;
    "Scale: % in % | % BPM | Energy: %".postln(
        {scale_name}, {key_name}, ~bpm, (~energy * 100).asInteger
    );
}};
)
'''
    return scd


def main():
    if len(sys.argv) < 2:
        print("Usage: python generate.py <text_file_path> [output.scd]")
        sys.exit(1)

    text_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "soundscape.scd"

    if not os.path.exists(text_path):
        print(f"Error: File not found: {text_path}")
        sys.exit(1)

    print(f"Reading: {text_path}")
    text = read_text(text_path)

    print("Splitting text into chunks...")
    chunks = split_text_into_chunks(text, max_chars=800, max_sentences=8)
    print(f"  - {len(chunks)} chunks")

    print("Generating parameters for each chunk...")
    chunk_params = [generate_chunk_params(c, i) for i, c in enumerate(chunks)]
    for i, p in enumerate(chunk_params):
        print(f"  Chunk {i+1}: Scale={p['scale_name']} Key={p['key']} BPM={p['bpm']} Energy={p['energy']:.0%}")

    print("Creating SuperCollider code...")
    title = os.path.basename(text_path)

    # Generate SCD for first chunk (for backward compatibility)
    analysis = analyze_text(text)
    scd_code = generate_scd(analysis, chunk_params[0], text, title)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(scd_code)

    print(f"\nGenerated: {output_path}")
    print(f"\nTo use:")
    print(f"  1. Open SuperCollider")
    print(f"  2. File -> Open -> {output_path}")
    print(f"  3. Select all (Ctrl+A) and evaluate (Ctrl+Enter)")
    print(f"  4. Press Ctrl+. to stop")
    print(f"\nNote: HTML version supports full chunking with transitions.")


if __name__ == "__main__":
    main()
