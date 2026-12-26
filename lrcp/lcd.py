# Enhanced-LRC (word-timed) lyrics player for a 16x2 I2C LCD on MicroPython.
# Save your LRC file to the board as LRC_PATH, then run this as main.py.
import machine
import time
import random
import rp2
import hlcd

# ---------------- Config ----------------
LCD_ROWS = 2
LCD_COLS = 16
LRC_PATH = "lrcp/lyrics.lrc"
OFFSET_MS = 0              # + shows lyrics earlier, - shows them later (to match your audio start)
START_BUTTON_PIN = None    # e.g. 15 -> wait for a button to GND on GP15; None -> 3 s countdown
HOLD_AFTER_LINE_MS = 1500  # how long a finished line stays up before the screen blanks
LED_A_PIN = 2
LED_B_PIN = 3
LED_DUTY_MIN = 1500        # dimmest an LED lights when it blinks (0-65535)
LED_DUTY_MAX = 7000        # brightest an LED lights when it blinks (0-65535); lower = dimmer
START_ON_BOOTSEL = True    # True -> wait for the BOOTSEL button (takes priority over START_BUTTON_PIN)

# Global LCD provider
lcd = hlcd.lcd

# ---------------- Alternating LEDs (timer-driven, independent of the main loop) ----------------
led_pwm = [machine.PWM(machine.Pin(LED_A_PIN), freq=1000, duty_u16=0),
           machine.PWM(machine.Pin(LED_B_PIN), freq=1000, duty_u16=0)]
_leds_run = False
_led_on = [False, False]
_led_burst = [0, 0]
_led_next = [0, 0]


def leds_tick():
    """Cheap, allocation-light. Called constantly from the main loop AND after every
    character written to the LCD, so I2C writes can't freeze the blinking.
    Each LED blinks independently: mostly idle gaps with the occasional rapid burst
    of flicker (like disk activity on a server rack)."""
    if not _leds_run:
        return
    now = time.ticks_ms()
    for i in (0, 1):
        if time.ticks_diff(now, _led_next[i]) < 0:
            continue
        if _led_on[i]:                               # turn off, choose the gap
            _led_on[i] = False
            led_pwm[i].duty_u16(0)
            if _led_burst[i] > 0:
                _led_burst[i] -= 1
                d = random.randint(30, 120)          # quick flicker gap
            else:
                d = random.randint(250, 1400)        # idle gap
        else:                                        # turn on, choose the duration
            _led_on[i] = True
            led_pwm[i].duty_u16(random.randint(LED_DUTY_MIN, LED_DUTY_MAX))
            if _led_burst[i] == 0 and random.getrandbits(2) == 0:
                _led_burst[i] = random.randint(3, 10)    # start a burst of flickers
            if _led_burst[i] > 0:
                d = random.randint(30, 120)
            else:
                d = random.randint(60, 400)
        _led_next[i] = time.ticks_add(now, d)


def leds_start():
    global _leds_run
    now = time.ticks_ms()
    _led_next[0] = now
    _led_next[1] = time.ticks_add(now, 170)          # offset so they don't start together
    _leds_run = True


def leds_stop():
    global _leds_run
    _leds_run = False
    for p in led_pwm:
        p.duty_u16(0)


# Let the LEDs keep blinking while the LCD is being written: tick after every character.
_orig_putchar = lcd.putchar


def _putchar_with_leds(ch):
    _orig_putchar(ch)
    leds_tick()


lcd.putchar = _putchar_with_leds


# ---------------- LRC parsing ----------------
def parse_ts(s):
    """'mm:ss.xx' -> milliseconds."""
    m, rest = s.split(":")
    if "." in rest:
        sec, frac = rest.split(".")
    else:
        sec, frac = rest, "0"
    return int(m) * 60000 + int(sec) * 1000 + int((frac + "00")[:3])


def parse_lrc(path):
    """Returns (meta, lines); each line is (start_ms, end_ms, [(word_ms, text), ...])."""
    meta = {}
    lines = []
    with open(path) as f:
        for raw in f:
            raw = raw.strip()
            if not raw or raw[0] != "[":
                continue
            close = raw.find("]")
            if close < 0:
                continue
            tag = raw[1:close]
            body = raw[close + 1:]
            if not tag or not tag[0].isdigit():      # [ti:...], [ar:...], etc.
                k, _, v = tag.partition(":")
                meta[k.lower()] = v.strip()
                continue
            start = parse_ts(tag)
            words = []
            end = None
            if "<" in body:
                for piece in body.split("<")[1:]:
                    ts, _, text = piece.partition(">")
                    t = parse_ts(ts)
                    text = text.strip()
                    if text:
                        words.append((t, text))
                    else:
                        end = t                      # trailing <time> = line end
            else:                                    # plain (non word-timed) line
                text = body.strip()
                if text:
                    words.append((start, text))
            if not words:
                continue
            if end is None:
                end = words[-1][0] + 1000
            lines.append((start, end, words))
    lines.sort(key=lambda l: l[0])
    return meta, lines


def layout_words(words, upto):
    """Word-wrap words[0..upto] onto the LCD rows.
    Each word is placed on the current row if it fits (counting the space before it),
    otherwise it moves to the next row. If every row is full, the screen pages:
    it is wiped and the word starts again at the top. Returns a list of row strings."""
    rows = [""] * LCD_ROWS
    r = 0
    for i in range(upto + 1):
        w = words[i][1][:LCD_COLS]
        need = len(w) + (1 if rows[r] else 0)
        if len(rows[r]) + need > LCD_COLS:           # won't fit on this row
            if r + 1 < LCD_ROWS:
                r += 1                               # overflow to the next row
            else:
                rows = [""] * LCD_ROWS               # screen full -> start a fresh page
                r = 0
        rows[r] = w if not rows[r] else rows[r] + " " + w
    return rows


# ---------------- Display helper ----------------
_last = [None] * LCD_ROWS


def show(row, text):
    text = text[:LCD_COLS]
    text = text + " " * (LCD_COLS - len(text))
    if _last[row] != text:                           # only touch the LCD when something changed
        lcd.move_to(0, row)
        lcd.putstr(text)
        _last[row] = text


# ---------------- Player ----------------
def wait_for_start(meta):
    lcd.clear()
    show(0, meta.get("ti", "Lyrics"))
    show(1, meta.get("ar", ""))
    if START_ON_BOOTSEL:
        show(1, "Press BOOTSEL")
        while not rp2.bootsel_button():
            time.sleep_ms(10)
        time.sleep_ms(50)                            # debounce
        while rp2.bootsel_button():                  # wait for release so the press isn't held into the song
            time.sleep_ms(10)
    elif START_BUTTON_PIN is not None:
        btn = machine.Pin(START_BUTTON_PIN, machine.Pin.IN, machine.Pin.PULL_UP)
        while btn.value():
            time.sleep_ms(10)
        time.sleep_ms(50)
    else:
        for n in (3, 2, 1):
            show(1, "Starting in %d" % n)
            time.sleep(1)

def play(lines, meta):
    wait_for_start(meta)
    t0 = time.ticks_ms()
    leds_start()                                     # LEDs begin blinking with the song clock
    idx = -1
    last_idx = len(lines) - 1
    last_key = -1                                    # (line, word) last drawn; skip redraw if unchanged

    while True:
        leds_tick()
        now = time.ticks_diff(time.ticks_ms(), t0) + OFFSET_MS

        while idx + 1 <= last_idx and lines[idx + 1][0] <= now:
            idx += 1

        if idx < 0:                                  # intro: show title / artist
            show(0, meta.get("ti", ""))
            show(1, meta.get("ar", ""))
            time.sleep_ms(2)
            continue

        start, end, words = lines[idx]

        if now > end + HOLD_AFTER_LINE_MS:           # line finished and held long enough
            if idx == last_idx:
                break
            show(0, "")
            show(1, "")
        else:
            k = 0                                    # index of the word being sung
            for j in range(len(words)):
                if words[j][0] <= now:
                    k = j
                else:
                    break
            key = idx * 1000 + k
            if key != last_key:
                last_key = key
                rows = layout_words(words, k)
                for r in range(LCD_ROWS):
                    show(r, rows[r])

        time.sleep_ms(2)

    lcd.clear()
    show(0, "~ fin ~")


def startproc():
    try:
        meta, lines = parse_lrc(LRC_PATH)
        play(lines, meta)
    except KeyboardInterrupt:
        lcd.clear()
        lcd.backlight_off()
        print("Program terminated cleanly.")
    finally:
        leds_stop()
