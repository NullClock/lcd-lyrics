# LCD Lyrics

A word-by-word lyrics/karaoke player for the **Raspberry Pi Pico** (preferably W or 2 W) connected to an LCD display.

### Requirements:
- A Pi Pico, better yet, a Pi Pico W or 2 W.
- An I2C 16x2 LCD
- An IDE! For transferring code to the Pico.

## Setup

Install Micropython on the Pi Pico. Search up a tutorial on how to do that if you don't know how, and then come back here.

After that, copy this repo or unzip it into your board.

Pinout:
- LCD GND pin → Pi GND pin (obvi)
- LCD VDD/VIN/5v pin → Pi VSYS, VBUS, or 5V pin(s)
- LCD SDA pin → Pi I/O Pin 0
- LCD SCL pin → Pi I/O Pin 1

## Getting lyrics

You can get time-synced lyrics in the LRC format from several providers. I will list some below.

- BetterLyrics Unison - [https://unison.betterlyrics.org/](https://unison.betterlyrics.org/)
- LRC.RED - [https://lrc.red/](https://lrc.red/)
- LRCLIB - [https://lrclib.net](https://lrclib.net)

Place your LRC file in ``lrcp/lyrics.lrc``.

### Automatic fetch using dl.py
On your Pi Pico's Micropython REPL/Terminal, start the interactive dl.py program.

> [!WARNING]
> dl.py is not always 100% accurate. Verify lyrics beforehand.

```
import lrcp.dl
```

After that dl.py will automatically take over the terminal and ask for your WiFi info and the song details.

### Useful resources

[TTML to LRC converter](https://lrcsong.com/tools/converters/ttml-to-lrc#tool)
