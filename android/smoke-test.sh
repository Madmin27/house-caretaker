#!/bin/bash
# Opens every screen on an emulator or a connected phone and fails when the app crashes. Pictures go to screens/.
set -e
APP=io.github.madmin27.housecaretaker
mkdir -p screens
adb install -r -g app/build/outputs/apk/debug/app-debug.apk
adb logcat -c
adb shell dumpsys deviceidle whitelist +$APP >/dev/null       # the question about the battery would cover the screen
adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard || true
adb shell am start -W -n $APP/.ui.MainActivity

tap() {   # tap the element with this text
  for _ in 1 2 3 4 5 6 7 8; do             # the dump fails while the face is moving
    adb shell uiautomator dump /sdcard/ui.xml 2>&1 | tail -1
    adb shell cat /sdcard/ui.xml > ui.xml 2>/dev/null || true
    grep -q "text=\"$1\"" ui.xml && break; sleep 1
  done
  read -r X Y < <(python3 - "$1" <<'P'
import re, sys
for t, a, b, c, d in re.findall(r'text="([^"]*)".*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', open("ui.xml").read()):
    if t == sys.argv[1]: print((int(a) + int(c)) // 2, (int(b) + int(d)) // 2); break
else: sys.exit("not on the screen: " + sys.argv[1])
P
  ) || { echo "cannot find $1"; exit 1; }
  adb shell input tap "$X" "$Y"; sleep 2
}
shot() { adb exec-out screencap -p > "screens/$1.png"; }
alive() { adb shell pidof $APP >/dev/null || { adb logcat -d -s AndroidRuntime:E; echo "the app has crashed"; exit 1; }; }

sleep 8; alive
(tap "GOT IT") || true          # Android explains full screen once
sleep 1; shot face
tap "Drive test"; shot drive; alive; tap "Close"
tap "Mind"; shot mind; alive; tap "Close"
tap "Settings"; shot settings; alive
tap "Türkçe"; shot turkish; alive
adb shell input tap 1725 312; sleep 4; shot watch; alive            # keep watch: starts the listening service
adb shell dumpsys activity services $APP | grep -q WatchService || { echo "the watch service is not running"; exit 1; }
adb logcat -d -s WatchService:I | grep -q "sound model ready" || { adb logcat -d -s WatchService; echo "the sound model does not run"; exit 1; }
tap "Kapat"
adb shell input tap 900 500; sleep 6; shot talk; alive
if adb logcat -d -s AndroidRuntime:E | grep -q FATAL; then adb logcat -d -s AndroidRuntime:E; exit 1; fi
adb shell am force-stop $APP
adb shell run-as $APP cat shared_prefs/settings.xml | sed 's/name="mind" value="false"/name="mind" value="true"/' > settings.xml      # the switch lies further down than this screen is high
grep -q 'name="mind" value="true"' settings.xml || { cat settings.xml; echo "no settings"; exit 1; }
adb push settings.xml /data/local/tmp/settings.xml; adb shell chmod 644 /data/local/tmp/settings.xml; adb shell run-as $APP cp /data/local/tmp/settings.xml shared_prefs/settings.xml
adb shell am start -W -n $APP/.ui.MainActivity; sleep 25; alive
adb logcat -d -s Eyes | tail -5
adb logcat -d -s Eyes | grep -q "object model ready" || { echo "the camera or the object model does not run"; exit 1; }
tap "Akıl"; shot mind_on; alive; tap "Kapat"
# sleep and wake up as if the board had heard something
adb shell am broadcast -n $APP/.Poke --es do sleep; sleep 2; adb shell input keyevent KEYCODE_SLEEP; sleep 5
adb shell dumpsys power | grep -m1 mWakefulness= ; adb shell dumpsys power | grep -q "mWakefulness=Awake" && { echo "the screen is still on"; exit 1; }
adb shell am broadcast -n $APP/.Poke --es do sound; sleep 25; shot woken; alive
adb logcat -d -s Sleeper Thinker Eyes WatchService | tail -20
adb shell dumpsys power | grep -q "mWakefulness=Awake" || { echo "the phone did not wake up"; exit 1; }
adb logcat -d -s Thinker | grep -q "woken by SOUND" || { echo "it did not have a look"; exit 1; }
if adb logcat -d -s AndroidRuntime:E | grep -q FATAL; then adb logcat -d -s AndroidRuntime:E; exit 1; fi
echo "no crash"
