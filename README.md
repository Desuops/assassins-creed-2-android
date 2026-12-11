# Assassin's Creed II (PC) – Android port

The PC version of **Assassin's Creed II** as a native Android app (arm64), playable offline with
local savegames. Two editions are supported from the same codebase:

- **Lazy JIT Edition (Recommended — Direct APK, no PC build required):** Download the clean-room
  APK (~8 MB, **zero** copyrighted game code or assets, includes bundled MIT Mesa Turnip v26.0.0-R8
  for Adreno 6xx/7xx GPUs) from [Releases](https://github.com/zwaetschge/assassins-creed-2-android/releases)
  or build it with `./build.sh --lazy`. Import your legally owned **PC Steam Assassin's Creed II**
  folder or ZIP in the launcher; SteamStub 3.1 decrypts transparently in memory and an on-device
  Rust `iced-x86` + Cranelift ARM64 JIT compiles encountered x86 functions from
  `AssassinsCreedIIGame.exe` and `binkw32.dll` into a persistent ASLR-safe cache (`acjit-v1`).
- **Expert AOT Edition (Build it yourself):** Ahead-of-time static recompilation (`./build.sh
  "/path/to/Assassin's Creed 2"`) translates all 294,302+ x86 functions to C and compiles them
  natively for ARM64 with Clang `-O1`/`-O2` + register-ABI + ThinLTO for maximum performance.

In both modes a custom Win32 runtime replaces kernel32/user32/Winsock/DirectInput/XInput/DirectSound/
Orbit R2, Direct3D 9 runs on Vulkan through DXVK-Native, and audio goes through AAudio. No emulator,
no Wine, no Box64. *Assassin's Creed* is a trademark of Ubisoft; this project is not affiliated with
or endorsed by Ubisoft or Valve.

*Deutsche Version: [README.de.md](README.de.md)*

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/images/abstergo-lab.jpg" alt="Desmond and Lucy in the Abstergo laboratory on the AYN Odin 3"><br><sub>Abstergo laboratory on the AYN Odin 3 (real-time 3D gameplay)</sub></td>
    <td width="50%"><img src="docs/images/animus-console.jpg" alt="Desmond and Lucy at the Animus console"><br><sub>At the Animus console with Lucy</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/subject16-wall.jpg" alt="Subject 16 Eagle Vision wall in Abstergo"><br><sub>Subject 16's glowing Eagle Vision wall</sub></td>
    <td width="50%"><img src="docs/images/title-screen.jpg" alt="Assassin's Creed II Animus 2.0 title screen"><br><sub>Animus 2.0 title screen (German UI)</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/main-menu.jpg" alt="Main menu with DNA helix and controller glyphs"><br><sub>Main menu with DNA helix and controller glyphs</sub></td>
    <td width="50%"><img src="docs/images/intro-bink.jpg" alt="Intro recap cutscene decoded by statically recompiled binkw32.dll"><br><sub>Intro video via statically recompiled binkw32.dll</sub></td>
  </tr>
</table>

## Status

v0.1.3 (Lazy JIT + Vortex-style Mod Manager, Nexus Mods Hub & native `.CT` AutoAssembler for mods like [Definitive AC2 Parkour Mod #132](https://www.nexusmods.com/assassinscreedii/mods/132) + bundled Mesa Turnip for Adreno 6xx/7xx) & v0.1.1 (AOT). See [`port/RECOMP_STATUS.md`](port/RECOMP_STATUS.md) for current host and
device verification status.

## Quick Start (Lazy JIT APK — No PC Build Needed)

1. Download and install `AssassinsCreed2-Android-*-lazy.apk` from [Releases](https://github.com/zwaetschge/assassins-creed-2-android/releases) on your ARM64 Android device (Android 10+, Vulkan 1.1+).
2. Open **AC II Recomp → Import Game Data** and pick your legally owned **PC Steam Assassin's Creed II** folder or ZIP (~5.8 GB).
3. Tap **PLAY** (Boot #1 compiles encountered functions on-device into a persistent JIT cache; Boot #2+ starts directly from cache).

## What you need

- Your PC copy of **Assassin's Creed II (Steam)** matching these exact SHA-256 hashes
  (`port/ref-hashes.sha256`):
  - `AssassinsCreedIIGame.exe`: `a4ba454b0e2a9190a42db631574b694cc0dbdcec750106c1b0364b70a6e4d17e`
  - `binkw32.dll`: `ad55ec64a893f233ac648ac974562f53736003b17bfd14527e66b3ffc8c2cdcb`
- To build yourself: a machine with **Docker** (Linux, macOS, or Windows with WSL2); `--lazy` needs
  **~4 GB RAM / ~8 GB disk**, Expert AOT needs **≥ 32 GB RAM / ~40 GB disk**.
- To play: an Android device with 64-bit ARM, **Vulkan 1.1+**, Android 10+, and **~7 GB free
  storage** for the APK and imported game data.

## Build

```sh
./build.sh --lazy                               # Clean-room Lazy JIT APK (no game files needed)
./build.sh "/path/to/Assassin's Creed 2"        # Expert AOT APK from PC game folder
#  or: ./build.sh "/path/to/AssassinsCreed2.zip"
```

Result: `out/AssassinsCreed2-Android-<version>-lazy.apk` or `out/AssassinsCreed2-Android-<version>.apk`.

### Recovered AC3 diagnostic build

The recovered AC3 snapshot recognizes `AC3SP.exe` and can run a generic x86 diagnostic probe;
it is not a playable AC3 port. Build it from the recovered source ZIP with:

```sh
./build.sh --ac3-probe "/path/to/assassins-creed-2-android-main.zip"
```

In the original recovery Codespace, the ZIP has already been extracted, so `./build.sh --ac3-probe`
uses that local snapshot. The build does not package game files. It writes
`out/AssassinsCreed3-Android-<version>-diagnostic.apk`; install it, import your own AC3 files, and
use its diagnostics controls for device testing. Full game data is needed for gameplay, not to
build this diagnostic APK. It uses a separate `ch.plum.ac3probe` Android package and is labeled
as an AC3 diagnostic probe so it can be installed alongside the AC2 app. Its DXVK D3D11 path now
uses the Vulkan features actually reported by the device for optional capabilities, and logs
capability details if no requested D3D11 feature level is available. The diagnostics action
includes the current and previous session snapshots plus Android's recorded process-exit reason
and available native trace. Native crash context also records the last guest x86 instruction VA
reached by the lazy JIT, alongside the host PC and guest registers. Periodic snapshots remain the
fallback for force-stops and other terminations Android does not allow the app to intercept. The
recovered bridge also exposes `IDXGIDevice1` and accepts it in `IDXGIFactory::CreateSwapChain`,
addressing the null-device path identified in the latest crash log. Its build now fetches a
checksum-pinned vkd3d 1.4 source archive and builds the HLSL-to-DXBC compiler used by the observed
`D3DCompile` `VSMain`/`vs_4_0` call, including a guest-visible `ID3DBlob`. Macro/include callbacks
and nonzero compiler flags are explicitly reported as unsupported rather than treated as success;
the actual AC3 shader path still needs device testing. It also maps the PE image before shim
registration allocates guest-heap pages, preventing AC3's large fixed-base image from overlapping
the runtime allocator. The D3D11 bridge now handles context `Map`/`Unmap` with guest-addressable
staging buffers and copyback, and marshals resource type/descriptor queries instead of exposing
host pointers to the 32-bit game. This mapping path is source-checked but still needs device testing;
unsupported or unstageable resource layouts return explicit HRESULT errors. The probe's main menu
and in-game overlay also offer **Save Full Diagnostics (File)**, which streams saved snapshots,
crash context, and complete runtime logs to a text file through Android's Save As picker. Full
clipboard copying is blocked above 512 KiB to avoid hanging Android's System UI.
If native texture creation fails for BC1/BC2/BC3, the recovered D3D11 bridge now decodes uploaded
subresources to RGBA8 and translates shader-resource-view formats while preserving the guest
texture descriptor. This fallback uses more GPU memory and needs device testing.
The offline Uplay `UPLAY_ACH_GetAchievements` shim now returns a valid empty-list structure instead
of reporting success with a null list, matching the behavior expected by the observed AC3 call path.

## License

Own code, tools and runtime in this repository are MIT-licensed (`LICENSE`). Third-party dependencies
(`third_party/`) keep their own licenses (`THIRD_PARTY_NOTICES.md`).
