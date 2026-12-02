# Versioned media beats

Opt in with `--set include_versioned_media=yes`. Import
`assets/versioned-media.mjs` from an application adapter. This module is not
automatically mounted or added to a deployment.

1. Package compatible, independently decodable video and audio fragments. Give
   each track a shared initialization file. Start each beat at its local zero;
   declare duration in integer 48 kHz samples. Align audio frame boundaries and
   avoid padding or preroll in the presentation duration.
2. Name initialization files and fragments by SHA-256, followed by `.mp4` or
   `.m4s`. Upload those files and verify their bytes before making an immutable
   presentation manifest available. Pin the manifest through trusted release
   metadata. Fragment hashes prove byte identity, not manifest authority.
3. On explicit user intent, call `prepareVersionedMedia(video, manifest, assetBase)`.
   Assets are fetched without credentials from a same-origin directory. This
   pilot buffers a bounded presentation before playing. The returned plan
   supplies rebased caption positions; use `activeWord(plan.words, currentTime)`
   and seek to the matching word's start. Render transcript text as text.
4. Keep an independent, versioned ordinary MP4 playback path. If codec,
   integrity, timeout or continuity verification fails, offer that fallback.
   The MSE path uses a blob URL. If your Content Security Policy allows it,
   explicitly include `blob:` in `media-src` (for example
   `media-src 'self' blob:`), not in `script-src`. If the policy or browser
   disallows blob playback, keep the ordinary MP4 path available.
   Close a session before changing the player. Do not replace an active
   presentation at runtime; selecting a released manifest starts a new session.

Rollback points the trusted default back to the previous manifest and MP4,
without deleting previously published assets. No hosting service, analytics,
browser permission changes, device support guarantee, or runtime hot swap is
included.
