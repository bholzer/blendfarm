# Candidate worker images

There are **no certified supported image digests**. `catalog.json` deliberately
has an empty `supported` list. Blender 4.5.3 appears only in protocol fixtures;
it is not an assertion that this is the current patched release. Before G01,
select a maintained patched release from official metadata and record its archive
checksum, CLI help, runtime dependencies, minimum NVIDIA driver, host AMI,
instance families, vulnerability review and CPU/GPU fixture evidence.

## Reproducible build inputs

The build has no implicit latest tags, guessed checksums, render-time downloads,
or package installation. It requires these reviewed values:

1. The exact official `python:3.12.14-slim-bookworm` OCI manifest digest.
2. One immutable Debian snapshot timestamp, selected during release preparation.
3. An official `blender-X.Y.Z-linux-x64.tar.xz` archive and its upstream SHA-256.
4. Linux amd64 CPython 3.12 wheels matching all hashes in `requirements.lock`.

`Dockerfile.base` is the complete base construction recipe. Its OS packages come
from only the timestamped Debian and Debian-security snapshots, while its initial
filesystem is pinned by the Python image digest. It records every installed OS
package version. Snapshotting is a reproducibility mechanism; selecting an old
snapshot does not establish acceptable security or support.

Build and publish the runtime base, then record the registry's resulting digest:

```sh
docker build --platform linux/amd64 \
  --file workers/blender/images/Dockerfile.base \
  --build-arg PYTHON_BASE_IMAGE="$PYTHON_BASE_IMAGE" \
  --build-arg DEBIAN_SNAPSHOT="$DEBIAN_SNAPSHOT" \
  --tag "$RUNTIME_BASE_TAG" .
docker push "$RUNTIME_BASE_TAG"
```

`PYTHON_BASE_IMAGE` must include `@sha256:...`; `DEBIAN_SNAPSHOT` must use the
exact `YYYYMMDDTHHMMSSZ` timestamp selected for this release. Use the pushed
registry digest for `RUNTIME_BASE_IMAGE`, not the local Docker configuration ID.
For GPU workers, the ECS NVIDIA runtime supplies host driver libraries and devices;
Blender's official bundle supplies its userspace components. The OptiX/CUDA probe
must prove compatibility before any scene download. No NVIDIA compatibility is
claimed from the build alone.

Refresh the wheel lock only through the root dependency lock, then download wheels
on a compatible Linux amd64 Python 3.12 build environment:

```sh
uv export --locked --no-dev --format requirements-txt --no-emit-project \
  --output-file workers/blender/images/requirements.lock
python -m pip download --require-hashes --only-binary=:all: \
  -r workers/blender/images/requirements.lock --dest /tmp/blendfarm-wheels
```

Build one candidate variant at a time. The Blender image build runs with networking
disabled; the base must be pulled beforehand and all wheels are supplied locally.

```sh
python workers/blender/images/build.py \
  --base-image "$RUNTIME_BASE_IMAGE" \
  --blender-archive "$BLENDER_ARCHIVE" \
  --blender-sha256 "$BLENDER_SHA256" \
  --blender-version "$BLENDER_VERSION" \
  --wheelhouse /tmp/blendfarm-wheels --variant cpu --tag "$CPU_IMAGE_TAG"
```

Repeat with `--variant gpu`. Both variants run as uid/gid 10001 without privileged
mode and use task-local `/scratch`. The initial variants retain the official
Blender distribution intact; GPU-library size optimization is deferred until
fixtures prove it safe. Publish each image, record its exact regional OCI digest,
and run the cold AWS acceptance procedure. A successful local build prints
`BUILT_NOT_CERTIFIED`; it does not modify the support catalog.

## Verification still required

Official references to use during G01:

- [Blender release archives](https://download.blender.org/release/)
- [Blender 4.5 CLI arguments](https://docs.blender.org/manual/en/4.5/advanced/command_line/arguments.html)
- [Blender 4.5 GPU rendering](https://docs.blender.org/manual/en/4.5/render/cycles/gpu_rendering.html)

This implementation environment could not retrieve the detailed official pages
(HTTP 402) and has no Docker, Blender, NVIDIA device or AWS credentials. The flags,
archive contents, OS-library list, and image recipe must be tested with the exact
chosen binary; documentation links are not test evidence.
