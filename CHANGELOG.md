# Changelog

## 0.4.7 — 2026-11-27
- Second arm64 performance pass (Masyaf village square crowd on AYN Odin 3 at 3.07 GHz Standard
  mode: **42.6–44.8 → 48.8–51.1 fps**, `22.2–23.4 → 19.4–20.3 ms/frame`, **+57% FPS / −11.4 ms**
  from 0.4.4; Animus/Present Room/menus locked at **60.0 fps** with **10× lower CPU load**,
  `16.6 → 1.6 ms` `game+D3D`; ~14.2 ms / locked 60 fps in High Performance 4.32 GHz mode):
  - **`RECOMP_REG_ABI` register-passing ABI** (patch `0026`): every lifted function receives all
    8 x86 GPRs in ARM64 `w0..w7` and returns them as a 2-vector HVA (`v0, v1`), eliminating
    per-call/per-return `_cpu` GPR memory traffic; `ac_call_lifted` loads `w0..w7` and stores
    `stp q0, q1, [x28]`; lifted DLL exports (`binkw32.dll`, `d3d9bridge.dll`) separated cleanly
    from native `void(void)` shims via bit-0 tagged `ac_ic_cache` pointers.
  - **Direct `RECOMP_TAIL` sibling tail calls** (patch `0026`): 38,535 inter-function `jmp`/`jcc`
    sites to lifted targets now emit direct tail branches (`b sub_...`) instead of indirect
    dispatch, plus `xorps`/`xorpd`/`pxor reg, reg` XMM zero-idiom eliminating false entry loads.
  - **Asynchronous `D3DQUERYTYPE_OCCLUSION::GetData`** (`gfx/d3d9/`): eliminates mid-frame
    `D3DGETDATA_FLUSH` GPU pipeline stalls and the `sub_00AA40B0` `SwitchToThread()` spin-loop
    by polling with `flags = 0` and returning the last completed GPU pixel count when still in
    flight (`AC_SYNC_QUERY=1` restores synchronous stall).
  - **Zero-syscall `tm_machine_yield()`** for `SwitchToThread` / `Sleep(0)` / `tm_yield_hook`
    (hands off only when another guest thread is actually queued for the machine lock; kernel
    CPU share on the main thread dropped **8.10% → 0.85%**).
  - **Register-ABI D3D9 COM thunks** (`acD3D9CallBridgeReg`) and hidden 11-instruction naked
    ARM64 `ac_call_shim_reg` trampoline (`ac_call_shim_reg` dropped from 2.47% to <0.25%).

## 0.4.6 — 2026-11-27
- Major arm64 performance pass (Masyaf village square crowd on AYN Odin 3 at 3.07 GHz Standard
  mode: **31.8 → 42.6–44.8 fps**, `31.3 → 22.2–23.3 ms/frame`, **+35% FPS / −8.1 ms**; Animus &
  interiors locked at **60.0 fps**; reaches **60 fps** in Masyaf with the Odin 3 High Performance
  4.32 GHz profile):
  - Native 128-bit NEON SIMD codegen (`V128` vector union ops) and per-function local XMM registers
    in `pcrecomp` (patch `0025`, cuts hot matrix/frustum functions like `sub_00653400` from 457 → 96
    arm64 instructions, 4.0× faster).
  - Pinned guest CPU state (`x28`) and memory base (`x27`) across all lifted functions
    (`-ffixed-x27 -ffixed-x28` + `ac_call_lifted` trampoline), eliminating `mrs TPIDR_EL0` stalls
    and GOT loads on every lifted call.
  - Release-mode `RECOMP_FAST_CALLS` (inline 2048-entry L1 indirect-call cache without per-call
    `g_cur_func` / `g_icall_trace` writes), out-of-line `preserve_most` cold `ac_fp_recentre`
    without `c_fp_top` read-modify-writes, `-fno-stack-protector`, and `-march=armv8.1-a` LSE atomics.
  - Profile-guided LLD symbol ordering (`config/hot_order.txt`, 1,427 hot symbols packed contiguously
    at the front of `.text`) and expanded `-O2` hot file set (`config/hot_files.txt`, 127 files).
  - Direct O(1) COM handle pointer lookup in `d3d9_bridge.cpp`, `try/catch`-free fast path + ThinLTO
    on `ac_d3d9` (D3D9 bridge time −69%, `0.77 → 0.24 ms/frame`), 2 MB-aligned `MADV_HUGEPAGE` guest
    arena, `android:appCategory="game"` and Android ADPF (`APerformanceHintManager`) session hints.
- Fixed a docstring syntax error in `tools/run_lift.py`.

## 0.4.5 — 2026-11-26
- Start screen, import dialogs, settings and touch pad localized in English, German, French,
  Italian and Spanish; follows the device language and switches live from Settings → Language.
- Fixed ZIP import stripping so `Resources/` and `Videos/` are imported cleanly from ZIP archives.
- Release kit: top-level `./build.sh` (folder or ZIP), packed address-only function catalogs in
  `port/catalog/`, full `binkw32.dll` + extra catalog lifting in `tools/build_all.sh`, clean-tree
  audit script, `LICENSE`, `THIRD_PARTY_NOTICES.md`, English and German READMEs.

## 0.4.4 — 2026-11-24
- Dynamic vertex/index buffer shadowing in the D3D9 bridge (copies only changed 64-byte chunks on
  unlock; Masyaf ring-buffer copy volume 9.8 MB → 1.2 MB per frame).

## 0.4.3 — 2026-11-23
- Fixed single-frame checkerboard tile glitches on Adreno 830 by drawing full-screen `DrawPrimitiveUP`
  quads as single triangles (`drawQuadAsTriangle`) and presenting with VSync (`AC_VSYNC=1`).
- Hot-file `-O2` profile (`config/hot_files.txt`, 27 files) alongside `-O0` cold-file pool
  (`config/cold_files.txt`).

## 0.3.2 — 2026-11-23
- AAudio disconnect recovery and silence-fallback audio clock so dialogue and cut-scenes never stall
  if Android reroutes or disconnects the audio stream.
- Verified controller gameplay on device (walking, crowd interaction, camera, 30.0 fps).

## 0.3.1 — 2026-11-23
- DirectInput8 gamepad enumeration + automatic Xbox 360 profile selection when a controller or the
  on-screen touch pad is present.

## 0.2.0 — 2026-11-23
- Statically recompiled `binkw32.dll` (876 functions at `0x18000000`) for logo and intro video
  playback with audio through the DirectSound 8 software mixer (DS3D + AAudio).
- Language selection (German, English, French, Italian, Spanish texts/subtitles) with voice fallback
  to the installed language archives.
- On-screen Xbox-style touch pad and soft-keyboard button for profile names.

## 0.1.0 — 2026-11-23
- First Android arm64 build (`libacrecomp.so` via DXVK 1.9.2b + Vulkan): boots to title screen,
  profile creation, Animus main menu, and loads the first memory on AYN Odin 3.
