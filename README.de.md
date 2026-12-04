# Assassin's Creed II (PC) – Android-Port

Die PC-Version von **Assassin's Creed II** als native Android-App (arm64), offline spielbar mit
lokalen Spielständen. Zwei Editionen werden aus derselben Codebasis unterstützt:

- **Lazy-JIT-Edition (Empfohlen — Direkt-APK, kein PC-Build nötig):** Lade die Clean-Room-APK
  (~8 MB, **null** urheberrechtlich geschützter Spielcode oder Assets, inkl. gebündeltem MIT-Mesa-Turnip
  v26.0.0-R8 für Adreno-6xx/7xx-GPUs) aus den [Releases](https://github.com/zwaetschge/assassins-creed-2-android/releases)
  oder baue sie mit `./build.sh --lazy`. Importiere deinen legal erworbenen **PC-Steam-Ordner von
  Assassin's Creed II** (oder ein ZIP) im Launcher; SteamStub 3.1 wird transparent im Speicher
  entschlüsselt und ein On-Device-JIT (Rust `iced-x86` + Cranelift ARM64) kompiliert ausgeführte
  x86-Funktionen aus `AssassinsCreedIIGame.exe` und `binkw32.dll` in einen persistenten,
  ASLR-sicheren Cache (`acjit-v1`).
- **Experten-AOT-Edition (Selbstbau):** Die statische Ahead-of-Time-Rekompilierung (`./build.sh
  "/pfad/zu/Assassin's Creed 2"`) übersetzt alle 294.302+ x86-Funktionen vorab nach C und
  kompiliert sie mit Clang `-O1`/`-O2` + Register-ABI + ThinLTO für maximale Performance.

In beiden Modi ersetzt eine eigene Win32-Laufzeitumgebung kernel32/user32/Winsock/DirectInput/
XInput/DirectSound/Orbit R2, Direct3D 9 läuft über DXVK-Native auf Vulkan und Audio über AAudio.
Kein Emulator, kein Wine, kein Box64. *Assassin's Creed* ist eine Marke von Ubisoft; dieses Projekt
steht in keiner Verbindung zu Ubisoft oder Valve.

*English version: [README.md](README.md)*

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/images/abstergo-lab.jpg" alt="Desmond und Lucy im Abstergo-Labor auf dem AYN Odin 3"><br><sub>Abstergo-Labor auf dem AYN Odin 3 (Echtzeit-3D-Gameplay)</sub></td>
    <td width="50%"><img src="docs/images/animus-console.jpg" alt="Desmond und Lucy an der Animus-Konsole"><br><sub>An der Animus-Konsole mit Lucy</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/subject16-wall.jpg" alt="Subjekt-16-Wand mit Adlerauge in Abstergo"><br><sub>Leuchtende Subjekt-16-Wand (Adlerauge)</sub></td>
    <td width="50%"><img src="docs/images/title-screen.jpg" alt="Assassin's Creed II Animus-2.0-Titelbildschirm"><br><sub>Animus-2.0-Titelbildschirm</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/main-menu.jpg" alt="Hauptmenü mit DNA-Helix und Controller-Symbolen"><br><sub>Hauptmenü mit DNA-Helix und Controller-Symbolen</sub></td>
    <td width="50%"><img src="docs/images/intro-bink.jpg" alt="Intro-Rückblick über statisch rekompilierte binkw32.dll"><br><sub>Intro-Video über statisch rekompilierte binkw32.dll</sub></td>
  </tr>
</table>

## Status

v0.1.3 (Lazy JIT + Vortex-Mod-Manager, Nexus-Mods-Hub & nativer `.CT`-AutoAssembler u. a. für den [Definitive AC2 Parkour Mod #132](https://www.nexusmods.com/assassinscreedii/mods/132) + gebündeltes Mesa Turnip für Adreno 6xx/7xx) & v0.1.1 (AOT). Aktuelle Host- und Geräte-Nachweise stehen in
[`port/RECOMP_STATUS.md`](port/RECOMP_STATUS.md).

## Schnellstart (Lazy-JIT-APK — ohne PC-Build)

1. `AssassinsCreed2-Android-*-lazy.apk` aus den [Releases](https://github.com/zwaetschge/assassins-creed-2-android/releases) auf deinem ARM64-Android-Gerät installieren (Android 10+, Vulkan 1.1+).
2. **AC II Recomp → Spieldaten importieren** öffnen und deinen legal erworbenen **PC-Steam-Ordner von Assassin's Creed II** (oder ein ZIP, ~5,8 GB) auswählen.
3. **SPIELEN** tippen (Start #1 kompiliert benötigte Funktionen direkt auf dem Gerät in den persistenten JIT-Cache; ab Start #2 direkt aus dem Cache).

## Voraussetzungen

- Deine eigene PC-Kopie von **Assassin's Creed II (Steam)** mit exakt diesen SHA-256-Prüfsummen
  (`port/ref-hashes.sha256`):
  - `AssassinsCreedIIGame.exe`: `a4ba454b0e2a9190a42db631574b694cc0dbdcec750106c1b0364b70a6e4d17e`
  - `binkw32.dll`: `ad55ec64a893f233ac648ac974562f53736003b17bfd14527e66b3ffc8c2cdcb`
- Zum Selbstbau: ein Rechner mit **Docker**; `--lazy` benötigt **~4 GB RAM / ~8 GB Speicher**,
  Experten-AOT benötigt **≥ 32 GB RAM / ~40 GB Speicher**.
- Zum Spielen: ein Android-Gerät mit 64-Bit-ARM, **Vulkan 1.1+**, Android 10+ und **~7 GB freiem Speicher**.

## Bauen

```sh
./build.sh --lazy                               # Clean-Room Lazy-JIT-APK (ohne Spieldaten)
./build.sh "/pfad/zu/Assassin's Creed 2"        # Experten-AOT-APK aus PC-Spielordner
#  oder: ./build.sh "/pfad/zu/AssassinsCreed2.zip"
```

Ergebnis: `out/AssassinsCreed2-Android-<version>-lazy.apk` oder `out/AssassinsCreed2-Android-<version>.apk`.

## Lizenz

Eigener Code, Werkzeuge und Laufzeitumgebung in diesem Repository stehen unter der MIT-Lizenz
(`LICENSE`). Drittanbieter-Abhängigkeiten behalten ihre eigenen Lizenzen (`THIRD_PARTY_NOTICES.md`).
