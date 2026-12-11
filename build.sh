#!/bin/sh
# Builds the Android APK in Docker:
#   ./build.sh --lazy                              (clean-room Lazy JIT APK, zero game files needed)
#   ./build.sh --ac3-probe [source ZIP]             (build the recovered AC3 diagnostic snapshot)
#   ./build.sh "/path/to/Assassin's Creed 2"       (Expert AOT APK from your extracted game folder)
#   ./build.sh "/path/to/AssassinsCreed2.zip"      (Expert AOT APK from a ZIP of your game folder)
# Result: out/AssassinsCreed2-Android-<version>-lazy.apk or out/AssassinsCreed2-Android-<version>.apk
set -e
cd "$(dirname "$0")"
ARG1=${1:?usage: ./build.sh --lazy | --ac3-probe [source ZIP] | <game folder or ZIP>}
if [ "$ARG1" = "--ac3-probe" ]; then
  shift
  sh tools/build_ac3_probe.sh "$@"
  exit 0
fi
# The Android SDK/NDK tools only exist for x86-64 Linux; on ARM hosts (Apple Silicon) Docker emulates it.
docker build --platform linux/amd64 -t ac2-build build
mkdir -p work/home
if [ "$ARG1" = "--lazy" ]; then
  docker run --rm --platform linux/amd64 -u "$(id -u):$(id -g)" -e HOME=/w/work/home \
    ${JOBS:+-e JOBS=$JOBS} \
    -v "$PWD:/w" ac2-build sh /w/tools/build_lazy_all.sh
  exit 0
fi
GAME=$ARG1
[ -e "$GAME" ] || { echo "$GAME does not exist"; exit 2; }
GAME_ABS=$(cd "$(dirname "$GAME")" && pwd)/$(basename "$GAME")
docker run --rm --platform linux/amd64 -u "$(id -u):$(id -g)" -e HOME=/w/work/home \
  ${JOBS:+-e JOBS=$JOBS} ${LIFT_JOBS:+-e LIFT_JOBS=$LIFT_JOBS} \
  ${GUEST_OPT:+-e GUEST_OPT=$GUEST_OPT} ${GUEST_HOT_OPT:+-e GUEST_HOT_OPT=$GUEST_HOT_OPT} \
  -v "$PWD:/w" -v "$GAME_ABS:/game:ro" ac2-build sh /w/tools/build_all.sh /game
