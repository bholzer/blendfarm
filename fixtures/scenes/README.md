# Reproducible scene recipe

`generate.py` uses Blender's bundled factory cube, camera, and light. It sets
Cycles to four samples, 96 × 96 at 50%, and two frames with a rotated cube on the
second frame. The smoke test overrides the saved settings to 320 × 180 at 100%
and eight samples. It has no user-supplied assets, add-ons, simulation, or downloaded
textures. Factory metadata can reference Blender's image-owned brush assets.
Saving with `relative_remap=False` preserves those absolute runtime paths when the
file moves into a worker's source directory. This targets the pinned image layout,
not arbitrary local Blender installations. The binary is not byte-for-byte
deterministic; freeze and record its actual SHA-256 after generation.

Generate it with the exact candidate Blender binary:

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 50 \
  --python fixtures/scenes/generate.py -- --output /tmp/blendfarm-sample.blend
```

Generated `.blend` files and real render evidence remain under ignored `build/`,
not in source control. The local smoke relocates a copy through production
`prepare_scene` before rendering, using a fresh temporary workspace on every run.
A generated recipe alone is not evidence of a successful cloud render.
