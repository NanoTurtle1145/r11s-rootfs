#!/bin/sh
# Plasma Mobile 6.8.3 + Qt 6.12: mobiletaskswitcher fails to load because
# TaskList.qml uses a typed default parameter. Remove the annotation.
set -e
f=/usr/share/kwin/effects/mobiletaskswitcher/contents/ui/TaskList.qml
[ -f "$f" ] || { echo "not installed"; exit 0; }
cp -n "$f" "$f.bak-r11s" 2>/dev/null || true
sed -i 's/function setTaskOffsetValue(value: int, immediately/function setTaskOffsetValue(value, immediately/' "$f"
echo "patched $f (restart kwin or reboot)"
