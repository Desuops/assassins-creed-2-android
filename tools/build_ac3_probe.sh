#!/bin/sh
set -eu

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

SOURCE="$ROOT/work/recovery/source_zip/assassins-creed-2-android-main"
if [ "$#" -gt 0 ] || [ ! -f "$SOURCE/build.sh" ]; then
  ZIP=${1:-"$ROOT/assassins-creed-2-android-main (1).zip"}
  [ -f "$ZIP" ] || {
    echo "AC3 probe source is missing. Supply the recovered source ZIP:" >&2
    echo "  ./build.sh --ac3-probe /path/to/assassins-creed-2-android-main.zip" >&2
    exit 2
  }
  SOURCE="$ROOT/work/ac3-probe-source"
  [ ! -e "$SOURCE" ] || {
    echo "Refusing to overwrite existing source directory: $SOURCE" >&2
    exit 2
  }
  mkdir -p "$SOURCE"
  python3 - "$ZIP" "$SOURCE" <<'PY'
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

archive_path, destination = sys.argv[1:]
prefix = "assassins-creed-2-android-main/"
root = Path(destination)
found_root = False

with zipfile.ZipFile(archive_path) as archive:
    for info in archive.infolist():
        if info.filename == "assassins-creed-2-android-main/":
            found_root = True
            continue
        if not info.filename.startswith(prefix):
            continue
        found_root = True
        relative = PurePosixPath(info.filename[len(prefix):])
        if not relative.parts or relative.is_absolute() or ".." in relative.parts:
            raise SystemExit(f"unsafe archive path: {info.filename}")
        mode = (info.external_attr >> 16) & 0o170000
        if mode == stat.S_IFLNK:
            raise SystemExit(f"symlink not allowed in source archive: {info.filename}")
        target = root.joinpath(*relative.parts)
        if info.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        if mode not in (0, stat.S_IFREG):
            raise SystemExit(f"unsupported archive entry: {info.filename}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info) as source, target.open("xb") as output:
            while True:
                block = source.read(1024 * 1024)
                if not block:
                    break
                output.write(block)

if not found_root:
    raise SystemExit("source ZIP does not contain assassins-creed-2-android-main/")
PY
fi

[ -f "$SOURCE/android/app/src/main/java/ch/plum/ac2recomp/GameImporter.java" ] &&
  grep -q 'AC3SP.exe' "$SOURCE/android/app/src/main/java/ch/plum/ac2recomp/GameImporter.java" &&
  grep -q 'generic 32-bit probe mode' "$SOURCE/runtime/src/thread.c" || {
    echo "Source tree does not contain the recovered AC3 diagnostic probe." >&2
    exit 2
  }

python3 - "$SOURCE" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
replacements = {
    "android/app/build.gradle.kts": [
        ('applicationId = "ch.plum.ac2recomp"', 'applicationId = "ch.plum.ac3probe"'),
    ],
    "android/app/src/main/AndroidManifest.xml": [
        ('android:label="AC2 Recomp"', 'android:label="AC3 Probe (Diagnostics)"'),
    ],
    "android/app/src/main/res/values/strings.xml": [
        ("Assassin\\'s Creed II (PC) · Android · static recompilation",
         "Assassin\\'s Creed III (PC) · Android · diagnostic probe"),
        ("Assassin\\'s Creed II (PC) · Android · Lazy JIT",
         "Assassin\\'s Creed III (PC) · Android · diagnostic probe"),
    ],
    "android/app/src/main/res/values-de/strings.xml": [
        ("Assassin\\'s Creed II (PC) · Android · statische Rekompilierung",
         "Assassin\\'s Creed III (PC) · Android · Diagnose-Probe"),
        ("Assassin\\'s Creed II (PC) · Android · Lazy JIT",
         "Assassin\\'s Creed III (PC) · Android · Diagnose-Probe"),
    ],
    "android/app/src/main/res/values-fr/strings.xml": [
        ("Assassin\\'s Creed II (PC) · Android · recompilation statique",
         "Assassin\\'s Creed III (PC) · Android · sonde de diagnostic"),
        ("Assassin\\'s Creed II (PC) · Android · Lazy JIT",
         "Assassin\\'s Creed III (PC) · Android · sonde de diagnostic"),
    ],
    "android/app/src/main/res/values-it/strings.xml": [
        ("Assassin\\'s Creed II (PC) · Android · ricompilazione statica",
         "Assassin\\'s Creed III (PC) · Android · sonda diagnostica"),
        ("Assassin\\'s Creed II (PC) · Android · Lazy JIT",
         "Assassin\\'s Creed III (PC) · Android · sonda diagnostica"),
    ],
    "android/app/src/main/res/values-es/strings.xml": [
        ("Assassin\\'s Creed II (PC) · Android · recompilación estática",
         "Assassin\\'s Creed III (PC) · Android · prueba de diagnóstico"),
        ("Assassin\\'s Creed II (PC) · Android · Lazy JIT",
         "Assassin\\'s Creed III (PC) · Android · prueba de diagnóstico"),
    ],
}

for relative, pairs in replacements.items():
    path = root / relative
    content = path.read_text()
    for old, new in pairs:
        old_count = content.count(old)
        new_count = content.count(new)
        if old_count == 1:
            content = content.replace(old, new, 1)
        elif old_count == 0 and new_count > 0:
            continue
        else:
            raise SystemExit(f"unexpected branding text in {path}: {old!r}")
    path.write_text(content)

prepare_path = root / "gfx/dxvk9/prepare.py"
prepare = prepare_path.read_text()
marker = "# AC3 diagnostic D3D11 feature negotiation"
if marker not in prepare:
    anchor = 'print("Prepared DXVK " + PIN)'
    if prepare.count(anchor) != 1:
        raise SystemExit(f"unexpected DXVK preparation script: {prepare_path}")
    patch = """
# AC3 diagnostic D3D11 feature negotiation. Do not require optional Vulkan
# features that Mali drivers commonly lack at low D3D feature levels.
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.geometryShader                          = VK_TRUE;",
    "enabled.core.features.geometryShader                          = featureLevel >= D3D_FEATURE_LEVEL_10_0 ? VK_TRUE : VK_FALSE;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.shaderStorageImageWriteWithoutFormat    = VK_TRUE;",
    "enabled.core.features.shaderStorageImageWriteWithoutFormat    = supported.core.features.shaderStorageImageWriteWithoutFormat;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.shaderDrawParameters.shaderDrawParameters             = VK_TRUE;",
    "enabled.shaderDrawParameters.shaderDrawParameters             = supported.shaderDrawParameters.shaderDrawParameters;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.depthClamp                            = VK_TRUE;",
    "enabled.core.features.depthClamp                            = supported.core.features.depthClamp;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.depthBiasClamp                        = VK_TRUE;",
    "enabled.core.features.depthBiasClamp                        = supported.core.features.depthBiasClamp;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.fillModeNonSolid                      = VK_TRUE;",
    "enabled.core.features.fillModeNonSolid                      = supported.core.features.fillModeNonSolid;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.sampleRateShading                     = VK_TRUE;",
    "enabled.core.features.sampleRateShading                     = supported.core.features.sampleRateShading;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.shaderClipDistance                    = VK_TRUE;",
    "enabled.core.features.shaderClipDistance                    = supported.core.features.shaderClipDistance;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.shaderCullDistance                    = VK_TRUE;",
    "enabled.core.features.shaderCullDistance                    = supported.core.features.shaderCullDistance;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.textureCompressionBC                  = VK_TRUE;",
    "enabled.core.features.textureCompressionBC                  = supported.core.features.textureCompressionBC;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.occlusionQueryPrecise                 = VK_TRUE;",
    "enabled.core.features.occlusionQueryPrecise                 = supported.core.features.occlusionQueryPrecise;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.independentBlend                      = VK_TRUE;",
    "enabled.core.features.independentBlend                      = supported.core.features.independentBlend;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.core.features.multiViewport                         = VK_TRUE;",
    "enabled.core.features.multiViewport                         = supported.core.features.multiViewport;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.extTransformFeedback.transformFeedback              = VK_TRUE;",
    "enabled.extTransformFeedback.transformFeedback              = supported.extTransformFeedback.transformFeedback;")
replace("src/d3d11/d3d11_device.cpp",
    "enabled.extTransformFeedback.geometryStreams                = VK_TRUE;",
    "enabled.extTransformFeedback.geometryStreams                = supported.extTransformFeedback.geometryStreams;")

old = '    if (flId == FeatureLevels) {\\n      Logger::err("D3D11CoreCreateDevice: Requested feature level not supported");'
new = '    if (flId == FeatureLevels) {\\n      const auto supported = dxvkAdapter->features();\\n      Logger::err(str::format("D3D11 Vulkan capabilities: geometryShader=", supported.core.features.geometryShader, ", tessellationShader=", supported.core.features.tessellationShader, ", shaderClipDistance=", supported.core.features.shaderClipDistance, ", shaderCullDistance=", supported.core.features.shaderCullDistance, ", depthClamp=", supported.core.features.depthClamp, ", sampleRateShading=", supported.core.features.sampleRateShading, ", textureCompressionBC=", supported.core.features.textureCompressionBC, ", shaderStorageImageWriteWithoutFormat=", supported.core.features.shaderStorageImageWriteWithoutFormat));\\n      Logger::err("D3D11CoreCreateDevice: Requested feature level not supported");'
replace("src/d3d11/d3d11_main.cpp", old, new)
old = "    const D3D_FEATURE_LEVEL fl = pFeatureLevels[flId];"
new = old + '\\n    if (flId > 0) Logger::warn(str::format("D3D11CoreCreateDevice: selected fallback feature level ", static_cast<uint32_t>(fl), " after rejecting ", flId, " higher levels"));'
replace("src/d3d11/d3d11_main.cpp", old, new)
"""
    prepare = prepare.replace(anchor, patch + anchor, 1)
    if marker not in prepare:
        raise SystemExit(f"failed to add AC3 DXVK feature patch: {prepare_path}")
    prepare_path.write_text(prepare)
PY

python3 "$ROOT/tools/patch_ac3_probe_diagnostics.py" "$SOURCE"

echo "Building recovered AC3 diagnostic-probe source (not a playable AC3 port)."
(cd "$SOURCE" && sh ./build.sh --lazy)

APK_SOURCE="$SOURCE/out/AssassinsCreed2-Android-*-lazy.apk"
set -- $APK_SOURCE
[ "$#" -eq 1 ] && [ -f "$1" ] || {
  echo "Expected exactly one Lazy JIT APK in $SOURCE/out" >&2
  exit 1
}
APK_VERSION=$(basename "$1" | sed 's/^AssassinsCreed2-Android-//; s/-lazy\.apk$//')
APK_DEST="$ROOT/out/AssassinsCreed3-Android-$APK_VERSION-diagnostic.apk"
mkdir -p "$ROOT/out"
cp "$1" "$APK_DEST"
sha256sum "$APK_DEST" > "$APK_DEST.sha256"
echo "Recovered AC3 diagnostic APK: $APK_DEST"
cat "$APK_DEST.sha256"
