# ADR 0005: Pin runtime identity and admit image-owned Blender assets

Status: accepted for M01 candidate preparation, 2026-09-13. No release certification.

The selected candidate is official Blender **4.5.13 LTS** for Linux x64. Its
archive, Python base manifest, Debian snapshot, build frontend, and BuildKit
provenance are recorded in `workers/blender/images/README.md`. Protocol fixtures
remain at 4.5.3; they are not the supported-image catalog.

## Decisions established by real execution

- Compare the immutable numeric request version with `bpy.app.version`. The real
  binary reports `4.5.13 LTS` through its display banner and `version_string`;
  comparing those strings with `4.5.13` rejected the correct release. Different
  numeric releases still fail, including before scene loading in the runtime probe.
- Require dependencies to exist beneath either the resolved scene-source root or
  Blender's image-owned `system_resource("DATAFILES")` root. A factory packed
  scene references the bundled essentials brush asset, which the former
  source-only check incorrectly rejected. Do not whitelist that one filename or
  accept arbitrary outside paths. Resolve symlinks before containment checks;
  escaping either root remains invalid. The image and trusted driver own the
  system-resource path; scene input cannot choose a new allowed root.
- Set the nonroot container's `HOME` to `/scratch` after root build steps. This
  gives Blender a writable user/cache directory rather than attempting `//.config`.
- Permit a digest-qualified local OCI base context to build candidates without
  temporary cloud publication. Export Docker first and OCI last explicitly.
  Buildx appends `--load` after explicit outputs, and BuildKit's merged metadata
  then referenced a Docker-format manifest absent from the OCI layout. Actual
  manifest/config/layer hash closure and loaded configuration identity must agree.
  A verified local OCI digest is not an existing regional ECR object.

The real CPU fixture rendered at 320 × 180, 100%, eight samples with networking
disabled and UID/GID 10001. Actual version-mismatch and unavailable OptiX/CUDA
probes rejected without rendering. These observations do not certify a GPU, AWS
network, public image distribution, vulnerability clearance, or V20 drain.

## Tenet impact

- **T1:** ordinary packed factory scenes work without installer repairs or extra
  downloads; users still receive future prebuilt releases, not a new build duty.
- **T2:** local preparation creates no cloud cost floor; runtime dependencies stay
  in the pinned image. Cold pull and idle resource costs still require live proof.
- **T3:** exact numeric release/device policy and bounded resources remain explicit;
  there is no GPU-to-CPU or Spot-to-On-Demand substitution.
- **T4:** version, dependency, and OCI export failures now have reproduced causes
  and checked corrections rather than ad hoc fixture exceptions.

M01 remains open. The supported-image catalog stays empty until the required
live compatibility/network/distribution and drain evidence exists.
