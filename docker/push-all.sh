#!/bin/bash
set -e

# Push all built Blender images to Docker Hub
# Usage: ./push-all.sh REPOSITORY

REPOSITORY="$1"

if [ -z "$REPOSITORY" ]; then
    echo "Usage: $0 REPOSITORY"
    echo "Example: $0 myusername/blender"
    exit 1
fi

# Check if any images exist
if ! docker images "$REPOSITORY" --format "{{.Repository}}" | grep -q "^$REPOSITORY$"; then
    echo "Error: No images found for repository $REPOSITORY"
    echo "Build images first with ./build-all.sh"
    exit 1
fi

# Login check
if ! docker info | grep -q "Username:"; then
    echo "Please login to Docker Hub first:"
    echo "  docker login"
    exit 1
fi

echo "Pushing all images for repository: $REPOSITORY"
echo

# Get all built images
IMAGES=$(docker images "$REPOSITORY" --format "{{.Tag}}" | grep -E ".*-cuda$|^latest$")

FAILED_PUSHES=()
SUCCESSFUL_PUSHES=()

for TAG in $IMAGES; do
    IMAGE="$REPOSITORY:$TAG"
    echo "Pushing $IMAGE..."

    if docker push "$IMAGE"; then
        SUCCESSFUL_PUSHES+=("$TAG")
        echo "✅ Successfully pushed $TAG"
    else
        FAILED_PUSHES+=("$TAG")
        echo "❌ Failed to push $TAG"
    fi

    echo
done

echo "=========================================="
echo "Push Summary"
echo "=========================================="

if [ ${#SUCCESSFUL_PUSHES[@]} -gt 0 ]; then
    echo "✅ Successful pushes (${#SUCCESSFUL_PUSHES[@]}):"
    printf '   %s\n' "${SUCCESSFUL_PUSHES[@]}"
fi

if [ ${#FAILED_PUSHES[@]} -gt 0 ]; then
    echo "❌ Failed pushes (${#FAILED_PUSHES[@]}):"
    printf '   %s\n' "${FAILED_PUSHES[@]}"
    exit 1
fi

echo
echo "All images pushed successfully! 🎉"