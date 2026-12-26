# skipped 2 entire classs periods to write this btw ...

import urequests
import hwlan
import time
import json
import os

# connected_to_wlan = False

# A single wlan object is shared across the system (through lib/hwlan.py).
# Global WLAN provider for the entire Helios system
wlan = hwlan.wlan

# only ai generated function in this entire codebase this is so peak 🥹
# and it's  not even 100% ai generated either
def connect_wifi(ssid, psk):
    # wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    if not wlan.isconnected():
        print("Connecting to network: " + ssid + "...")
        wlan.connect(ssid, psk)

        timeout = 10
        start_time = time.time()
        while not wlan.isconnected():
            if time.time() - start_time > timeout:
                print("Connection timed out!")
                return False
            time.sleep(1)

    print(f"Connected to {ssid}!")
    print("IP address:", wlan.ifconfig())
    return True

netssid = ""
netpsk = ""

if not wlan.isconnected():
    netssid = input("SSID: ")
    netpsk = input("Passkey: ")

song_title = ""
song_artist = ""

# print(netssid)
# print(netpsk)

# from stack overflow
def urlencode(unenc):
    safe_chars = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"

    k_str = str(unenc).encode("utf-8")
    k_enc = "".join([chr(b) if b in safe_chars else f"%{b:02X}" for b in k_str])

    return k_enc

try:
    if not wlan.isconnected():
        connect_wifi(netssid, netpsk)
        
    song_title = input("Song Name: ")
    song_artist = input("Artist: ")
except Exception as e:
    print("Could not connect to network.")
    print("Error message:", e)

def fetchLRCfromIsrc(isrc):
    if wlan.isconnected():
        c_response = urequests.get(f"https://lrc.red/s/{isrc}.lrc")

        if c_response.status_code != 200:
            print(f"Could not fetch song LRC file. Recieved HTTP status {c_response.status_code}")
            return False
        
        c_res_text = c_response.text
        lrcFile = ""
        c_res_text_fl = c_res_text.split("\n", 1)[0]

        if c_res_text_fl.startswith("[ti:"):
            lrcFile = c_res_text
        else:
            print("Recieved an invalid LRC file.")
            return False

        return lrcFile

def mainProc():
    if wlan.isconnected():
        response = urequests.get("http://captive.apple.com/")
        if response.status_code != 200:
            print("Could not connect to internet.")
            return False
        uencoded = urlencode(f'{song_title} {song_artist}')
        c_headers = {
            "X-Client-ID": "MiniLRCP - Mini .lrc player using an LCD screen and a microcontroller | helioleles@comcast.net | +1 (215) 410-5236"
        }
        
        song_metastext = urequests.get(f"https://lrc.red/search.json?q={uencoded}", headers=c_headers)
        
        if song_metastext.status_code != 200:
            print("Could not fetch song metadata.")
            return False
        
        song_metas = json.loads(song_metastext.text)

        hits = song_metas["hits"]
        if not hits:
            print("No results found.")
            return False

        # if hits[0]["title"].lower() is not song_title.lower():
        #     print("No results found.")
        #     return False

        yn = input(f"Found song {hits[0]['title']} by {hits[0]['artist']}. Download? (Y/n) ")

        if yn.lower() == "n":
            return False
        
        song_isrc = hits[0]["isrc"]

        # print(song_isrc)

        song_lrcFile = ""
        
        try:
            song_lrcFile = fetchLRCfromIsrc(song_isrc)
            # print(song_lrcFile)
        except Exception:
            print("Could not fetch song's .lrc file.")
            return False

        def safe_rewrite(filename, content):
            temp_filename = filename + ".tmp"
    
            # 1. Write the new data to a temporary file
            with open(temp_filename, "w") as f:
                f.write(content)
    
            # 2. Delete the old file if it exists
            if filename in os.listdir():
                os.remove(filename)
        
            # 3. Rename the temporary file to the original name
            os.rename(temp_filename, filename)
        
        # if "lyrics.lrc" in os.listdir():
        #     os.remove("lyrics.lrc")
        #     print("Deleted old LRC file...")
        
        # with open("lyrics.lrc", "w") as f:
        #     f.write(song_lrcFile)

        safe_rewrite("lyrics.lrc", song_lrcFile)

        print("Saved lyric file to lyrics.lrc")
    else:
        return False

def do_nothing(nothing):
    return nothing

def rerun():
    global song_title
    global song_artist
    
    song_title = ""
    song_artist = ""

    try:
        if not wlan.isconnected():
            connect_wifi(netssid, netpsk)
        
        song_title = input("Song Name: ")
        song_artist = input("Artist: ")

        mainProc()
    except Exception as e:
        print("Could not connect to network.")
        print("Error message:", e)

try:
    mainProc()
except Exception as e:
    print("erm.. ", e)
    do_nothing(f"{e}")
