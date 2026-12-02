#!/usr/bin/env bash
set -euo pipefail

cd PipePipeClient
sudo setfacl -m "u:$USER:rw" /dev/kvm
mkdir -p "$ANDROID_AVD_HOME"
avdmanager create avd --name leadpipe-ci --device pixel_6 \
    --package 'system-images;android-30;aosp_atd;x86_64' </dev/null
"$ANDROID_HOME/emulator/emulator" -avd leadpipe-ci -port 5580 -accel on \
    -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader_indirect \
    >"$RUNNER_TEMP/emulator.log" 2>&1 &
emulator_pid=$!
trap 'kill "$emulator_pid" 2>/dev/null || true' EXIT
for _ in {1..120}; do
    if [[ $(timeout 5 adb shell getprop sys.boot_completed 2>/dev/null) == 1 ]]; then
        break
    fi
    sleep 3
done
[[ $(adb shell getprop sys.boot_completed) == 1 ]]
adb shell wm dismiss-keyguard
adb install -g app/build/outputs/apk/debug/*-x86_64-debug.apk
adb install -g app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
adb shell svc wifi disable
adb shell svc data disable
for _ in {1..30}; do
    if adb shell dumpsys connectivity | grep -E 'Active default network: (none|null)' >/dev/null; then break; fi
    sleep 1
done
package=$(python3 -c 'import json;print(json.load(open("app/build/outputs/apk/debug/output-metadata.json"))["applicationId"])')
tools/test-offline-cold-start.sh "$package"
classes=(
    org.schabi.newpipe.MainActivityHttpsDefaultsTest
    org.schabi.newpipe.TranslatedFormatValuesTest
    org.schabi.newpipe.database.playlist.PlaylistStreamDaoTest
    org.schabi.newpipe.fragments.list.channel.ChannelHeaderLayoutTest
    org.schabi.newpipe.player.EndScreenThumbnailHeightTest
    org.schabi.newpipe.player.playqueue.AutoQueueReplacementTest
    org.schabi.newpipe.player.playqueue.PlayQueueAdapterAppendTest
    org.schabi.newpipe.settings.DatabaseRestoreTest
    us.shandian.giga.get.DownloadConnectionFailureTest
    us.shandian.giga.get.DownloadRunnableFallbackTest
)
test_classes=$(IFS=,; echo "${classes[*]}")
adb shell am instrument -w --no-window-animation -e class "$test_classes" \
    "$package.test/androidx.test.runner.AndroidJUnitRunner" | tee "$RUNNER_TEMP/android-tests.log"
grep -E '^OK \([1-9][0-9]* tests?\)' "$RUNNER_TEMP/android-tests.log"
