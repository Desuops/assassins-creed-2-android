# Changelog

## 0.1.1-lazy — 2026-12-03
- **Clean-Room On-Device x86-32 → ARM64 Cranelift Lazy JIT Edition (`jit/`)**:
  - Builds a **4.0 MB** clean-room ARM64 Android APK (`out/AssassinsCreed2-Android-0.1.1-lazy.apk`, **0** lifted game symbols, 16 KiB ELF `LOAD` alignment `0x4000`, `apksigner verify` PASS) requiring **zero** game files at build time (`./build.sh --lazy` and GitHub Actions workflow `.github/workflows/build-lazy-apk.yml`).
  - Rust `iced-x86` + Cranelift ARM64/x86-64 JIT backend with native 128-bit NEON SIMD, full x87 FPU + MMX, dead-flag elimination, return-address-matching trampoline for jump tables/tail calls/C++ EH (`eh_table.inc`, 250 wrappers), and on-device JIT of `binkw32.dll`.
  - Integrates transparently with the SteamStub 3.1 in-memory `.text` unpacker (excluding `.bind` from code bounds so `code_lo..code_hi` stays tightly within `.text` `0x00401000..0x01CA5000`).
  - Strict W^X arena (`mmap RX -> RW -> RX` + ARMv8 icache flush) with persistent ASLR-safe relocatable disk cache (`acjit-v1`).
  - Updated localized Launcher UI (EN/DE/FR/IT/ES) with `Lazy JIT` subtitle badge, live on-device compile/cache progress (`Lazy JIT: X compiled · Y cached`), **Clear JIT Cache** with size readout, and **Copy Log (100 Lines)**.
  - Verified end-to-end on unmodified Steam `AssassinsCreedIIGame.exe` + `binkw32.dll`: Boot #1 cold JIT compiled **25,436** functions (46.9 MB cache) through SteamStub 3.1 unpack, CRT, Orbit R2 + ServerBox, DirectSound, DXVK D3D9, `UBI_LOGO.bik`, `Warning_Disclaimer.bik`, and Animus 2.0 Title Screen; Boot #2 warm cache loaded all **25,436** functions cleanly at **55.9–57.3 fps** during Bink playback with audio (`mix peak 0.166`).
  - AArch64 cross-codegen sweep compiled all **25,465 / 25,465** reached functions (`25,300` EXE + `165` `binkw32.dll`) to **35.7 MB** native ARM64 machine code in **22.09 s** (**0** errors); Rust unit tests **2/2 PASS**.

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
