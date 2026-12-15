#!/bin/bash
# Sanal telefonda uygulamayı kurar, açar ve ekran görüntüleri alır.
PK=io.github.msari142.umutdefteri
mkdir -p ekran
cek() { adb exec-out screencap -p > "ekran/$1.png"; }
adb install UmutDefteri.apk || exit 1
adb logcat -c
adb shell am start -W -n $PK/.MainActivity
sleep 25; cek 1-ana
adb shell input tap 540 1500; sleep 8; cek 2-yazi
for i in 1 2 3 4 5 6 7 8; do adb shell input swipe 540 1800 540 500 150; done
sleep 3; cek 3-yazi-alt
adb shell input keyevent 4; sleep 5; cek 4-geri
adb shell cmd uimode night yes; sleep 8; cek 5-gece
adb shell svc wifi disable; adb shell svc data disable; sleep 4
adb shell am force-stop $PK; adb shell am start -W -n $PK/.MainActivity; sleep 10; cek 6-cevrimdisi
adb logcat -d > ekran/log.txt
adb shell pidof $PK || { echo "UYGULAMA KAPANDI"; exit 1; }
! grep -A20 "FATAL EXCEPTION" ekran/log.txt
