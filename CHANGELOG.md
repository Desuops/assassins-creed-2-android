# Changelog

## 0.1.1 — 2026-12-03
- **Flash UI / Textbox & Thumbnail Fix (`pcrecomp` patch `0028`)**:
  - `fcom`/`fcomp`/`fucom`/`fucomp`/`fcompp`/`fucompp`/`ftst` now write only the x87 FPU status word (`_fpu_cmp`) without clobbering CPU `EFLAGS` (`_flag_state`/`_flag_k`). Previously, MSVC schedules placing `fucomp` between an integer `cmp` and `jcc` caused Flash's `_width` vs `_height` dispatcher (`sub_017F6460`) to misroute `_width` assignments into the `_height` branch—stretching dynamic textboxes (`SUBJEKT 16/17`, HUD prompts, save dates) vertically and squishing savegame thumbnails (`64×192` → full 16:9).
  - Also routes Capstone's `fcomip`/`fucomip` mnemonics to `simd_comi_eflags`.
- **Extra Function Catalog (`91` functions)**:
  - Added the 2 remaining relocation-referenced `.text` functions (`0x01034500`, `0x00C14210`), fixing the post-birth `ICALL to unresolved guest VA 01034500` crash.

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
