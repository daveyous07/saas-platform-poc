#!/usr/bin/env bash
# Packages the FastAPI app + runtime dependencies into a Lambda deployment zip.
#
# Downloads manylinux wheels (no compilation needed) so this works even
# when run from Windows/macOS to target Lambda's Linux x86_64 runtime.
#
# Output: terraform/lambda_deployment.zip

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="$ROOT_DIR/build/lambda_package"
ZIP_PATH="$ROOT_DIR/terraform/lambda_deployment.zip"

echo "Cleaning previous build..."
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

echo "Installing Lambda runtime dependencies (manylinux2014_x86_64, Python 3.12)..."
python -m pip install \
    --platform manylinux2014_x86_64 \
    --python-version 3.12 \
    --implementation cp \
    --abi cp312 \
    --only-binary=:all: \
    --target "$BUILD_DIR" \
    -r "$ROOT_DIR/requirements-lambda.txt"

echo "Copying application code..."
mkdir -p "$BUILD_DIR/src"
cp -r "$ROOT_DIR/src/app" "$BUILD_DIR/src/app"
touch "$BUILD_DIR/src/__init__.py"

echo "Creating zip archive..."
rm -f "$ZIP_PATH"
(cd "$BUILD_DIR" && python -m zipfile -c "$ZIP_PATH" .)

SIZE=$(du -h "$ZIP_PATH" | cut -f1)
echo "✅ Lambda package created: $ZIP_PATH ($SIZE)"

if [ -f "$ZIP_PATH" ]; then
    SIZE_BYTES=$(stat -c%s "$ZIP_PATH" 2>/dev/null || stat -f%z "$ZIP_PATH")
    if [ "$SIZE_BYTES" -gt 52428800 ]; then
        echo "⚠️  WARNING: Package exceeds 50MB direct-upload limit for Lambda."
        echo "    Consider using S3-based deployment or a Lambda layer."
    fi
fi
