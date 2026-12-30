#!/usr/bin/env bash
# Downloads and starts the Android emulator of machine.env, on a machine that is thrown away afterwards (docs/android.md).
#     emulator.sh <an empty folder>
# It needs /dev/kvm, and an Android SDK with adb in ANDROID_HOME. It accepts no licence: terms.py stops it when the
# operator has not, or when the terms are no longer the same.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
place=${1:?a folder to work in}
if [ "${ANDROID_CHECKS:-}" != on ]; then
  echo "Android checks are off: ANDROID_CHECKS is not \"on\" (docs/android.md)" >&2
  exit 1
fi
"${PYTHON:-python3}" "$here/terms.py"
. "$here/machine.env"
if [ ! -w /dev/kvm ]; then echo "/dev/kvm cannot be used here; without it the emulator is far too slow" >&2; exit 1; fi

sdk="$place/sdk"
mkdir -p "$sdk/system-images/$(dirname "$IMAGE_PLACE")" "$place/avd/phone.avd"
ln -s "$ANDROID_HOME/platform-tools" "$sdk/platform-tools"
ln -s "$ANDROID_HOME/platforms" "$sdk/platforms"

fetch() {     # <file> <size in bytes> <sha256> <where to unpack>. Only https, also when it is sent on to another address
  curl --proto '=https' --proto-redir '=https' --fail --silent --show-error --location --retry 3 --max-filesize "$2" \
       --output "$place/package.zip" "https://dl.google.com/android/repository/$1"
  if [ "$(stat --format %s "$place/package.zip")" != "$2" ]; then echo "$1 is not $2 bytes long" >&2; exit 1; fi
  echo "$3  $place/package.zip" | sha256sum --check --strict --quiet
  unzip -q "$place/package.zip" -d "$4"
  rm "$place/package.zip"
}
fetch "$EMULATOR_FILE" "$EMULATOR_SIZE" "$EMULATOR_SHA256" "$sdk"
fetch "$IMAGE_FILE" "$IMAGE_SIZE" "$IMAGE_SHA256" "$sdk/system-images/$(dirname "$IMAGE_PLACE")"
df -h "$place" | tail -n 1

# A small phone: 360 x 800 for a page, two pixels to each of its own.
cat > "$place/avd/phone.ini" <<INI
avd.ini.encoding=UTF-8
path=$place/avd/phone.avd
target=$(dirname "$(dirname "$IMAGE_PLACE")")
INI
cat > "$place/avd/phone.avd/config.ini" <<INI
avd.ini.encoding=UTF-8
AvdId=phone
abi.type=$(basename "$IMAGE_PLACE")
hw.cpu.arch=$(basename "$IMAGE_PLACE")
hw.cpu.ncore=4
hw.ramSize=4096
hw.lcd.width=720
hw.lcd.height=1600
hw.lcd.density=320
hw.keyboard=yes
hw.mainKeys=no
hw.gpu.enabled=yes
disk.dataPartition.size=6G
PlayStore.enabled=yes
image.sysdir.1=system-images/$IMAGE_PLACE/
tag.id=$(basename "$(dirname "$IMAGE_PLACE")")
INI

export ANDROID_SDK_ROOT="$sdk" ANDROID_HOME="$sdk" ANDROID_AVD_HOME="$place/avd"
adb="$sdk/platform-tools/adb"
options=(-avd phone -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -accel on -gpu swiftshader -camera-back none -camera-front none
         -no-metrics)       # an emulator that does not know this word any more does not start: then look for its new name
"$adb" start-server
nohup "$sdk/emulator/emulator" "${options[@]}" > "$place/emulator.log" 2>&1 < /dev/null &
emulator=$!

started=$SECONDS
until [ "$("$adb" -s emulator-5554 shell getprop sys.boot_completed 2> /dev/null | tr -d '\r')" = 1 ]; do
  if ! kill -0 "$emulator" 2> /dev/null || [ $((SECONDS - started)) -gt 600 ]; then
    echo "the emulator did not start; the end of what it said:" >&2
    tail -n 40 "$place/emulator.log" >&2
    exit 1
  fi
  sleep 3
done
echo "Android $("$adb" -s emulator-5554 shell getprop ro.build.version.release | tr -d '\r') started in $((SECONDS - started)) seconds"
# Its network goes off at once, before anything on it has much time to speak. Right before that comes the control for the later proofs: the
# phone reaches a listener of ours on this machine. When the network cannot be switched off, this script fails.
PYTHONPATH="$here/../.." ANDROID_SERIAL=emulator-5554 ADB="$adb" "${PYTHON:-python3}" -m tests.android.alone
echo "$((SECONDS - started)) seconds after the emulator was started"
