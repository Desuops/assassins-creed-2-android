# Assassin's Creed II (PC) – Android-Port (Selbstbau)

Die PC-Version von **Assassin's Creed II** als native Android-App (arm64), offline spielbar mit
lokalen Spielständen. Der Port ist eine **statische Rekompilierung**: der x86-Code von
`AssassinsCreedIIGame.exe` (und dem mitgelieferten `binkw32.dll`-Videodecoder) wird im Voraus nach C
übersetzt und mit dem Android-NDK nativ für ARM64 kompiliert. Eine eigene Win32-Laufzeitumgebung
ersetzt kernel32/user32/Winsock/DirectInput/XInput/DirectSound/Orbit R2, Direct3D 9 läuft über DXVK
auf Vulkan und Audio über AAudio. Kein Emulator, kein Wine, kein Box64.

**Hier gibt es keine fertige APK und nichts aus dem Spiel.** Du baust die APK selbst aus **deiner
eigenen** PC-Kopie. Dieses Repository enthält ausschließlich eigenen Code, Werkzeuge, Lifter-Patches
und reine Adress-Kataloge (keinen Spielcode). Die App importiert auf dem Gerät die Spieldaten
(`DataPC*.forge`, `SoundData/`, `Resources/`, `Videos/`, `DefaultBindings.map`, `localization.lang`)
aus deiner Kopie. *Assassin's Creed* ist eine Marke von Ubisoft; dieses Projekt steht in keiner
Verbindung zu Ubisoft oder Valve.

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

Frühe Bring-up-Phase (v0.1.0). Aktuelle Host- und Geräte-Nachweise stehen in
[`port/RECOMP_STATUS.md`](port/RECOMP_STATUS.md).

## Voraussetzungen

- Deine eigene PC-Kopie von **Assassin's Creed II (Steam)** mit exakt diesen SHA-256-Prüfsummen
  (`port/ref-hashes.sha256`):
  - `AssassinsCreedIIGame.exe`: `a4ba454b0e2a9190a42db631574b694cc0dbdcec750106c1b0364b70a6e4d17e`
  - `binkw32.dll`: `ad55ec64a893f233ac648ac974562f53736003b17bfd14527e66b3ffc8c2cdcb`
- Zum Bauen: ein Rechner mit **Docker**, **≥ 32 GB RAM**, **~40 GB freiem Speicher** und Internetzugang.
- Zum Spielen: ein Android-Gerät mit 64-Bit-ARM, **Vulkan 1.1+**, Android 10+ und **~7 GB freiem Speicher**.

## Bauen

```sh
./build.sh "/pfad/zu/Assassin's Creed 2"       # PC-Spielordner
#  oder: ./build.sh "/pfad/zu/AssassinsCreed2.zip"
```

Ergebnis: `out/AssassinsCreed2-Android-<version>.apk`.

## Lizenz

Eigener Code, Werkzeuge und Laufzeitumgebung in diesem Repository stehen unter der MIT-Lizenz
(`LICENSE`). Drittanbieter-Abhängigkeiten behalten ihre eigenen Lizenzen (`THIRD_PARTY_NOTICES.md`).
