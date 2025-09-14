#!/bin/bash
set -e

# Build script for single Blender version
# Usage: ./build.sh VERSION [REPOSITORY]

VERSION="$1"
REPOSITORY="${2:-blender-render-farm/blender}"

if [ -z "$VERSION" ]; then
    echo "Usage: $0 VERSION [REPOSITORY]"
    echo "Example: $0 4.3.0 myusername/blender"
    exit 1
fi

# Check if version exists in versions.json
if ! jq -e ".versions[\"$VERSION\"]" versions.json > /dev/null; then
    echo "Error: Version $VERSION not found in versions.json"
    echo "Available versions:"
    jq -r '.versions | keys[]' versions.json
    exit 1
fi

# Read version configuration
BLENDER_URL=$(jq -r ".versions[\"$VERSION\"].url" versions.json)
CUDA_VERSION=$(jq -r ".versions[\"$VERSION\"].cuda_version" versions.json)
CUDA_BASE_IMAGE=$(jq -r ".cuda_base_images[\"$CUDA_VERSION\"]" versions.json)

echo "Building Blender $VERSION with CUDA $CUDA_VERSION"
echo "Base image: $CUDA_BASE_IMAGE"
echo "Blender URL: $BLENDER_URL"

# Create temporary Dockerfile from template
DOCKERFILE="Dockerfile.tmp"
cp Dockerfile.template "$DOCKERFILE"

# Replace template variables
sed -i.bak "s|{{CUDA_BASE_IMAGE}}|$CUDA_BASE_IMAGE|g" "$DOCKERFILE"
sed -i.bak "s|{{BLENDER_VERSION}}|$VERSION|g" "$DOCKERFILE"
sed -i.bak "s|{{BLENDER_URL}}|$BLENDER_URL|g" "$DOCKERFILE"
rm "$DOCKERFILE.bak"

# Build image
TAG="$REPOSITORY:$VERSION-cuda"
echo "Building image: $TAG"

# Force x86_64 platform for AWS compatibility
docker build --platform linux/amd64 -f "$DOCKERFILE" -t "$TAG" .

# Also tag as latest if this is an LTS version
IS_LTS=$(jq -r ".versions[\"$VERSION\"].lts" versions.json)
if [ "$IS_LTS" = "true" ]; then
    echo "Tagging as latest (LTS version)"
    docker tag "$TAG" "$REPOSITORY:latest"
fi

# Cleanup
rm "$DOCKERFILE"

echo "Build completed successfully!"
echo "Image: $TAG"

# Show image info
docker images "$REPOSITORY" --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedAt}}"