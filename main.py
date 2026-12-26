from machine import Pin, PWM
import lrcp.lcd as lrcp_lcd
import time
import rp2
from pico_i2c_lcd import I2cLcd
import machine

I2C_ADDR = 0x27
LCD_ROWS = 2
LCD_COLS = 16

#------------I2C Config---------------
SDAPin = 0
SCLPin = 1

i2c = machine.I2C(0, sda=machine.Pin(SDAPin), scl=machine.Pin(SCLPin), freq=400000)
lcd = I2cLcd(i2c, I2C_ADDR, LCD_ROWS, LCD_COLS)

lcd.clear()
lcd.move_to(0, 0)
lcd.putstr("LRCP Player")
lcd.move_to(0, 1)
lcd.putstr("Press BOOTSEL")

while not rp2.bootsel_button():
    time.sleep_ms(10)

lrcp_lcd.startproc()
