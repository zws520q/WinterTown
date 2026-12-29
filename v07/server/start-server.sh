#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
java=${WT_JAVA:-java}
heap_start=${WT_XMS:-2G}
heap_max=${WT_XMX:-6G}
if ! "$java" -version 2>&1 | grep -Eq 'version "17([."]|$)'; then
    printf '%s\n' 'Use Java 17 on PATH or set WT_JAVA to its executable.' >&2
    exit 1
fi
forge=forge-1.20.1-47.4.32-installer.jar
args=libraries/net/minecraftforge/forge/1.20.1-47.4.32/unix_args.txt
if [ ! -f "$args" ]; then
    if [ ! -f "$forge" ]; then
        curl -fL --proto '=https' -o "$forge" \
            "https://maven.minecraftforge.net/net/minecraftforge/forge/1.20.1-47.4.32/$forge"
    fi
    pin='7ace31fb1afec3ffb74c4c81dfc22c429aaa972035108d8809e502979958488a73e95b99028cb7c86d0cf8919bdefdba283230eee2db463b3e5e02519d46ff6b'
    if command -v sha512sum >/dev/null 2>&1; then
        printf '%s  %s\n' "$pin" "$forge" | sha512sum -c -
    else
        printf '%s  %s\n' "$pin" "$forge" | shasum -a 512 -c -
    fi
    "$java" -jar "$forge" --installServer
fi
exec "$java" "-Xms$heap_start" "-Xmx$heap_max" -XX:+UseG1GC -XX:MaxGCPauseMillis=100 \
    -Dfile.encoding=UTF-8 "@$args" nogui
