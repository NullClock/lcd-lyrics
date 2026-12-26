import network
import time

wlan = network.WLAN(network.STA_IF)

def interactive_connect():
    netssid = input("SSID: ")
    netpsk = input("Passkey: ")

    wlan.connect(netssid, netpsk)

    starttime_s = time.time()

    while not wlan.isconnected():
        currenttime_s = time.time()

        if currenttime_s - starttime_s > 10:
            print("Could not connect. Error: Timeout, probably wrong password or out of range")
            return ""
    
        time.sleep_ms(10)

    print("Connected!")
