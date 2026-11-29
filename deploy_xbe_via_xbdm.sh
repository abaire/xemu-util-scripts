#!/bin/bash

set -euo pipefail

if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
    echo "[ERROR] Invalid arguments."
    echo "Usage: $0 <BuildDir> <TargetName> <XboxIP> [PathToBridge]"
    exit 1
fi

BUILD_DIR="$1"
TARGET_NAME="$2"
XBOX_IP="$3"
XBDM="${4:-xbdm_gdb_bridge}"

XBE_ROOT="$BUILD_DIR/xbe"
PREFERRED_PATH="$XBE_ROOT/$TARGET_NAME"
FALLBACK_PATH="$XBE_ROOT/xbe_file"
SOURCE_PATH=""

if [[ -d "$PREFERRED_PATH" ]]; then
    SOURCE_PATH="$PREFERRED_PATH"
elif [[ -d "$FALLBACK_PATH" ]]; then
    # The fallback is only safe when it is the sole staged XBE; otherwise it
    # may belong to a different target than the one being deployed.
    STAGED_DIRS=()
    for dir in "$XBE_ROOT"/*/; do
        STAGED_DIRS+=("${dir%/}")
    done
    if [[ "${#STAGED_DIRS[@]}" -ne 1 ]]; then
        echo "[ERROR] No deployment directory for target '$TARGET_NAME'."
        echo "  Expected: $PREFERRED_PATH"
        echo "  Not falling back to $FALLBACK_PATH because multiple XBEs are staged:"
        printf '    %s\n' "${STAGED_DIRS[@]}"
        exit 1
    fi
    SOURCE_PATH="$FALLBACK_PATH"
else
    echo "[ERROR] No valid deployment directory found."
    echo "  Checked:"
    echo "    $PREFERRED_PATH"
    echo "    $FALLBACK_PATH"
    exit 1
fi

echo "Deploying to Xbox ($XBOX_IP)..."
echo "  Source: $SOURCE_PATH"
echo "  Dest:   e:\\$TARGET_NAME"

"$XBDM" "$XBOX_IP" -v3 -- "mkdir e:\\$TARGET_NAME"
"$XBDM" "$XBOX_IP" -v3 -- "%syncdir \"$SOURCE_PATH\" \"e:\\$TARGET_NAME\" -f"

