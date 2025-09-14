#!/bin/bash
set -e

# Build all Blender versions defined in versions.json
# Usage: ./build-all.sh [REPOSITORY]

REPOSITORY="${1:-blender-render-farm/blender}"

echo "Building all Blender versions to repository: $REPOSITORY"
echo

# Get all versions from versions.json
VERSIONS=$(jq -r '.versions | keys[]' versions.json)

FAILED_BUILDS=()
SUCCESSFUL_BUILDS=()

for VERSION in $VERSIONS; do
    echo "=========================================="
    echo "Building Blender $VERSION"
    echo "=========================================="

    if ./build.sh "$VERSION" "$REPOSITORY"; then
        SUCCESSFUL_BUILDS+=("$VERSION")
        echo "✅ Successfully built $VERSION"
    else
        FAILED_BUILDS+=("$VERSION")
        echo "❌ Failed to build $VERSION"
    fi

    echo
done

echo "=========================================="
echo "Build Summary"
echo "=========================================="

if [ ${#SUCCESSFUL_BUILDS[@]} -gt 0 ]; then
    echo "✅ Successful builds (${#SUCCESSFUL_BUILDS[@]}):"
    printf '   %s\n' "${SUCCESSFUL_BUILDS[@]}"
fi

if [ ${#FAILED_BUILDS[@]} -gt 0 ]; then
    echo "❌ Failed builds (${#FAILED_BUILDS[@]}):"
    printf '   %s\n' "${FAILED_BUILDS[@]}"
    exit 1
fi

echo
echo "All builds completed successfully! 🎉"

# Show final image list
echo
echo "Built images:"
docker images "$REPOSITORY" --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedAt}}"