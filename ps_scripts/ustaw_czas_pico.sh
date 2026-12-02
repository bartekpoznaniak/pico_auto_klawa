#!/usr/bin/env bash
set -euo pipefail

# Znajdź wszystkie porty Raspberry Pi Pico (VID 2e8a)
PORTS=()
for dev in /dev/ttyACM*; do
    [ -e "$dev" ] || continue
    if udevadm info -q property -n "$dev" 2>/dev/null | grep -qi "ID_VENDOR_ID=2e8a"; then
        PORTS+=("$dev")
    fi
done

if [ ${#PORTS[@]} -eq 0 ]; then
    echo "Błąd: Nie znaleziono Raspberry Pi Pico (VID 2e8a)." >&2
    exit 1
fi

echo "Znalezione porty Pico: ${PORTS[*]}"

# Wybierz ostatni port (w CircuitPython z usb_cdc.data jest to zazwyczaj /dev/ttyACM1)
PORT="${PORTS[-1]}"
echo "Używam portu danych: $PORT"

# Konfiguracja portu szeregowego
stty -F "$PORT" 115200 raw -echo -echoe -echok hupcl

# Otwarcie portu
exec 3<> "$PORT"
sleep 0.3

# Wysłanie czasu
MESSAGE="TIME,$(date +'%Y,%m,%d,%H,%M,%S')"
printf "%s\r\n" "$MESSAGE" >&3
echo "Wysłano: $MESSAGE"

# Odczyt odpowiedzi (ignorujemy ewentualne logi BTN14, jeśli trafimy na jeden wspólny port)
FOUND=0
for _ in {1..10}; do
    if read -r -t 1 RESPONSE <&3; then
        RESPONSE="${RESPONSE%$'\r'}"
        echo "Odebrano: $RESPONSE"
        if [[ "$RESPONSE" != BTN14* ]]; then
            FOUND=1
            break
        fi
    else
        break
    fi
done

exec 3>&-

if [ $FOUND -eq 0 ]; then
    echo "Uwaga: Odebrano tylko logi statusu lub brak potwierdzenia czasu." >&2
fi
