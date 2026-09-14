# Authorized live-test preflight review

Scope: the bounded M01 candidate test, not a release. Starting published branch
revision: `754e55c505d171bb879903961d290a4cbcaaf2f`. Main owns AWS mutations and
integration; implementation agents owned publication preparation and the read-only
observer separately. Independent reviewers performed no AWS mutations.

## Implementation and integration findings

- **Docker credential isolation:** an empty temporary Docker configuration could
  still select the shared macOS credential helper. A real Docker CLI smoke with a
  fake helper reproduced that behavior. Seeding a private configuration with only
  the exact registry's empty `auths` entry prevented helper invocation. Publication
  used that isolated configuration; the temporary registry credentials were
  removed after both corrected pushes.
- **OptiX library mounting:** the GPU recipe lacked NVIDIA's `graphics` capability.
  The corrected variant requests `compute,utility,graphics`; this mounts required
  driver libraries, not a display or inbound port. OCI blobs, loaded configuration,
  and all 17 worker-runtime Python source hashes were checked. This preflight does
  not itself prove NVIDIA execution.
- **Ephemeral ENI evidence:** a deleted task ENI could invalidate already captured
  evidence. Only `InvalidNetworkInterfaceID.NotFound` now becomes missing; denied
  reads remain errors. Regression scenarios failed before the correction and
  passed afterward.
- **Partial host evidence:** validated ECS container-instance evidence was lost
  when a later EC2 read failed or hit the deadline. It is now preserved before the
  follow-up read. Denial and deadline regressions failed before the correction and
  passed afterward. All 13 observer tests passed.
- **Repository policy API:** ECR rejected the two Resource-bearing/file-loaded
  policy attempts. The accepted omitted-Resource, inline policy matches the
  repository-scoped API example. This does not isolate which difference caused
  the original rejection. Both repositories' accepted policies were read back;
  only the authorized sandbox principal and three image-pull actions are granted.

`DeploymentBoundaryReview` independently closed the observer and GPU binding
findings. `PublishBoundaryReview` approved the exact accepted repository-policy
form with ownership and identity guards. The integrated stage passed
`npm run check`: 221 tests and all existing quality gates. That run preceded the
subsequent base-package correction; the final handoff must record its own check.
The actual observer CLI also exited 2 at its one-second deadline with an absent
prepared state and no cloud calls; this is local CLI evidence only.

## Security scan and inherited-package correction

The original regional CPU and GPU images each completed ECR BASIC/AWS_NATIVE
scans with 40 findings: 4 CRITICAL, 18 HIGH, 14 MEDIUM, 4 LOW.
`NativeScanReview` assessed 22 native-library findings; `SystemScanReview` assessed
18 Perl/util-linux findings, using cached primary vendor sources and actual local
image probes. Neither reviewer cleared production or untrusted-scene use.

The immutable Debian snapshot contained a PCRE2 security backport omitted by the
install-only base recipe. `Dockerfile.base` now upgrades inherited packages from
those same repositories before installing Blender dependencies. Simulation found
only `libpcre2-8-0` upgrading from `10.42-1` to `10.42-1+deb12u1`; both variants were
rebuilt and their OCI content/configuration verified. The corrected CPU image
rendered a real 320 × 180 PNG locally, as UID 10001 with networking disabled.
Package, Perl, native-library, and mount probes were compared with the original
review evidence; only the intended PCRE2 version differed.

Corrected regional digests:

| Variant     | ECR digest                                                                |
| ----------- | ------------------------------------------------------------------------- |
| CPU/utility | `sha256:b7f9ba161559a3113a3046346ad804a3b24a5ac4b9a5714699eb9f4aa2ea070d` |
| GPU         | `sha256:033f756137152abf5c293ec5de71311ecf1abdda0f18a18cbe43e14e83036de1` |

Both replacement scans completed with identical 34 remaining findings:
4 CRITICAL, 16 HIGH, 12 MEDIUM, 2 LOW. Comparison found exactly six PCRE2 findings
removed and no new finding/package-version/severity combinations. Cross-account
manifest/config identity, layer availability, and layer-URL authorization were
verified for both replacement digests; signed URLs and credentials were not
recorded. These API checks are not cold worker pulls.

## Narrow smoke decision and unresolved release risks

Both security reviewers permit only the bounded trusted-factory-scene smoke.
Main rebound that assessment to the replacement probes and completed scans.
The frozen source SHA-256 is
`e6e2ad42dc6cab3f649dfa5e1a309a98487ef270ca78663ba97442e0c36715fc`.
Conditions: no external/untrusted assets, disabled autoexec, UID 10001,
nonprivileged containers, no ingress or mount operations, trusted AWS HTTPS
endpoints, scoped own data access, and no render-time dependency downloads.

This is **not vulnerability suppression or release clearance**:

- OpenSSL is used for outbound TLS. The native reviewer checked the critical
  empty-message `EVP_Cipher` issue against the actual TLS record paths rather than
  dismissing crypto as unused. Unresolved OpenSSL and libxml2 findings remain.
- Blender bundles a separate unsupported OpenSSL dependency. An OS-package scan
  does not clear that copy; a supported resolution is required before release.
- zlib affected-version information and several Perl vendor records conflict;
  those inconsistencies remain explicit rather than silently selecting a verdict.
- Socket 2.033 and affected core Perl remain installed. Other probed Perl modules
  and zipdetails are absent; the worker does not invoke Perl.
- `mount` and `umount` remain SUID 4755. UID 10001/zero effective capabilities alone
  are not the defense. The supplied scope has no fstab-authorized mount,
  partition-probing, or privileged operator path.
- Individually allowing the sandbox account is not the no-enrollment G03 release
  contract. The supported-image catalog remains empty.

Detailed scan receipts, primary sources, probe equivalence, publication proofs,
and full independent reports are preserved under the ignored
`build/smoke/publisher/` and `build/smoke/live-20260913/` evidence directories.
No live render, network, or drain result is claimed by this preflight record.
