# Blender Docker Images for AWS Batch/ECS GPU Rendering

This directory contains Docker configurations for building Blender images optimized for AWS Batch and ECS GPU rendering, hosted on Docker Hub.

## Features

- **Multi-version support**: Easy configuration for different Blender versions
- **GPU-optimized**: Based on NVIDIA CUDA runtime with proper AWS Batch/ECS integration
- **Headless rendering**: Optimized for server-side rendering without display
- **AWS integration**: Pre-configured for S3, EFS, and Batch job execution
- **Docker Hub hosting**: Public images for simplified access

## Supported Blender Versions

- 4.3.0 LTS
- 4.2.0 LTS
- 4.1.0
- 4.0.0 LTS
- 3.6.0 LTS

## GPU Requirements

- **AWS Instance Types**: p3, p4, p5, g3, g4, g5, g6 families
- **CUDA Compute Capability**: 3.0+ (5.0+ recommended for OptiX)
- **NVIDIA Driver**: 535+ for OptiX support

## Usage

### Building Images

```bash
# Build specific version
./build.sh 4.3.0

# Build all supported versions
./build-all.sh

# Push to Docker Hub
./push.sh 4.3.0 yourusername/blender
```

### AWS Batch Job Definition

```json
{
  "jobDefinitionName": "blender-render-gpu",
  "type": "container",
  "containerProperties": {
    "image": "yourusername/blender:4.3.0-cuda",
    "vcpus": 4,
    "memory": 8192,
    "resourceRequirements": [
      {
        "type": "GPU",
        "value": "1"
      }
    ],
    "environment": [
      {
        "name": "NVIDIA_VISIBLE_DEVICES",
        "value": "all"
      },
      {
        "name": "NVIDIA_DRIVER_CAPABILITIES",
        "value": "compute,utility"
      }
    ]
  }
}
```

### ECS Task Definition

```json
{
  "family": "blender-render",
  "containerDefinitions": [
    {
      "name": "blender",
      "image": "yourusername/blender:4.3.0-cuda",
      "resourceRequirements": [
        {
          "type": "GPU",
          "value": "1"
        }
      ],
      "environment": [
        {
          "name": "NVIDIA_VISIBLE_DEVICES",
          "value": "all"
        },
        {
          "name": "NVIDIA_DRIVER_CAPABILITIES",
          "value": "compute,utility"
        }
      ]
    }
  ]
}
```

## Directory Structure

```
docker/
├── README.md
├── Dockerfile.template       # Template for all versions
├── versions.json            # Version configuration
├── scripts/
│   ├── enable_gpu.py       # GPU enablement script
│   └── render.py           # Rendering wrapper script
├── build.sh                # Build single version
├── build-all.sh           # Build all versions
└── push.sh                # Push to Docker Hub
```