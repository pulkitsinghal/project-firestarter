# Narration, caption and transcript style guide

**Version 1.0.0.** This is the canonical, reusable standard for every narrated
explainer, tutorial, demo and help video that adopts the `kokoro_warm` add-on.
It covers four things in one place: the voice and audio master, how narration
is written, how captions and the transcript behave on screen, and the shared
manifest that keeps audio, captions and visuals on one clock.

How adopting projects use it:

- Point to this file from a short `NARRATION_CAPTION_STYLE_GUIDE.md` at the
  repository root. Do not copy its text or restate its numbers.
- Project documents may add context-specific safeguards (spoiler rules,
  clinical review, consent, artwork locks). They may tighten this guide. They
  may not loosen or override it.
- A one-off deviation is an exception, not a new default. Record it beside the
  media source with the reason and the approver.
- Change the standard here, bump the version above, and let adopters inherit
  it. Machine-readable audio values live in
  [`scripts/narration-audio.spec.json`](../scripts/narration-audio.spec.json);
  this guide and that file must agree, and a test in the Firestarter repository
  enforces it.

Component-level documents in this add-on describe *how* to produce and check
the output:
[`NARRATION_VOICE_STANDARD.md`](NARRATION_VOICE_STANDARD.md) (voice rendering
and the audio guard) and [`KOKORO_WARM.md`](KOKORO_WARM.md) (setup and sync).
They defer to this guide for every editorial and presentation rule.

A pointer to this guide is not proof that a project meets it. Adoption is
claimed only with the release evidence in section 6.

## 1. Voice and audio master

| Setting | Value |
|---|---|
| Voice brand | Warm Heart |
| Engine and voice | Kokoro 82M, voice `af_heart` |
| Reference model | `mlx-community/Kokoro-82M-bf16` |
| Synthesis speed | `1.0` |
| Finishing tempo | `atempo` 1.05 to 1.12 only when needed to fit an edit; rewrite the script instead of going faster |
| Master format | mono, 48 kHz WAV |
| Integrated loudness | -16 LUFS |
| True peak | at or below -1.5 dBTP, measured after the final encode |

- Use the add-on's two-pass master (`scripts/master-narration-audio.sh`) and
  guard (`scripts/check-narration-audio.sh`). Do not build a parallel
  synthesis or mastering pipeline.
- Measure the decoded delivery file, not the intermediate. Confirm the voice,
  sample rate, channel count, loudness, true peak and medical or technical
  pronunciation on what will actually ship.
- An unmastered synthesis preview (for example a 24 kHz render) is a draft. It
  is never a passing release.
- No artificial pauses inside a phrase. No clipping. Listen to real playback,
  including any approved exceptions, rather than reviewing text alone.
- Another voice needs explicit product-owner approval, recorded as an
  exception for that piece of media only.

## 2. Writing the narration

Tone: warm, calm, conversational and credible. Speak to the person, not at
them. Never promotional, hurried or falsely confident.

- Lead with why the listener should care.
- One idea per sentence. Ordinary words first, then the technical label.
- Explain with an example or a cause-and-effect chain, not an execution log.
- Match the audience. When a piece ships at several reading levels (for
  example plain, student and technical), keep the same facts, numbers and
  uncertainty in every level. Only the wording changes.
- Anatomy and physical explanations follow this order: wide orientation and
  landmarks, the normal state, the abnormal change, the consequence, then
  alternatives and limits.
- Research explanations follow this order: the question, what was found, the
  actual evidence, then the limitations.
- No filler. No exaggerated efficacy claims. Say plainly when something is a
  schematic, a simulation or a demo rather than clinical evidence.

Script hygiene:

- The spoken script is a tracked UTF-8 text file.
- Keep beside it: a pronunciation lexicon with approved exceptions, source
  references, the intended audience, the target reading level and the review
  status.
- Captions and the transcript come from the same reviewed script and the same
  timing data. Never retype them separately.

## 3. Captions and visual choreography

### Placement

- **Default: a caption strip outside the media**, below or beside it. Captions
  are never permanently baked over an image, and full-screen mode must not
  silently cover the picture.
- **Optional pop-in overlay**, only when the viewer chooses it. The overlay has
  a repositionable safe area and a clear background. The choice persists, and
  returning to outside mode is one simple action.
- By default, captions never cover critical anatomy, key landmarks, image
  labels, evidence qualifiers or controls.
- A standalone video export shows its caption strip outside the graphic (for
  example a letterbox band), not over it, and still ships a companion WebVTT
  file.

### Viewer controls

- Adjustable font size, a readable font family, contrast or theme, and line
  wrap. Captions can be turned on and off.
- Works at 200% text zoom, on 320 px and 390 px wide phones and in landscape,
  with no overlap, no sideways scrolling and the media still usable.
- Provide native WebVTT, an export, and a text-only fallback.

### Word-level karaoke highlight

- Highlight the word being spoken as the audio reaches it. Words already
  spoken keep a distinct "spoken" state.
- Timing comes from word boundaries measured against the **final decoded
  audio**, never from guessed equal-length words or from the text alone.
- The active word has a **non-color cue as well as color** (weight, underline
  or similar). Meaning must never depend on seeing color.
- Use a high-contrast palette. When caption colors carry meaning, they match
  the illustration's highlight colors and a visible legend explains them. Do
  not give every word its own color or meaning.
- If word alignment has not been verified, fall back honestly to sentence or
  line cues. Never show fabricated word timing.

### Cue-driven visuals

- Visual reveals are driven by stable semantic cue IDs. The current landmark,
  finding or animation follows the narration automatically, with no taps.
- Where a live speaker (for example a clinician) drives the cues, the cue
  events come only from authorized speech. Do not claim live listening the
  system does not do, and do not play competing narration over the live
  speaker unless the viewer explicitly selects it.
- Pause, rewind, replay and seek are always available, and so is a still-frame
  or reduced-motion fallback that respects the platform's reduced-motion
  setting.

## 4. Searchable, bidirectional transcript

- An expandable transcript sits **outside the picture**: the complete,
  source-linked text with timestamped lines, and word-level seeking where the
  word timing has been validated.
- **Search** runs locally by word or phrase, highlights matches, shows a result
  count and offers previous and next.
- **Media follows the transcript:** selecting a word or line seeks the one
  canonical media clock and resets the matching visual stage and karaoke state.
- **Transcript follows the media:** playing, dragging or scrubbing updates the
  transcript position and the active word.
- Seeking, collapsing, rotating the device or switching tracks keeps the
  viewer's play or pause intent and playback speed.
- No autoplay for visitors who did not ask for it. Never play two narrations
  at once. No surprise jumps while the viewer is searching.
- Do not force auto-scroll when the viewer is reading elsewhere. Offer a
  "follow current" toggle instead.
- Screen readers get semantic, readable text and full keyboard control, not a
  stream of rapid live announcements.
- Caption meaningful non-speech sound (for example, a conceptual hum labeled as
  such). Provide a descriptive transcript or alt text for visuals.
- Export WebVTT, SRT and a plain-text transcript from the same validated timing
  manifest.
- Search queries stay on the device unless there is separate consent and a
  stated purpose.

## 5. Shared engineering contract

### One presentation manifest

Every presentation is described by one immutable, versioned manifest. It
records at least:

- a manifest version and a presentation version;
- an ordered list of semantic beats, each with a stable beat ID that survives
  edits;
- per beat: content digests for the audio, video, caption and word-timing
  tracks, the visual cue states, the codec, and exact measured sample and frame
  durations;
- caption and transcript timing in canonical media time;
- provenance (source script, synthesis settings, software version) and review
  status.

Rules:

- **No duplicated renderer.** Consumers vendor or sync a pinned version of the
  shared player and manifest code instead of forking it. Project-specific
  safeguards wrap the shared component; they do not replace it.
- Pre-render and cache approved assets. Playback never requires live
  synthesis.
- Changing one beat changes only that beat. Unchanged content keeps its
  digests, and older versions stay replayable.
- A caption-only fix must not re-encode media.
- One coherent audio clock. Segmented delivery (for example CMAF with HLS) is
  optional and always has an ordinary MP4 fallback. Test real decoded joins,
  including encoder priming and padding; buffered continuity alone is not
  proof of a clean join.
- Publish atomically after verifying uploaded bytes, and keep rollback to the
  previous version. A playing session stays pinned to its version, so a newer
  version never mixes conflicting facts into it.
- Reading levels or alternate tracks map to each other by stable concept or cue
  ID, not by equal wall-clock time.
- No new paid provider, no capture of patient or other sensitive data, and no
  distribution of assets without rights.

The opt-in shared media component in Firestarter is tracked publicly in
[project-firestarter issue #227](https://github.com/pulkitsinghal/project-firestarter/issues/227).
Use it once it lands rather than writing a project-local renderer.

## 6. Release acceptance

A project may claim it meets this guide only with evidence from the measured
output and real devices. A screenshot or a passing unit test is not enough.
Keep separate evidence for measured output, browser fixtures, a hosted
preview, hardware runs and the exact deployed version.

### Audio and timing

- Measured on the decoded release file: LUFS, true peak, sample rate and
  channels within section 1; no clipping or unnatural pauses; correct
  pronunciation.
- Script, transcript and final audio compared word for word.
- **Word-alignment target (proposed gate):** on representative annotated words
  in the actual output, median timing error at or below 150 ms and 95th
  percentile at or below 300 ms, with no cumulative drift. These numbers are a
  proposed engineering gate, not a measurement of any current system. If a
  project misses them, it ships sentence-level cues and does not claim
  word-level sync.

### Browser and device

- Captions start outside the media. Font controls and the optional overlay
  work and can be reversed.
- Search the transcript, select a word and a line, and confirm the media seeks
  to the intended time and the visual stage and karaoke state update. Scrub the
  media and confirm the transcript follows.
- Pause, playback rate, replay and reduced motion work. Check 320 px, 390 px
  and desktop widths at 200% text, keyboard and screen reader, with no overflow,
  no covered media and no overlapping audio.
- Test failure paths: missing word map, corrupt audio, stale cache, rapid
  seeks and switches, native fallback, slow network and offline local playback.
- Before claiming hardware coverage, test on real iPhone Safari, Android Chrome
  and desktop Safari, Chrome and Firefox. Report anything not tested as
  unverified.

### Versioning and review

- A release record lists the exact source, media digests, timing data, cue map,
  software version, review status and deployment receipt. Rollback restores the
  last working version. No silent degradation or overwrite.
- Review the piece as three readers: a first-time viewer or patient, a
  skeptical expert, and the person who must act next. Does it answer the
  concrete question, stay faithful to the evidence, and make the next step
  obvious? Fix failures and disclose any gate that was not verified.

## 7. Context profiles

One standard, applied in different contexts. Each adopting project names its
profile in its pointer file and adds only its own safeguards.

| Context | Inherits | Additional safeguards |
|---|---|---|
| Clinician-led patient education | Voice, caption strip, transcript search and seek, cue-driven layers | Visuals staged from authorized clinician cues without taps; matched normal and abnormal comparisons; clinical review and cue-reliability gate before release. |
| In-app help and guided tours | Voice and master, timed transcript, adjustable captions | Record the real, safe in-context workflow, never an empty shell; no patient data; one shared player per surface; clean audio-session restore. |
| Question-bank and case coaching | Voice, bidirectional transcript | No spoilers before the learner commits; reveal clues one at a time with explicit pauses; verify the keyed answer separately; never invent clinical state. |
| Research explainers at several reading levels | Verified reading levels, linked sources, one media clock | Keep the source route; do not imply paper access or clinical recommendations; switch levels by concept without overlapping speech; no overlays by default. |
| 3D, simulation and teaching-character scenes | Captions, search and voice; narrate landmarks and sequence | Simulated physical behavior is a concept until validated; do not imply a device is implanted, synthetic output is a real patient, or a demo reflects commercial performance. |
| Any other demo or tutorial | The shared component as the baseline | Document exceptions and review them; do not copy the engine or weaken the project's own safety gates. |

## References

- [W3C WebVTT](https://www.w3.org/TR/webvtt/): timed cues and cue styling.
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/): captions, keyboard access, text
  resize, contrast and media alternatives.
- [Apple: CMAF with HLS](https://developer.apple.com/documentation/http-live-streaming/about-the-common-media-application-format-with-http-live-streaming-hls/):
  segmented media with a single timeline.

## Changelog

- **1.0.0**: first canonical release. Consolidates the Warm Heart voice and
  audio master with word-level captions, outside-by-default caption placement,
  the searchable bidirectional transcript, the shared presentation manifest and
  release acceptance gates.
