#!/bin/bash
set -e

# Push Blender images to Docker Hub
# Usage: ./push.sh VERSION REPOSITORY
# Example: ./push.sh 4.3.0 myusername/blender

VERSION="$1"
REPOSITORY="$2"

if [ -z "$VERSION" ] || [ -z "$REPOSITORY" ]; then
    echo "Usage: $0 VERSION REPOSITORY"
    echo "Example: $0 4.3.0 myusername/blender"
    exit 1
fi

# Check if image exists locally
TAG="$REPOSITORY:$VERSION-cuda"
if ! docker images --format "{{.Repository}}:{{.Tag}}" | grep -q "^$TAG$"; then
    echo "Error: Image $TAG not found locally"
    echo "Available images:"
    docker images "$REPOSITORY" --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}"
    exit 1
fi

echo "Pushing image: $TAG"

# Login check
if ! docker info | grep -q "Username:"; then
    echo "Please login to Docker Hub first:"
    echo "  docker login"
    exit 1
fi

# Push the image
docker push "$TAG"

# Push latest tag if it exists
if docker images --format "{{.Repository}}:{{.Tag}}" | grep -q "^$REPOSITORY:latest$"; then
    echo "Pushing latest tag..."
    docker push "$REPOSITORY:latest"
fi

echo "✅ Successfully pushed $TAG to Docker Hub"

# Show push details
echo
echo "Pushed images:"
docker images "$REPOSITORY" --filter "reference=$REPOSITORY" --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedAt}}"