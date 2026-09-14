# syntax=docker/dockerfile:1.7@sha256:a57df69d0ea827fb7266491f2813635de6f17269be881f696fbfdf2d83dda33e
# BASE_IMAGE MUST resolve to a digest-pinned linux/amd64 Python 3.12 runtime
# (registry reference or build.py's pinned local OCI context). See README.md.
ARG BASE_IMAGE
FROM ${BASE_IMAGE} AS common
ARG BLENDER_VERSION
ARG BLENDER_SHA256
ARG WORKER_VARIANT
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    BLENDER_BIN=/opt/blender/blender \
    BF_SCRATCH_ROOT=/scratch \
    BLENDER_USER_CONFIG=/scratch/config \
    BLENDFARM_IMAGE_VARIANT=${WORKER_VARIANT}
WORKDIR /app
COPY image-inputs/blender.tar.xz /tmp/blender.tar.xz
RUN printf '%s  /tmp/blender.tar.xz\n' "${BLENDER_SHA256}" | sha256sum --check --strict \
    && mkdir -p /opt/blender /scratch \
    && tar -xJf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 \
    && rm /tmp/blender.tar.xz \
    && BLENDFARM_EXPECTED_BLENDER_VERSION="${BLENDER_VERSION}" \
        /opt/blender/blender --background --factory-startup --disable-autoexec \
        --python-exit-code 50 \
        --python-expr "import bpy, os; assert bpy.app.version == tuple(map(int, os.environ['BLENDFARM_EXPECTED_BLENDER_VERSION'].split('.')))" \
    && chown 10001:10001 /scratch
COPY image-inputs/wheels /tmp/wheels
COPY workers/blender/images/requirements.lock /tmp/requirements.lock
RUN python -m pip install --no-index --find-links=/tmp/wheels --require-hashes \
        --no-cache-dir -r /tmp/requirements.lock \
    && rm -rf /tmp/wheels /tmp/requirements.lock
COPY workers/blender /app/workers/blender
COPY workers/contracts /app/workers/contracts
COPY packages/contracts/schemas /app/packages/contracts/schemas
ENV HOME=/scratch
USER 10001:10001
ENTRYPOINT ["python", "-m", "workers.blender"]

FROM common AS cpu
ENV BLENDFARM_IMAGE_VARIANT=cpu

FROM common AS gpu
# NVIDIA Container Toolkit supplies host driver devices/libraries; no CUDA/OptiX
# availability is certified by this environment declaration. The driver probes it.
ENV BLENDFARM_IMAGE_VARIANT=gpu \
    NVIDIA_VISIBLE_DEVICES=all \
    NVIDIA_DRIVER_CAPABILITIES=compute,utility,graphics
