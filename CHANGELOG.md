# Changelog

## 0.1.0 — 2026-12-03
- Initial build-it-yourself Android (arm64) static recompilation port of **Assassin's Creed II (PC, Steam)**:
  - **SteamStub 3.1 support**: transparent AES-256-CBC `.text` decryption at lift time (`tools/unpack_steamstub.py`) and runtime (`runtime/src/steamstub.c`, `loader.c`) so the user's unmodified `AssassinsCreedIIGame.exe` runs directly.
  - **Static lift (`pcrecomp lift32`)**: 294,302 main-EXE functions + 89 extra jump-table functions + 250 C++ EH try-block wrappers + lifted `binkw32.dll` (684 functions / 72 exports), 0 lift failures.
  - **Offline Ubisoft Orbit R2 + ServerBox (`runtime/src/ac2_orbit.c`)**: all 22 `MgOrbitdll*` exports, local savegames (`Saves/<prod>/<id>.sav`), and virtual ServerBox named pipe resolving active `MissionStepScene`, `MissionStepCoordinator`, and `MissionStepWhiteRoomActivator` subscribers (`CompletedOutput` / `FailureOutput`) to avoid Animus white-screen stalls.
  - **Lifter & D3D9 fixes**:
    - Patch `0027` (`or`/`xor` + ordering `jcc` lifting) fixing signed 64-bit `_alldiv`/`_allrem` and Main Menu Flash UV corruption.
    - Synchronous D3D9 occlusion queries enabled by default (`AC_SYNC_QUERY=0` to opt out) eliminating movement flicker in 3D scenes.
    - `GetModuleFileName` / `GetModuleHandle` reporting `AssassinsCreedIIGame.exe` and Wwise `CoCreateInstance` / APC file I/O support.
  - **Android app (`ch.plum.ac2recomp`)**: Vulkan 1.1+ via DXVK 1.9.2b native, AAudio output, Xbox/gamepad & touch controls, in-app game data importer.
