# Versioned media beat proof

`common/` is stamped into opted-in projects. The synthetic fixture and demo stay
in this repository. See [integration guide](common/docs/VERSIONED_MEDIA.md).

Generate the synthetic fixtures with Python and FFmpeg **inside Docker**:

```sh
out=$(mktemp -d)
docker build -t firestarter-media-proof:local addons/versioned_media/demo
docker run --rm --network none \
  -v "$PWD/addons/versioned_media/demo:/in:ro" -v "$out:/out" \
  firestarter-media-proof:local python /in/package-fixture.py /out
cp addons/versioned_media/demo/{index.html,demo.mjs} "$out/"
cp addons/versioned_media/common/assets/versioned-media.mjs "$out/"
docker run --rm --network none -v "$PWD/addons/versioned_media:/src:ro" \
  -e VERSIONED_MEDIA_TEST_MANIFEST=/fixtures/v2.json -v "$out:/fixtures:ro" \
  node:22-slim node --test /src/demo/manifest.test.mjs
docker run --rm -p 127.0.0.1:4530:8080 -v "$out:/site:ro" \
  python:3.12-slim python -m http.server 8080 --directory /site
```

On the serving computer open http://127.0.0.1:4530/. Open v1 or v2 and use
the playback controls. In v2 the green scene changes to the shared blue scene.
Select either transcript word to seek. Use the standard MP4 links on a device
that cannot play the versioned path. Stop the local server with Ctrl-C.

The `?selftest` demo checks two pinned revisions, reused fragments, contiguous
buffer range, both decoded colors, and seeking after the join. Browser autoplay
policy can require a play gesture. This is synthetic reference evidence, not
physical phone certification or a guarantee of imperceptible audio joins.
