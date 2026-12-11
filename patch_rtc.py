#!/usr/bin/env python3
"""patch_rtc.py - dodaje do code.py TYLKO obsluge DS3231 (I2C 0x68, wspolny z OLED).
Nie rusza boot.py, deskryptora HID ani raportow myszy.
 - import adafruit_ds3231 + init po wyswietlaczu,
 - _sys_rtc = rtc.RTC() (rtc.RTC.datetime jest tylko do odczytu),
 - odczyt czasu z DS3231 przy starcie,
 - zapis czasu do DS3231 po SYNC z PC.
Tworzy code.py.bak przed zmiana. Uruchom w katalogu projektu: python patch_rtc.py
"""
import re, shutil

RTC_INIT = """\
try:
    hw_rtc = adafruit_ds3231.DS3231(i2c)
except Exception as error:
    hw_rtc = None
    print("RTC:", error)

_sys_rtc = rtc.RTC()
"""
RTC_BOOT_READ = """\
if hw_rtc is not None:
    try:
        _t = hw_rtc.datetime
        if 2020 <= _t.tm_year <= 2099:
            _sys_rtc.datetime = _t
            time_synced = True
            status = "Czas z RTC"
        else:
            print("RTC bez waznego czasu:", _t.tm_year)
    except Exception as error:
        print("Blad odczytu RTC:", error)

"""
RTC_WRITE = """\
            if hw_rtc is not None:
                try:
                    hw_rtc.datetime = time.localtime()
                except Exception as error:
                    print("Blad zapisu RTC:", error)
"""

def patch(text):
    notes = []
    if "adafruit_ds3231" not in text:
        text, n = re.subn(r"(import adafruit_ssd1306\n)", r"\1import adafruit_ds3231\n", text, count=1)
        notes.append("import " + ("OK" if n else "BRAK"))
    if "hw_rtc = adafruit_ds3231.DS3231(i2c)" not in text:
        text, n = re.subn(r"(display = adafruit_ssd1306\.SSD1306_I2C\([^\n]*\n)",
                          lambda m: m.group(1) + "\n" + RTC_INIT, text, count=1)
        notes.append("init " + ("OK" if n else "BRAK"))
    if "Czas z RTC" not in text:
        text, n = re.subn(r"(boot_reason = microcontroller\.nvm\[0\])",
                          lambda m: RTC_BOOT_READ + m.group(1), text, count=1)
        notes.append("odczyt " + ("OK" if n else "BRAK"))
    if "hw_rtc.datetime = time.localtime()" not in text:
        text, n = re.subn(r"(            time_synced = True\n)",
                          lambda m: m.group(1) + RTC_WRITE, text, count=1)
        notes.append("zapis " + ("OK" if n else "BRAK"))
    return text, notes

if __name__ == "__main__":
    with open("code.py", "r", encoding="utf-8") as f:
        text = f.read()
    new, notes = patch(text)
    print("code.py:", ", ".join(notes) or "bez zmian")
    if "BRAK" in " ".join(notes):
        print("NIE ZAPISANO - nie znaleziono miejsca wstawienia")
    elif new != text:
        shutil.copy2("code.py", "code.py.bak")
        with open("code.py", "w", encoding="utf-8", newline="") as f:
            f.write(new)
        print("zapisano (kopia: code.py.bak)")
