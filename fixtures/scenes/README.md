# Reproducible scene recipe

`generate.py` uses Blender's bundled factory cube, camera, and light. It sets
Cycles to four samples, 96 × 96 at 50%, and two frames with a rotated cube on the
second frame. The smoke test overrides the saved settings to 320 × 180 at 100%
and eight samples. It has no external assets, add-ons, simulation, or downloaded
textures. The saved binary can contain Blender metadata and is not promised to
be byte-for-byte deterministic; freeze and record its actual SHA-256 after generation.

Generate it with the exact candidate Blender binary:

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 50 \
  --python fixtures/scenes/generate.py -- --output /tmp/blendfarm-sample.blend
```

No `.blend` or sample render is checked in because this environment has no Blender
binary. A recipe and fake-based tests are not evidence of a successful render.
