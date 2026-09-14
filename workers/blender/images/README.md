# Candidate worker images

There are **no certified supported image digests**. `catalog.json` deliberately
has an empty `supported` list. Blender 4.5.3 is only a protocol fixture. Candidate
input provenance below does not certify renders, an NVIDIA driver/AMI pairing,
cold AWS networking, cross-account ECR access, or vulnerability clearance.

## Selected inputs: 2026-09-13

The [official Blender 4.5 release/support page](https://www.blender.org/releases/4-5/)
lists **4.5.13 LTS**, released August 25, 2026, as the newest 4.5 maintenance
release, with 4.5 LTS support until **July 2027**. Its release notes include bundled
dependency updates. The exact candidate is Linux x64, not this workstation's ARM
architecture. Selection must be revisited before a later release.

| Input                                           | Observed value                                                                                 |
| ----------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Blender archive                                 | `blender-4.5.13-linux-x64.tar.xz`, 378033952 bytes                                             |
| Archive SHA-256                                 | `da4e69b06b75b9e642d106496c50e7e240218b411d2f6e18271c1d1d819cef91`                             |
| Python tag used for discovery                   | `python:3.12.14-slim-bookworm`                                                                 |
| Python OCI index                                | `sha256:782412e85d0f0984994c290652577d4018aff08145c85b262bb63dc0c7522254`                      |
| Python **linux/amd64 manifest** used for builds | `sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef`                      |
| Python manifest creation annotation             | `2026-09-01T00:02:55Z`                                                                         |
| Python upstream Debian base annotation          | `debian:bookworm-slim@sha256:5ae3c39ebd15e229dcedd5cee596b2497182493d41ff162e824ba13fc1b2b867` |
| Debian snapshot cutoff                          | `20260913T202244Z`                                                                             |
| Dockerfile 1.7 frontend index                   | `sha256:a57df69d0ea827fb7266491f2813635de6f17269be881f696fbfdf2d83dda33e`                      |
| BuildKit v0.25.2 builder index                  | `sha256:0f63d66f8d2de0bd16438284831a3e9ee6ca7cd57b6eb3ed6e38a7a456590fa7`                      |

The Python manifest's [source revision and recipe](https://github.com/docker-library/python/blob/688a0b86bb44289df16a363e9f41d90514c1a5f9/3.12/slim-bookworm/Dockerfile)
identify Python 3.12.14. Registry manifests were fetched with
`docker buildx imagetools inspect --raw` and their actual bytes were SHA-256
checked. These are OCI manifest/index digests, **not** local Docker configuration
IDs. Upstream annotations identify provenance; they are not independently verified
signatures or a security audit.

The cutoff is the latest completed
[Debian snapshot observed on this preparation date](https://snapshot.debian.org/archive/debian/?year=2026&month=9),
not an old snapshot chosen to conceal updates. The same cutoff resolves the latest
[Debian-security snapshot](https://snapshot.debian.org/archive/debian-security/?year=2026&month=9)
at or before it (`20260913T121239Z`). Captured release metadata:

- [Debian bookworm InRelease](https://snapshot.debian.org/archive/debian/20260913T202244Z/dists/bookworm/InRelease):
  Debian 12.15, dated July 11, 2026; SHA-256
  `77737fa4b34f2693e982cc9ee35736816c35a7778fc2d326cc1bbf5b301fe1aa`.
- [Debian bookworm-security InRelease](https://snapshot.debian.org/archive/debian-security/20260913T202244Z/dists/bookworm-security/InRelease):
  dated September 13, 2026 12:12:11 UTC; SHA-256
  `76a3a796b547bc8de41d45288c5d2f00622fad3aa9f5b3763ec40319ce0de896`.

`Dockerfile.base` uses only those two snapshot repositories and records installed
OS versions in `/usr/share/blendfarm/os-packages.txt`. APT still verifies archive
signatures; only snapshot expiry checks are disabled. Downloading InRelease bytes
here did not independently verify their signatures. The base now upgrades
inherited packages from those same immutable repositories before installing
Blender libraries. Installing only the named libraries previously left an
available PCRE2 security update unapplied; rebuilt candidates include
`libpcre2-8-0 10.42-1+deb12u1`. Review the resulting inventory and all scan findings:
applying available snapshot upgrades does not clear unfixed CVEs or Blender's
separately bundled dependencies.

## Download and verify without building

Run from the repository root. The archive and all 14 wheels were downloaded to
`build/runtime-inputs/` during preparation. `candidate.json` there records source
URLs, exact hashes, byte counts, target tags, and evidence limits. Raw upstream
manifests, release metadata, and versioned manual sources are retained beside it.
These ignored artifacts are not CloudFormation parameters or support-catalog
entries.

```sh
mkdir -p build/runtime-inputs/wheels
curl --fail --location --retry 2 \
  --output build/runtime-inputs/blender-4.5.13.sha256 \
  https://mirror.blender.org/release/Blender4.5/blender-4.5.13.sha256
curl --fail --location --retry 2 \
  --output build/runtime-inputs/blender-4.5.13-linux-x64.tar.xz \
  https://mirror.blender.org/release/Blender4.5/blender-4.5.13-linux-x64.tar.xz
shasum -a 256 build/runtime-inputs/blender-4.5.13-linux-x64.tar.xz
python3 -m pip download --require-hashes --only-binary=:all: \
  --platform manylinux_2_28_x86_64 --platform manylinux2014_x86_64 \
  --implementation cp --python-version 3.12 --abi cp312 --abi abi3 --abi none \
  -r workers/blender/images/requirements.lock --dest build/runtime-inputs/wheels
shasum -a 256 build/runtime-inputs/wheels/*.whl
```

Compare the archive hash with both the checksum file and the value above. The
[official download page](https://www.blender.org/download/release/Blender4.5/blender-4.5.13-linux-x64.tar.xz/)
links to `mirror.blender.org`; its
[mirror metadata](https://mirror.blender.org/release/Blender4.5/blender-4.5.13-linux-x64.tar.xz?mirrorlist)
also publishes the exact archive SHA-256. This route worked when
`download.blender.org` returned HTTP 403. The mirrored checksum file resolved to
Purdue's Blender mirror. The downloaded archive's hash matched, and its Blender
ELF header was checked: ELF64, little-endian, machine 62 (x86-64). Bundled Cycles
files include `kernel_sm_86.cubin.zst`, `kernel_sm_89.cubin.zst`, and OptiX PTX
kernels. Their presence is not proof that a GPU can execute them.

The download command can run on macOS: explicit target tags select Linux amd64
CPython 3.12 wheels rather than host wheels. Pillow is a CPython 3.12
manylinux 2.27/2.28 wheel; rpds-py is a CPython 3.12 manylinux 2.17/2014 wheel;
other selected wheels are platform-independent. Pip's required-hash download and
separate file hashing both succeeded. No dependency lock was changed. Refresh the
worker lock only through the authoritative root lock when deliberately authorized:

```sh
uv export --locked --no-dev --format requirements-txt --no-emit-project \
  --output-file workers/blender/images/requirements.lock
```

## Local digest-pinned build without a registry

A local OCI layout avoids all ECR writes and all registry pushes. Docker's
[OCI exporter](https://docs.docker.com/build/exporters/oci-docker/)
requires a `docker-container` or other compatible builder; the current OrbStack
`docker` driver is not that exporter. Use a dedicated builder with an immutable
BuildKit image, without replacing existing builders. The builder is local build
tooling, not a deployed worker or a cloud service.

Integration executed this route on OrbStack: the base and both candidate variants
built, their OCI manifest/config/layer hashes and sizes verified, and loaded Docker
configuration IDs matched the OCI configurations. A real nonroot CPU render
passed; exact-version and unavailable-GPU probes rejected without rendering.
See [continuation validation](../../../docs/validation-2026-09-13.md#continuation-local-runtime-and-aws-readiness).
No NVIDIA execution is available on this ARM Mac, even when amd64 CPU emulation works.

```sh
export PYTHON_BASE_IMAGE='docker.io/library/python@sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef'
export DEBIAN_SNAPSHOT='20260913T202244Z'
export BUILDKIT_IMAGE='moby/buildkit:v0.25.2@sha256:0f63d66f8d2de0bd16438284831a3e9ee6ca7cd57b6eb3ed6e38a7a456590fa7'
export BLENDER_VERSION='4.5.13'
export BLENDER_SHA256='da4e69b06b75b9e642d106496c50e7e240218b411d2f6e18271c1d1d819cef91'
export BLENDER_ARCHIVE='build/runtime-inputs/blender-4.5.13-linux-x64.tar.xz'
export BUILDX_BUILDER='blendfarm-runtime-local'

docker buildx create --name "$BUILDX_BUILDER" --driver docker-container \
  --driver-opt "image=$BUILDKIT_IMAGE" orbstack
docker buildx inspect "$BUILDX_BUILDER" --bootstrap
docker buildx build --platform linux/amd64 \
  --file workers/blender/images/Dockerfile.base \
  --build-arg "PYTHON_BASE_IMAGE=$PYTHON_BASE_IMAGE" \
  --build-arg "DEBIAN_SNAPSHOT=$DEBIAN_SNAPSHOT" \
  --output type=oci,dest=build/runtime-inputs/runtime-base.oci,tar=false \
  --metadata-file build/runtime-inputs/runtime-base.metadata.json .
BASE_DIGEST=$(jq -er '."containerimage.digest"' build/runtime-inputs/runtime-base.metadata.json)
shasum -a 256 "build/runtime-inputs/runtime-base.oci/blobs/sha256/${BASE_DIGEST#sha256:}"
export RUNTIME_BASE_IMAGE="oci-layout://$(pwd)/build/runtime-inputs/runtime-base.oci@$BASE_DIGEST"

.venv/bin/python workers/blender/images/build.py \
  --base-image "$RUNTIME_BASE_IMAGE" \
  --blender-archive "$BLENDER_ARCHIVE" --blender-sha256 "$BLENDER_SHA256" \
  --blender-version "$BLENDER_VERSION" --wheelhouse build/runtime-inputs/wheels \
  --variant cpu --tag blendfarm-candidate:4.5.13-cpu \
  --oci-output build/runtime-inputs/cpu.oci \
  --metadata-file build/runtime-inputs/cpu.metadata.json
.venv/bin/python workers/blender/images/build.py \
  --base-image "$RUNTIME_BASE_IMAGE" \
  --blender-archive "$BLENDER_ARCHIVE" --blender-sha256 "$BLENDER_SHA256" \
  --blender-version "$BLENDER_VERSION" --wheelhouse build/runtime-inputs/wheels \
  --variant gpu --tag blendfarm-candidate:4.5.13-gpu \
  --oci-output build/runtime-inputs/gpu.oci \
  --metadata-file build/runtime-inputs/gpu.metadata.json
```

Verify that the hashed base blob equals `BASE_DIGEST` before starting workers.
`build.py` maps a digest-qualified `oci-layout://` input into Docker's
[named OCI build context](https://docs.docker.com/reference/cli/docker/buildx/build/#source-oci-layout),
not a mutable tag. Registry `repository@sha256:...` inputs continue to work.
An explicit Docker output imports the runnable image into the local engine;
optional `--oci-output` preserves OCI bytes and `--metadata-file` records the
actual BuildKit result. Keep the Docker output first and OCI output last:
BuildKit merges exporter metadata using the last descriptor. `--load` is not
equivalent here because Buildx appends that exporter after explicit outputs,
which can leave the OCI index referencing an absent Docker-format manifest.
Never substitute `containerimage.config.digest` for `containerimage.digest`.
CPU and GPU outputs must remain separate.

The worker build retains `--network none` and installs dependencies with
`--no-index --find-links --require-hashes`. All Blender bytes and wheels are
supplied locally. `--network none` controls build **RUN** instructions, not
BuildKit's resolution of pinned frontends/base images. Base construction needs
HTTPS to the pinned Python image and Debian snapshots. Neither worker performs
package downloads at render time. A successful build prints
`BUILT_NOT_CERTIFIED` and does not modify the catalog.

The build now checks the numeric `bpy.app.version` tuple with
`--python-exit-code 50`, rather than requiring an exact display banner. The
[4.5.13 version source](https://github.com/blender/blender/blob/v4.5.13/source/blender/blenkernel/intern/blender.cc)
adds ` LTS` to the banner, which the previous `Blender X.Y.Z` comparison rejected.
The numeric release pin remains exact; a mismatch fails the build.

Both variants run as UID/GID 10001 without privileged mode and use task-local
`/scratch`. The official Blender distribution remains intact. GPU hosts must
supply NVIDIA devices and driver libraries through the NVIDIA container runtime.
The GPU variant requests `compute,utility,graphics`: `graphics` is required to
mount the OptiX ray-tracing libraries, not to open a display or network port.
The capability declaration alone does not establish CUDA/OptiX compatibility.

After local builds, preserve each OCI layout, metadata file, OS inventory, exact
binary `--version` and `--help`, and fixture outputs. Registry publication requires
separate authorization and real regional ECR digests. A local OCI digest is not an
existing ECR object and must not populate CloudFormation image parameters.

## Versioned CLI/GPU evidence and remaining gates

The rendered manual URLs returned HTTP 403; the official manual repository API
provided the matching `blender-v4.5-release` sources at commit
`c2b171709bbca119846f1cd8cda70ad719cf6296`:

- [CLI source](https://projects.blender.org/api/v1/repos/blender/blender-manual/contents/manual/advanced/command_line/arguments.rst?ref=c2b171709bbca119846f1cd8cda70ad719cf6296)
  documents `--background`, `--factory-startup`, `--disable-autoexec`,
  `--python-exit-code`, `--python`, and `--threads`. It says arguments run in order
  and Cycles CLI options follow `--`. The actual 4.5.13 binary help contains these
  flags, and the local fixture exercised the worker's invocation.
- [GPU source](https://projects.blender.org/api/v1/repos/blender/blender-manual/contents/manual/render/cycles/gpu_rendering.rst?ref=c2b171709bbca119846f1cd8cda70ad719cf6296)
  documents CUDA on Linux with NVIDIA compute capability **3.0+**, and OptiX on
  Linux with compute capability **5.0+** and NVIDIA driver **535+**. This is the
  published 4.5 manual minimum, not a certified driver for this patched binary.
  The [4.5.13 build source](https://github.com/blender/blender/blob/v4.5.13/build_files/build_environment/cmake/versions.cmake)
  identifies CUDA 12.8 for official library builds. The
  [4.5.13 OptiX initialization code](https://github.com/blender/blender/blob/v4.5.13/intern/cycles/device/optix/device.cpp)
  rejects unsupported driver ABI and pre-Maxwell devices. Confirm the selected
  AL2023 AMI's real driver and actual OptiX rendering; metadata cannot close G02.

The [authorized live baseline](../../../docs/reviews/2026-09-13-live-worker.md)
subsequently rendered with OptiX on an NVIDIA L4 using the pinned AL2023 AMI,
published and pulled exact regional candidates across the two authorized accounts,
and captured cold networking and physical drain. ECS reported driver 580.159.03;
no direct `nvidia-smi` probe or metadata-endpoint enforcement test is claimed.
The individually allowed account does not prove G03 no-enrollment distribution.
The corrected images retain 34 native scan findings each, including four rated
critical; trusted-fixture acceptance is not release security/license clearance.
The supported catalog remains empty. See current progress for candidate cleanup.
Local OCI digests and regional ECR digests remain distinct identities.
