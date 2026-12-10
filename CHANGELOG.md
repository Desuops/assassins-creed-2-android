# Changelog

## 0.1.14-lazy — 2026-12-10
- **AAudio LOW_LATENCY Callback Restoration (`runtime/src/ac_dsound.c`, fixes #6 regression from `v0.1.13-lazy`):**
  - Restored `AAUDIO_PERFORMANCE_MODE_LOW_LATENCY` as the default AAudio mode (`4 ms` / `192`-frame bursts instead of `PERFORMANCE_MODE_NONE`'s `80 ms` / `3844`-frame bursts on Android 17, which drained nearly the entire 90 ms DARE ring buffer per callback and caused 32–62 underruns/10s and repeated audio).
  - Kept the `v0.1.13-lazy` DARE `TIME_CRITICAL` (`priority 15`) auto-boost + machine-lock fairness protection, 15 ms write-cursor lead, and `WxArena::emit()` W^X crash fix.
  - Capped fallback `PERFORMANCE_MODE_NONE` callbacks to `480` frames (`10 ms`) via `AAudioStreamBuilder_setFramesPerDataCallback()` so fallback never pulls 80 ms chunks.
  - `acjit-v6` cache format unchanged (in-place upgrades keep the warm JIT cache).

## 0.1.13-lazy — 2026-12-10
- **Critical `v0.1.12-lazy` W^X Crash Fix (`jit/src/lib.rs`, fixes #11):**
  - Fixed the `signal 11` crash on thread `4116` around Desmond's video introduced in `v0.1.12-lazy`: `WxArena::emit()` temporarily switches its 4 KB code page `PROT_READ|PROT_EXEC → PROT_READ|PROT_WRITE → PROT_READ|PROT_EXEC` and must run while holding `tm_machine_lock()`. Cranelift decoding, compilation, and disk-cache writes remain lock-free, while `tm_machine_lock()` is now re-acquired before `arena.emit()`.
- **DARE Audio Priority & Stable AAudio Output (`runtime/src/ac_dsound.c`, `runtime/src/thread.c`, `runtime/src/core.c`, fixes #6, #11):**
  - Auto-boosted guest threads calling DirectSound (`b_Lock` / `b_GetCurrentPosition`) to `THREAD_PRIORITY_TIME_CRITICAL` (`15`) and exempted them from machine-lock anti-starvation demotion so DARE stays fed at full rate even on 30 fps frames.
  - Switched AAudio default to `AAUDIO_PERFORMANCE_MODE_NONE` with ≥ 50 ms (`2400` frames) buffer headroom (eliminating 4 ms `LOW_LATENCY` MMAP crackling on Android 15–17 Snapdragon 8 Elite) and raised DirectSound write-cursor lead to 15 ms.
  - `acjit-v6` cache format unchanged (in-place upgrades keep the warm JIT cache).

## 0.1.12-lazy — 2026-12-09
- **Zero-Crackle DARE Audio & Non-Blocking JIT Compilation (`runtime/src/ac_dsound.c`, `jit/src/lib.rs`, `gfx/d3d9/d3d9_bridge.cpp`, fixes #6, #11)**:
  - Fixed the `v0.1.11-lazy` audio crackling regression where the streaming underrun counter triggered false cut-outs on normal 25–45 ms frames and snapped back to full volume with no fade-in (`underruns=173/10s`). The underrun guard now triggers only after a full ~90 ms ring-buffer revolution without unlocks (`frames_since_unlock >= count`) and applies a smooth 4 ms linear fade-out **and** 4 ms linear fade-in envelope (`b->env`) to eliminate clicks/pops.
  - Released the cooperative guest machine lock around Cranelift function compilation and disk-cache appends in `jit/src/lib.rs` (strict lock ordering before `compile_lock`) so DARE's high-priority audio thread and other guest threads keep running smoothly even while compiling thousands of new functions.
  - Added a low-overhead periodic `tm_machine_yield()` every 64 `DrawIndexedPrimitive` calls in `gfx/d3d9/d3d9_bridge.cpp` so DARE's audio thread can preempt heavy 3D frames mid-frame instead of waiting for `Present()`.
  - `acjit-v6` cache format unchanged (in-place upgrades from `v0.1.10`/`v0.1.11` keep their warm JIT cache).

## 0.1.11-lazy — 2026-12-09
- **DARE Audio Crackling & 90 ms Repeat/Echo Fix (`runtime/src/k32_file.c`, `runtime/src/ac_dsound.c`, `runtime/src/core.c`, `runtime/src/k32_core.c`, addresses #6, #11)**:
  - Released the global machine lock across blocking host `pread`/`read`/`pwrite`/`write` calls in `ReadFile`, `WriteFile`, `ReadFileEx`, and `WriteFileEx` so `DataPC.forge` disk reads no longer starve DARE's audio mixer thread.
  - Added a streaming ring-buffer underrun guard in `ac_dsound.c` (smooth 1 ms fade to silence when DARE misses a deadline during JIT compilation instead of replaying stale 90 ms audio loops, while keeping play cursor and notifications advancing) and logged `underruns=` in the 10-second `DirectSound:` stats line.
  - Hardened AAudio output with ≥ 40 ms buffer headroom (`max(burst * 4, 1920)` frames clamped to stream capacity), `CONTENT_TYPE_MUSIC`, and automatic fallback from `PERFORMANCE_MODE_LOW_LATENCY` to `PERFORMANCE_MODE_NONE` if AAudio MMAP callbacks stall > 300 ms on Android 15/16/17 Qualcomm devices.
  - `acjit-v6` cache format unchanged (upgrades from `v0.1.10-lazy` keep their warm JIT cache).

## 0.1.10-lazy — 2026-12-09
- **Xiaomi/POCO Phantom Gamepad & TouchPad Menu Controls Fix (`MainActivity.java`, `TouchPad.java`, fixes #6, #7)**:
  - Hardened `isGamepad()` to require real controller buttons (`KEYCODE_BUTTON_A` + `KEYCODE_BUTTON_B`) and reject internal fingerprint/sensor/touchscreen joystick devices (`uinput-fpc`, `fingerprint`, `goodix`, `sensor`, etc.) that previously stole **XInput slot 0** on Xiaomi/POCO devices.
  - Ensured `TouchPad` always receives **XInput slot 0** when active (even when forced `Always` in settings), and added short-tap menu click passthrough in `TouchPad.java` so tapping menu items works alongside on-screen gamepad buttons.
- **In-Game DARE Audio Silence Fix (`jit/src/lower_fp.rs`, `jit/src/cache.rs`, `runtime/src/ac_dsound.c`, fixes #11)**:
  - Fixed `call_mmx_or_sse()` in the `v0.1.7+` XMM-SSA JIT (`acjit-v6` cache bump) to flush/reload XMM registers around `CVTPI2PS`, `CVTPS2PI`, and `CVTTPS2PI` (which previously read uninitialized `cpu.c_xmm[]` zeros instead of live SSA floats).
  - Restored DirectSound's write-cursor lead in `b_GetCurrentPosition()` / `b_Lock()` from `20 ms` back to `10 ms` (matching `v0.1.6` & Windows DirectSound/DARE expectations while keeping the larger ≥ 32 ms AAudio output buffer), and added lock/non-zero counters to the 10-second `DirectSound:` stats line.

## 0.1.9-lazy — 2026-12-08
- **Boot Stall & `Loading` Thread Starvation Fix (`jit/src/lower.rs`, `runtime/src/core.c`, `runtime/src/k32_core.c`, fixes #13, #14)**:
  - Lowered x86 `PAUSE` to a cooperative `tm_machine_yield()` instead of a no-op and reduced the Lazy JIT back-edge yield interval from `65,536` to `4,096` (`0xFFF`) backward branches so spinning guest threads immediately hand off the global machine lock.
  - Added acquire-atomic waiter tracking (`g_mach_waiters`) and **anti-starvation aging** (promotes any queued waiter bypassed ≥ 4 times) to `tm_machine_lock()` / `tm_machine_unlock()` so background `Loading` threads streaming 32 KB `DataPC.forge` chunks cannot starve against the main thread, and let `Sleep(0)` / `SwitchToThread()` briefly release the machine lock across `sched_yield()` when another thread is returning from host I/O.
- **Abstergo `signal 11` Regression Fix (`jit/src/lower.rs`, `jit/src/cache.rs`, addresses #6, #8, #9, #10)**:
  - Reverted the unsafe `v0.1.8-lazy` Dead-at-RET EFLAGS assumption (`acjit-v5` cache version bump) that dropped live flags across helper returns and crashed at `0x01473280` after the intro cutscene while keeping all `v0.1.6`/`v0.1.7` NEON, XMM-SSA, inline x87, and fast-call speedups.
- **Signal-Safe `TM_WATCHDOG` & Crash-Proof Guest Memory Dumps (`runtime/src/mem.c`, `runtime/src/core.c`, `runtime/src/thread.c`, fixes #14 watchdog crash)**:
  - Added lock-free `tm_mem_readable()` page-state guards to every guest memory read in `tm_dump_state()` so stack/header dumps never `SIGSEGV` on unmapped guard pages (`EFC2FFF0`).
  - Replaced asynchronous `SIGUSR2` delivery in `TM_WATCHDOG` with direct, signal-free inspection of each live thread's bound `recomp_cpu_t`.
- **Custom Vulkan Driver Import & Export Log for GitHub (`Launcher.java`, `VulkanDriverManager.java`, `vk_driver.cpp`, localized EN/DE/FR/IT/ES)**:
  - Added on-device Custom Vulkan Driver import (standard Adrenotools `.zip` with `meta.json` or raw `.so` via Android SAF) alongside `Auto | Bundled Turnip | System` with automatic safe fallback to System Vulkan on load failure.
  - Added **Export Log (GitHub)** (`ACTION_CREATE_DOCUMENT` `.txt`) with prepended diagnostic header (GPU, active Vulkan driver, resolution, quality preset, APK/JIT version) and teardown-spam filtering, plus fixed CI tag builds so GitHub Actions no longer clobbers release APKs with an ephemeral debug keystore (`#11`).

## 0.1.8-lazy — 2026-12-05
- **Lazy JIT Dead-at-RET EFLAGS Elimination & `acjit-v4` Codegen Optimization (`jit/src/lower.rs`, `jit/src/cache.rs`)**:
  - Verified across the entire `AssassinsCreedIIGame.exe` + `binkw32.dll` binary that zero `CALL` sites read arithmetic EFLAGS after `RET` (Win32/MSVC x86-32 ABI); marked arithmetic EFLAGS dead at `RET` while keeping external tail jumps conservatively flag-preserving.
  - Eliminates prologue/epilogue EFLAGS pack/unpack instructions and dead flag (`PF`/`popcnt`, `AF`, `OF`, `CF`, `SF`, `ZF`) calculations across ~99% of guest functions and unlocks full dead-flag removal after fused `LastCmp` (`CMP`/`SUB`/`TEST`/`UCOMI*`/`FCOMI*` + `Jcc`/`SETcc`/`CMOVcc`/`FCMOV*`) comparisons.
  - Reduces total ARM64 code size across all 25,465 swept functions from `49.95 MB` (`v0.1.6-lazy`) / `40.41 MB` (`v0.1.7-lazy`) down to **`35.55 MB`** (`-28.8%` vs `v0.1.6-lazy`, `-12.0%` vs `v0.1.7-lazy`, 0 errors) and speeds up on-device JIT compilation by **26.5%** (`40.57 s` → `29.82 s`), boosting warm host steady-state FPS by **+65%** (`32.8 fps` / `26.5 ms` → `54.1 fps` / `16.7 ms` even under CPU lavapipe).
  - Enabled `has_sse3`/`has_ssse3`/`has_sse42` on the x86-64 debug host ISA so Cranelift lowers native SIMD shuffles without `LibCall(X86Pshufb)`.

## 0.1.7-lazy — 2026-12-05
- **DirectSound Audio Stutter & Cutscene Delay Fix (`runtime/src/core.c`, `runtime/src/thread.c`, `runtime/src/ac_dsound.c`, `gfx/d3d9/d3d9_glue.cpp`, fixes #4)**:
  - Made the cooperative guest machine lock (`tm_machine_lock`) **priority-ordered** using Win32 `SetThreadPriority()`, so DARE audio streaming threads immediately preempt lower-priority worker threads instead of starving during heavy 3D frames.
  - Released the guest machine lock across Vulkan swapchain `Present()` and ensured a cooperative yield every frame even when below the FPS target.
  - Raised the AAudio ringbuffer floor to ≥ 32 ms (`max(burst * 6, 1536)` frames) and DirectSound's write-cursor safety margin from 10 ms to 20 ms to eliminate crackling/repeated audio chunks on Adreno 6xx and Mali devices.
- **Launcher Graphics Quality Presets & First-Boot Widescreen Fix (`Launcher.java`, `MainActivity.java`, `jni_main.c`, `android_wsi.cpp`, addresses #3, #4, #5)**:
  - Added **Graphics quality** (`In-game | High | Medium | Low (Performance)`) in Launcher Settings (EN/DE/FR/IT/ES), syncing `EnvironmentQuality`, `TextureQuality`, `ShadowQuality`, `ReflectionQuality`, `CharacterQuality`, `PostFX`, and `MultiSampleType` in `Assassin2.ini` while keeping `In-game` edits intact.
  - Creates `Assassin2.ini` at the exact device aspect ratio on first launch and removes legacy 5:4 `1280×1024` fallback modes from `android_wsi.cpp` so widescreen phones never stretch `1280×1024`.
- **Fast Zero-Allocation CPU DXT1/DXT3/DXT5 Fallback for Mali GPUs (`gfx/d3d9/dxt_decode.h`, `d3d9_locks.inc`, `d3d9_bridge.cpp`, addresses #5)**:
  - Replaced the allocating full-surface scalar DXT decoder with a zero-allocation sub-rect decoder (`decodeDXTRectInto`) writing pre-packed `uint32_t` RGBA8 pixels directly into the native D3D9 surface with exact multiply-shift reciprocals (no division in hot loops) and branchless unrolled 4×4 interior blocks.
  - Rate-limited `"CPU DXT fallback texture"` log output to eliminate hundreds of synchronous `fflush()` disk stalls during streaming on Mali-G57.
- **Lazy JIT ARM64 NEON, XMM/Flags SSA & Inline x87 Optimization (`jit/src/`, `acjit-v3` cache, addresses #3, #4, #5)**:
  - Lowered `MINPS`, `MAXPS`, `MINPD`, `MAXPD`, `RCPPS`, `RSQRTPS`, `CMPPS`, `CMPSS`, `PUNPCKLQDQ`/`UNPCKLPD`, and `PUNPCKHQDQ`/`UNPCKHPD` natively to Cranelift/NEON instead of falling back to C `SseOp` helpers in Havok physics and Scimitar skinning.
  - Added per-function XMM SSA register liveness tracking, dead entry-flag elimination, and inline x87 FPU lowering (`ac_jit_fp_recenter`) to cut guest CPU overhead across Adreno 6xx/7xx and Mali devices.

## 0.1.6-lazy — 2026-12-05
- **Render Resolution Selector in Launcher Settings (`Launcher.java`, `MainActivity.java`, `jni_main.c`, `android_wsi.cpp`)**:
  - Added **Resolution** (`Native | 900p | 720p (Balanced) | 540p (Performance)`) in Launcher Settings (localized EN/DE/FR/IT/ES), preserving each device's exact aspect ratio (e.g. `1280×720` / `960×540` on 16:9 handhelds like AYN Thor Max, `1600×720` on 20:9 phones) with zero stretching or black bars.
  - Presents directly via `ANativeWindow_setBuffersGeometry` (Android Hardware Composer upscaling with zero extra GPU blit), updates DXVK `getCurrentDisplayMode`/`getDesktopCoordinates`, keeps touch/mouse coordinates aligned, and syncs `DisplayWidth`/`DisplayHeight` in existing `Assassin2.ini` profiles.
- **Lazy JIT CPU Performance Pass (`jit/src/`, `acjit-v2` cache)**:
  - Added inline probe-0 fast-path dispatch for direct and indirect `CALL` instructions via `HelperId::MainTableSlots` (eliminating `ac_jit_call` / `OnceLock` / `run_loop` overhead on ~98% of guest calls), helping stabilize 30 fps on handhelds and mid/flagship SoCs.
  - Added native Cranelift / ARM64 NEON lowering for hot SSE vector ops (`SHUFPS`, `SHUFPD`, `PSHUFD`, `UNPCKLPS`/`PUNPCKLDQ`, `UNPCKHPS`/`PUNPCKHDQ`, `CVTPS2PD`, `CVTPD2PS`, `CVTDQ2PS`) and batched W^X slab loading for much faster warm-cache startup.
- **Low-RAM Memory Fixes (`runtime/src/mem.c`, `android/native/jni_main.c`)**:
  - `VirtualFree(..., MEM_DECOMMIT)` now returns decommitted host pages immediately via `madvise(MADV_DONTNEED)` and disables THP + enables adaptive DXVK low-RAM limits on ≤ 6 GB devices.

## 0.1.5-lazy — 2026-12-04
- **Redesigned AC2 On-Screen Touch Gamepad Layout (`TouchPad.java`)**:
  - Replaced the generic Xbox circle overlay with an AC2-native puppeteering touch layout:
    - **Left side**: `PAUSE` (`START`), `MAP` (`BACK`), `CAM` (`RS` / Parkour Mode), `CONFIRM` (`A`), vector crosshair target-lock (`LT`), and double-ring left analog stick.
    - **Right side**: quick-weapon bar (`MEDS` / `BLADE` / `SWORD` / `FISTS` mapped to D-pad), utility row (`INV` = `RB`, `MOVIE` = `LS`, `CENTER` = `LB`), and lower-right puppeteering cluster (`PROFILE` High-Profile toggle = `RT`, `HEAD` = `Y`, `PUNCH` = `X`, `GENTLE` = `B`, `FEET` = `A`), plus free-screen camera drag.

## 0.1.4-lazy — 2026-12-04
- **SELinux-Safe Auto-Turnip Detection for Adreno 6xx/7xx (`android/native/vk_driver.cpp`, fixes #2)**:
  - On Android 13/14+ OEM ROMs (such as Realme UI / ColorOS on Realme GT Neo 3T Snapdragon 870 / Adreno 650, OnePlus, Xiaomi, Samsung), SELinux blocks reading `/sys/class/kgsl/kgsl-3d0/gpu_model`, causing `Auto (Turnip)` to fall back silently to the broken stock Qualcomm Vulkan driver (flat gray environment, black face/mouth depth patches, blurry CPU DXT fallback textures).
  - Added a universal SELinux-safe system `libvulkan.so` `vkGetPhysicalDeviceProperties` probe (`vendorID == 0x5143` Qualcomm + `"Adreno ... 6xx/7xx"`) whenever kgsl sysfs is unreadable, while keeping Adreno 8xx and non-Qualcomm GPUs on the System driver.
  - Also logs the detected GPU model & chosen Vulkan driver directly into `ac2recomp.log` (`Copy Log`) for instant diagnostics.

## 0.1.3-lazy — 2026-12-04
- **Vortex-Style Android Mod Manager & Nexus Mods Hub (ported from Skyrim SE64 Android)**:
  - Added full in-app **Mod Manager** (`Ac2ModManagerDialog`, `Ac2ModCatalog`) accessible directly from the Launcher (`MODS` button with active mod badge, localized EN/DE/FR/IT/ES): supports `.CT`, `.zip`, `.forge`, `.asi`, and folder imports, priority load order (`▲`/`▼`), Profiles, Deploy/Purge, Conflict & VFS inspector, and per-script/option toggles (`Scripts .CT` tab).
  - Added built-in **★ Nexus Mods Hub & Direct Downloader** (`Ac2NexusModsClient`, `Ac2NexusModsDialog`, `nxm://assassinscreedii/...` deep-link handler): curated AC2 essentials led by **#132 Definitive AC2 Parkour Mod**, Trending/Updated/New feeds, direct Mod-ID/URL lookup, optional API Key for 1-tap Premium CDN downloads, and an integrated Nexus Browser WebView that catches Free/Slow/Manual downloads automatically.
- **Native On-Device Cheat Engine `.CT` AutoAssembler Engine & Virtual Mod VFS Overlay (`jit/src/ce_table.rs`, `runtime/src/k32_file.c`, `runtime/src/core.c`, `runtime/src/thread.c`)**:
  - Clean-room XML `.CT` parser + 2-pass x86-32 AutoAssembler powered by `iced-x86::Encoder` that assembles `[ENABLE]` scripts directly into a 4 MiB guest code-cave arena and patches guest PE hooks before `ac_jit_init` (with separate mod-salted ARM64/x86-64 JIT disk cache keys so vanilla and modded profiles never collide).
  - Added `SSE_HADDPS`/`HADDPD`/`HSUBPS`/`HSUBPD` lowering in `jit/src/mmx.rs` + `lower_fp.rs`.
  - Clean-room virtual `"EaglePatchAC2.asi"` `PadProxyPC::Update` bridge + live 16-button XInput sync (`buttonA..buttonRS`) so **Definitive AC2 Parkour Mod (`Definitive_AC2_v10.CT`, Nexus #132)** works out of the box with both physical controllers and on-screen touch controls — zero PC Cheat Engine or external DLLs required.
  - Non-destructive VFS file overlay (`<userDir>/mods/deployed/`) checked ahead of base game files for `.forge` / `Videos/` / `SoundData/` / `Resources/` overrides.
  - **Verified live on both Host x86-64 Lazy JIT and iPlay 60 Mini Turbo ARM64 (Snapdragon 6 Gen 1 / Adreno 710, Turnip Vulkan 1.4.335)**: **42 / 42** AutoAssembler scripts (**294** hooks, 392 KB code caves, 179/179 Cranelift-compiled cave functions, 16/16 live XInput button symbols) assembled and ran cleanly with **0** errors.

## 0.1.2-lazy — 2026-12-04
- **Bundled Mesa Turnip v26.0.0-R8 GMEM + `libadrenotools` for Qualcomm Adreno 6xx/7xx (`android/native/vk_driver.cpp`)**:
  - Live hardware testing on **iPlay 60 Mini Turbo (Snapdragon 6 Gen 1 / Adreno 710, driver `512.615.84`)** uncovered severe GMEM binning / tile-duplication & UI static-noise artifacts in Qualcomm's proprietary Vulkan 1.1 driver under DXVK 1.9 (reproduced identically in both AOT and Lazy JIT builds).
  - Bundled BSD-2-Clause `libadrenotools` + open-source MIT **Mesa Turnip v26.0.0-R8 GMEM** (`libvulkan_turnip.so`, Vulkan 1.4.335, with Adreno 710/720 descriptors) into the clean-room Lazy JIT APK (`7.9 MB`, **0** lifted game symbols, 16 KiB ELF alignment).
  - `AC_VK_DRIVER=auto` (default) detects `Adreno6*`/`Adreno7*` via `/sys/class/kgsl/kgsl-3d0/gpu_model`, probes `vkEnumeratePhysicalDevices` (`count > 0`) for guaranteed safe fallback to the system Vulkan driver on any unsupported GPU, and switches `AC_VSYNC=0` (MAILBOX) on Turnip while leaving Adreno 8xx (Odin 3) and non-Qualcomm GPUs on the System driver with `AC_VSYNC=1`.
  - Added **Vulkan Driver** (`Auto (Turnip) | Turnip | System`) selector to Launcher Settings in EN/DE/FR/IT/ES; bumped `versionCode = 3`, `versionName = "0.1.2"`.
  - **Verified live on hardware (iPlay 60 Mini Turbo, Snapdragon 6 Gen 1 / Adreno 710, Android 14)**: Auto-selects `Turnip Adreno (TM) 710 (Driver 25.99.99, Vulkan 1.4.335)`, completely eliminating all UI/bloom/3D tile-duplication artifacts; full end-to-end Lazy JIT cold + warm cache boot (25,617+ cached ARM64 functions) through SteamStub 3.1, Bink cinematics (27–29 fps with audio), Animus 2.0 Title Screen, Main Menu, Story Mode, and real-time 3D Abstergo gameplay.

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
