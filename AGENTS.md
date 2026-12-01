# Project: assassins-creed-2-android

Static recompilation of Assassin's Creed II (PC, Steam) for Android arm64.
x86 `AssassinsCreedIIGame.exe` (SteamStub 3.1 decrypted at lift & load time) + `binkw32.dll` → C (pcrecomp `lift32`) → NDK clang → `libacrecomp.so`,
own Win32 runtime, offline Ubisoft Orbit R2 + ServerBox pipe implementation with local savegames, Direct3D 9 → DXVK native 1.9.2b → Vulkan, DirectSound 8 software mixer → AAudio.
No Wine/Box64/emulator.

## Source and legal boundary
- Supported build: PC Steam (`port/ref-hashes.sha256`). Keep your own game copy outside git (`ref/` is gitignored).
- Never commit or publish game files, unpacked EXEs, generated C (`gen/`), `work/`, `out/`, `.so` or APKs.
  The repo holds only own code, tools, patches and address-only function catalogs (`port/catalog/`).
- Run `python3 tools/audit_clean_tree.py` before committing.

## Layout
- `runtime/` portable Win32 runtime, `runtime/src/steamstub.c` (transparent on-load SteamStub 3.1 AES-256-CBC `.text` decryption),
  `runtime/src/ac2_orbit.c` (offline `ubiorbitapi_r2.dll` + virtual ServerBox pipe + local `<user_dir>/Saves/<prod>/<id>.sav`),
  `runtime/src/ac2_win32.c` (additional Win32/User32/Shell32/WinInet/DbgHelp/WS2_32 shims),
  `runtime/src/ac_*.c` (D3DX9 constant tables for `d3dx9_42.dll`, DirectSound 8 + Wwise `CoCreateInstance`, Bink glue).
- `gfx/d3d9/` guest COM bridge + `d3d9_glue.cpp` (vtable thunks).
- `gfx/dxvk9/` DXVK 1.9.2b D3D9-only build + Android WSI.
- `host/` Linux x86-64 debug host (Xvfb + lavapipe), `android/` app (package `ch.plum.ac2recomp`).
- `port/catalog/` compressed address-only function maps (`AssassinsCreedIIGame.json.xz`, `AssassinsCreedIIGame-extra.json.xz`).
- `tools/unpack_steamstub.py` decrypts SteamStub 3.1 `.text` into `work/AssassinsCreedIIGame.unpacked.exe` for cataloging/lifting.
- Status/evidence ledger: `port/RECOMP_STATUS.md` (separate host-verified vs device-verified).

## Build
- Full build-it-yourself APK (Docker): `./build.sh "/path/to/Assassin's Creed 2"` (or a ZIP).
- Developer loop (local overrides in `work/local.env`, see `tools/env.sh`):
  - Unpack: `python3 tools/unpack_steamstub.py ref/AssassinsCreedIIGame.exe work/AssassinsCreedIIGame.unpacked.exe`
  - Lift: `python3 tools/run_lift.py lift work/AssassinsCreedIIGame.unpacked.exe work/catalog.json gen --shard i/8`
  - Lift extra / Bink: `tools/add_extra.sh`, `python3 tools/lift_dll.py binkw32.dll bk 18000000`
  - Host: `cmake -S host -B work/build-host -G Ninja -DGEN_DIR=/w/gen && ninja -C work/build-host achost`
  - Android `.so`: `ANDROID_SDK=/sdk tools/build_android_so.sh /w/gen`
  - APK: `tools/build_apk.sh` → `out/AssassinsCreed2-Android-<ver>.apk`
  - Device: `tools/device.sh install|data|run|log|shot|sh|stop`
