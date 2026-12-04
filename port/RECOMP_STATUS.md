# Assassin's Creed II Android Port — Status & Evidence

## Target Build
- `AssassinsCreedIIGame.exe`: PE32 x86, 34,826,896 B, SteamStub 3.1 wrapped, OEP `0x016D7F6B`
  - SHA-256: `a4ba454b0e2a9190a42db631574b694cc0dbdcec750106c1b0364b70a6e4d17e`
- `binkw32.dll`: PE32 x86 DLL, 174,080 B, base `0x18000000`
  - SHA-256: `ad55ec64a893f233ac648ac974562f53736003b17bfd14527e66b3ffc8c2cdcb`

## Static Lift Summary
- Main catalog (`port/catalog/AssassinsCreedIIGame.json.xz`): **294,302 functions** (1,158,566 blocks), **0 lift failures** across 8 shards (150k-line per-file split; max `.c` file 9.1 MB).
- Extra catalog (`port/catalog/AssassinsCreedIIGame-extra.json.xz`): **91 functions** (88 jump-table arms of `0x015FBBE0`, `0x01830B80`, plus relocation-referenced `.text` targets `0x01034500` and `0x00C14210`), **0 lift failures**.
- C++ EH try-block wrappers (`config/eh_wrap.txt` / `runtime/src/eh_table.inc`): **250 functions**.
- Lifted `binkw32.dll`: **684 functions**, **72 exports**, **0 lift failures**.

## Runtime Subsystems Implemented for AC2
- **SteamStub 3.1 Loader (`runtime/src/steamstub.c`, `loader.c`)**: transparent AES-256-CBC `.text` decryption in guest RAM at load time (bit-for-bit verified across all 25,837,568 bytes; unmodified original EXE boots directly).
- **Offline Ubisoft Orbit R2 + ServerBox (`runtime/src/ac2_orbit.c`)**: all 22 `__cdecl` `MgOrbitdll*` exports, async listener callback queue delivered in `MgOrbitdllUpdate`, local savegame storage under `<user_dir>/Saves/<prod>/<id>.sav`, and virtual named-pipe ServerBox (`H_ORBIT_PIPE`) responding to `msgId = 1` with `msgId = 2 + 4`.
- **Wwise Audio + Bink (`ac_dsound.c`, `misc.c`, `k32_file.c`)**: `CoCreateInstance` DirectSound8 fallback, per-thread `ReadFileEx`/`WriteFileEx` APC queue drained in alertable `SleepEx` and `WaitForMultipleObjectsEx`, fixed `DSBSTATUS_LOCSOFTWARE` spin in `b_GetStatus`.
- **D3DX9 & Win32 (`ac_d3dx9.c`, `ac2_win32.c`, `ac_win32.c`, `k32_core.c`)**: `d3dx9_42.dll` registration, `WS2_32` `#14`/`#101` ordinal aliases, `wsprintfW`, GeoID, NamedPipe, WinInet, DbgHelp, User32/Shell32 shims, and `GetModuleFileName` / `GetModuleHandle` reporting `AssassinsCreedIIGame.exe`.

## Host Verification (Linux x86-64, Xvfb + Mesa lavapipe)
- **`boot9`..`boot17`**: Unmodified `AssassinsCreedIIGame.exe` boots cleanly with **0 crashes** and **0 missing runtime imports** (remaining 2 `binkw32` warnings are bound via lifted `binkw32.dll`).
- Verified visually via rendered screenshots (`TM_WINDOW_FILL=1`, 1280×720):
  1. `UBI_LOGO.bik` video decodes and plays via lifted `binkw32.dll` with DirectSound audio (`mix peak 0.166`).
  2. German historical disclaimer screen renders cleanly with animated particles.
  3. Loads `DataPC.forge`, `DataPC_extra.forge`, `DataPC_WhiteRoom.forge`, `DataPC_TitleScreen.forge`.
  4. Offline Orbit R2 + ServerBox (`msg 1 (38F8AADC / 38F8AAF1) -> replied msg 2+4`) stays connected with zero reconnect spam.
  5. Renders full 1280×720 Animus 2.0 Title Screen (`ENTER DRÜCKEN`) with Wwise audio (`mix peak 0.109`) and accepts `RETURN` key input (`boot17-010.png`).

## Android Build & Device Verification (AYN Odin 3)
- **ARM64 Native Library & APK (`0.1.1`)**:
  - `libacrecomp.so` (`arm64-v8a`, NDK 27.3.13750724, `-O1` + `RECOMP_FIXED_BASE` + `RECOMP_REG_ABI` + thinLTO, `config/cold_files.txt` = `recomp_s05_0057.c`): **184 MB** stripped.
  - `out/AssassinsCreed2-Android-0.1.1.apk`: **60 MB**, package `ch.plum.ac2recomp` (`AC2 Recomp`, `versionCode = 2`, `versionName = 0.1.1`, `minSdk = 29`, `targetSdk = 35`).
- **Verified on Hardware — AYN Odin 3 (Snapdragon 8 Elite / Adreno 830, Android 15)**:
  - **Title Screen, Main Menu & Story Mode (0.1.1)**: Renders full-resolution `ASSASSIN'S CREED II` Animus 2.0 title screen, Main Menu with full crimson selection highlight (`STORY-MODUS / EXTRAS / OPTIONEN / ZURÜCK ZU WINDOWS`), Story Mode save list (`Desmond / SITZUNG`) with full 16:9 Abstergo preview thumbnail, dark header banners, and horizontal date/time bar at **locked 60.0 fps** (fixed via `pcrecomp` patch `0028`: x87 `fcom`/`fucom`/`ftst` no longer clobber CPU `EFLAGS`, fixing Flash `_width` vs `_height` dispatch in `sub_017F6460`).
  - **Bink Intro Cutscene**: `Previously_On.bik` (80 MB) + `Previously_On_End_Loop.bik` decode and play cleanly at **30.0 fps** with DirectSound audio (`mix peak 0.489`).
  - **Local Savegames & ServerBox**: Saves locally via Orbit R2 shim to `Saves/4/1.sav` (36,414 bytes) + `1.name` (254 bytes); ServerBox handshakes `38F8AADC/38F8AAF1` (TitleScreen) and `A534890D/A5348922` (Abstergo) succeed offline.
  - **Real-Time 3D Gameplay (Abstergo & Animus Transition → Birth of Ezio)**:
    - Loads `DataPC_Abstergo.forge`, renders Subject 16's glowing Eagle Vision wall and playable 3rd-person Desmond with Lucy at the Animus console at **locked 60.0 fps** (`game+D3D 16.6 ms`, Wwise audio `mix peak 0.336`), 0 crashes.
    - Entering the Animus resolves ServerBox `MissionStep` subscribers (`P01_M01_S02_Door_Scene` `89D2D30F`, `P01_M01_S02_Animus_Scene` `70D4E55F`, and `MissionStepWhiteRoomActivator` `D97D1560` / `vtable 0x01DDC7A8`), transitions cleanly past the White Room into the Subject 16/17 DNA synchronization sequence (`SUBJEKT 16 VERTRAULICH` / `SUBJEKT 17 DESMOND MILES`) and full 3D rendering of Baby Ezio's Birth (`P01_M01_S03_Birth_Scene`) at **locked 60.0 fps** (`game+D3D 3.5–4.1 ms`, `Present 12.6–13.1 ms`), 0 hangs, 0 crashes.
  - **Not yet tested on device**: Firenze/Venezia open-world crowds, combat, and full campaign completion.

## Clean-Room Lazy JIT Edition (`0.1.2-lazy`)
- **Clean-Room ARM64 APK (`out/AssassinsCreed2-Android-0.1.2-lazy.apk`)**:
  - Size: **7.9 MB** (`libacrecomp.so` 12 MB stripped + BSD-2-Clause `libadrenotools` hooks + bundled MIT **Mesa Turnip v26.0.0-R8 GMEM** `libvulkan_turnip.so`, **0** lifted `sub_00*` symbols via `llvm-nm`, 16 KiB ELF `LOAD` alignment `0x4000`, `apksigner verify` v2 PASS).
  - Clean-tree audit: `python3 tools/audit_clean_tree.py` **PASS** (210 files clean; 0 game files/binaries/private refs).
  - SHA-256: `2fff1e67a7e954e54ac66c4a7aeaea42e8c6a45da21043ed1f159d39fed7c2a6`.
- **Verified on Hardware — ALLDOCUBE iPlay 60 Mini Turbo (Snapdragon 6 Gen 1 / Adreno 710, Android 14, 1920×1200)**:
  - **Auto-Turnip Vulkan Driver (`vk_driver.cpp`)**: Automatically detects `Adreno710v1`, probes `vkEnumeratePhysicalDevices`, and loads bundled `Turnip Adreno (TM) 710 (Driver 25.99.99, Vulkan 1.4.335)`, completely fixing the stock Qualcomm `512.615.84` GMEM binning / tile-duplication & UI noise artifacts (verified via A/B test against AOT 0.1.1).
  - **End-to-End On-Device ARM64 Lazy JIT**: Cold Boot #1 compiled **32,980** ARM64 functions (`46 MB` `acjit-v1-aarch64` cache) cleanly with **0** crashes; Warm Cache Boot #2 reloaded cached ARM64 functions across ASLR restart cleanly.
  - **Rendered Screens Verified**: Lazy JIT Launcher (DE), `UBI_LOGO.bik`, `Warning_Disclaimer.bik`, crisp Animus 2.0 Title Screen (`ASSASSIN'S CREED II` + full volumetric bloom), Main Menu / Story Mode (`NAMEN EINGEBEN: Desmond`), `Previously_On.bik` (27–29 fps with audio `mix peak 0.456`), and real-time 3D Abstergo gameplay.
- **Host End-to-End Verification (Linux x86-64 Lazy JIT, unmodified Steam `AssassinsCreedIIGame.exe` + `binkw32.dll`)**:
  - **Boot #1 (Cold JIT)**: Unpacks SteamStub 3.1 `.text` transparently in guest RAM (`0x00401000..0x01CA5000`, `.bind` excluded), lazily compiles **25,436** functions (`46.9 MB` persistent `acjit-v1` cache) through CRT, DirectInput8, DirectSound, Orbit R2 + ServerBox (`38F8AADC/38F8AAF1`), DXVK D3D9, `UBI_LOGO.bik`, `Warning_Disclaimer.bik`, and Animus 2.0 Title Screen (`ENTER DRÜCKEN`) with **0** crashes/errors.
  - **Boot #2 (Warm Cache)**: Loads all **25,436** cached functions cleanly, plays `UBI_LOGO.bik` + `Warning_Disclaimer.bik` at **55.9–57.3 fps** with audio (`mix peak 0.166`), and reaches the Animus 2.0 Title Screen (`mix peak 0.079`, **25,465** unique cached functions total: `25,300` EXE + `165` `binkw32.dll`).
- **AArch64 Cross-Codegen Sweep**:
  - **25,465 / 25,465** functions compiled to **35.7 MB** (`37,481,740` bytes) of native ARM64 machine code in **22.09 s** (**0** errors); Rust unit tests **2/2 PASS**.
