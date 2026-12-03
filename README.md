# Assassin's Creed II (PC) – Android port (build it yourself)

The PC version of **Assassin's Creed II** as a native Android app (arm64), playable offline with
local savegames. The port is a **static recompilation**: the x86 code of `AssassinsCreedIIGame.exe`
(and the bundled `binkw32.dll` video decoder) is translated ahead of time to C and compiled natively
for ARM64 with the Android NDK. A custom Win32 runtime replaces kernel32/user32/Winsock/DirectInput/
XInput/DirectSound/Orbit R2, Direct3D 9 runs on Vulkan through DXVK, and audio goes through AAudio.
No emulator, no Wine, no Box64.

**There is no prebuilt APK here and nothing from the game.** You build the APK yourself from
**your own** PC copy: the build translates your EXE and `binkw32.dll` on your machine. This
repository only holds tools, the runtime, lifter patches and address-only function catalogs (no
game code). The app later imports the game data (`DataPC*.forge`, `SoundData/`, `Resources/`,
`Videos/`, `DefaultBindings.map`, `localization.lang`) from your copy on the device. *Assassin's
Creed* is a trademark of Ubisoft; this project is not affiliated with or endorsed by Ubisoft or Valve.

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

Early bring-up (v0.1.0). See [`port/RECOMP_STATUS.md`](port/RECOMP_STATUS.md) for current host and
device verification status.

## What you need

- Your PC copy of **Assassin's Creed II (Steam)** matching these exact SHA-256 hashes
  (`port/ref-hashes.sha256`):
  - `AssassinsCreedIIGame.exe`: `a4ba454b0e2a9190a42db631574b694cc0dbdcec750106c1b0364b70a6e4d17e`
  - `binkw32.dll`: `ad55ec64a893f233ac648ac974562f53736003b17bfd14527e66b3ffc8c2cdcb`
- To build: a machine with **Docker** (Linux, macOS, or Windows with WSL2), **≥ 32 GB RAM**,
  **~40 GB free disk** and internet access.
- To play: an Android device with 64-bit ARM, **Vulkan 1.1+**, Android 10+, and **~7 GB free
  storage** for the APK and imported game data.

## Build

```sh
./build.sh "/path/to/Assassin's Creed 2"       # PC game folder
#  or: ./build.sh "/path/to/AssassinsCreed2.zip"
```

Result: `out/AssassinsCreed2-Android-<version>.apk`.

## License

Own code, tools and runtime in this repository are MIT-licensed (`LICENSE`). Third-party dependencies
(`third_party/`) keep their own licenses (`THIRD_PARTY_NOTICES.md`).
