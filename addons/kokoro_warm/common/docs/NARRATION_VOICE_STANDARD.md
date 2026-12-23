# Narration voice component (Warm Heart rendering and audio guard)

This is component-level guidance for the `kokoro_warm` add-on: how to render
the Warm Heart voice and how the master and guard enforce the audio contract.

The editorial and presentation standard (voice choice, delivery, script
writing, captions, transcript, shared manifest and release acceptance) lives in
one place:
[`NARRATION_CAPTION_STYLE_GUIDE.md`](NARRATION_CAPTION_STYLE_GUIDE.md). Follow
it for every narrated demo, onboarding video, release walkthrough and training
clip in {{ project_name }}. This file adds no editorial rules of its own; if
the two ever seem to disagree, the style guide wins.

## Where the values live

The voice identity (Warm Heart, Kokoro 82M `af_heart`, reference model, speed,
permitted `atempo` range) and the delivery numbers (mono, 48 kHz, integrated
loudness, true-peak ceiling) are machine-readable in
[`scripts/narration-audio.spec.json`](../scripts/narration-audio.spec.json).
The renderer, the master and the guard all read that one file. The style guide
states the same values for humans, and the Firestarter repository tests that
the two agree.

## Rule for humans and agents

Use Warm Heart automatically. Voice exceptions follow the style guide: owner
approval, recorded beside the media source, for that piece of media only.

Keep narration text in a tracked UTF-8 text file and captions in tracked VTT
(and SRT if needed), generated from the same timing data as the transcript.
Generate speech outside Descript, then import the finished WAV into Descript
when its editing workflow is useful. This keeps voice generation local
and reproducible while preserving inexpensive visual editing.

## Reproduction

The local generator is:

```sh
scripts/render-narration.sh narration.txt narration.wav
```

Requirements: Apple Silicon, `mlx_audio.tts.generate`, FFmpeg, and the Kokoro
model. Voice, model, and speed default to the spec; override `NARRATION_VOICE`,
`NARRATION_MODEL`, or `NARRATION_SPEED` only for a documented exception.

## Enforcement (audio master)

The delivery numbers live once, machine-readable, in
[`scripts/narration-audio.spec.json`](../scripts/narration-audio.spec.json)
(mono, 48 kHz, `-16 LUFS`, `-1.5 dBTP` ceiling). Two scripts read that one file
so the target and the check can never disagree:

- **Master** — run every rendered clip through
  [`scripts/master-narration-audio.sh`](../scripts/master-narration-audio.sh) as
  its final stage: high-pass + limiter, resample to 48 kHz mono, and a 2-pass
  loudnorm that aims at `-2.5 dBTP` so the lossy AAC re-encode still lands under
  the `-1.5 dBTP` ceiling. The picture and captions are copied bit-for-bit. Run
  it by hand on any off-pipeline export (e.g. Descript) to bring it into spec.
- **Guard** — [`scripts/check-narration-audio.sh`](../scripts/check-narration-audio.sh)
  (wired as a CI job) ffprobes your narrated clips and fails the build if an
  audio-bearing clip is not mono 48 kHz or exceeds `-1.5 dBTP`. This is what
  stops the drift that ships mixed sample rates and plosive-popping true peaks.

See [`KOKORO_WARM.md`](KOKORO_WARM.md) for setup, wiring, and running the
generator as a small private tailnet service.
