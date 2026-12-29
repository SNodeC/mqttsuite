#!/bin/bash
set -euo pipefail
export LC_ALL=C

# Keep SDK ABI suffixes.
# A link target that supplied only headers must not become a runtime pin.
{
    printf '%s\n' "$4" | tr ',' '\n' | awk '$1 !~ /^snodec-/ {print $1}'
    # HTTP loads the upgrade module by name for each installed subprotocol.
    find "$2/usr" -type f -name 'libsnodec-websocket-mqtt-*.so.*' -printf '%f\n' |
        sed -n 's/^libsnodec-websocket-mqtt-\(client\|server\)\.so\..*/snodec-websocket-\1/p'
    find "$2/usr" -type f \( -path '*/usr/bin/*' -o -name '*.so.*' \) -exec "$1" -d {} + |
        sed -n 's/.*(NEEDED).*\[lib\(snodec-[^.]\+\)\.so\..*\]/\1/p'
} | sort -u | awk -v version="$3" '
    NF {
        printf "%s%s", sep, $1
        if (version && $1 ~ /^snodec-/) {
            printf " (=%s)", version
        }
        sep = ", "
    }
    END { print "" }'
