#!/usr/bin/env python3

import os
import sys
import time
import mpv
import threading
from gpiozero import RotaryEncoder, Button
import board  # three lines for display
import adafruit_ssd1306
from PIL import Image, ImageDraw, ImageFont

# Set display dimensions 
WIDTH = 128
HEIGHT = 64

# Initialize I2C and the SSD1306 display
i2c = board.I2C()
oled = adafruit_ssd1306.SSD1306_I2C(WIDTH, HEIGHT, i2c, addr=0x3C)
## Clear the screen
oled.fill(0)
oled.show()
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
font2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
  
# encoder stuff:
encoder1 = RotaryEncoder(a=13, b=16, max_steps=0)
encoder2 = RotaryEncoder(a=5, b=6, max_steps=0)
updateStations = False
updateVolume = False

# Initialize the push button on GPIO 12 with a 50ms debounce
button1 = Button(12, bounce_time=0.05)
button2 = Button(25, bounce_time=0.05)

# Resolve stations.txt relative to this script's folder (safe for systemd/cron)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIONS_LIST = os.path.join(BASE_DIR, "stations.txt")

#Volume = 40

def load_stations(filename):
   if not os.path.exists(filename):
      print(f"Error '{filename}' not found")
      sys.exit(1)
   with open(filename, "r", encoding="utf-8") as f:
      # read only lines of text, ignore comments
      lines = [
         line.strip() for line in f
         if line.strip() and not line.strip().startswith("#")
      ]
     
   if len(lines) < 2:
      print(f"Error: Need at least one station name and url in '{filename}'")
      sys.exit(1)
   return lines 
   
def display_station(idx):
    image = Image.new("1", (oled.width, oled.height))
    draw = ImageDraw.Draw(image)
    text0=names[idx]
    text1="Volume "+str(player.volume)
    draw.text((0, 0), text0, font=font, fill=255)
    draw.text((0,32), text1, font=font2, fill=255)
    oled.image(image)
    oled.show()
    print(text0)
    
def play_station(idx):
   try:
      url = stations[idx]
      name = names[idx] if idx <len(names) else "Unknown Station"
      print(f"\n[{idx+1}/{len(stations)}] Playing: {name}{url}")
      player.play(url)
   except Exception as e:
      print(f"Playback error: {e}")

AUDIO_DEVICE = "alsa/plughw:CARD=IQaudIODAC,DEV=0"
#current_idx = 0

file_lines = load_stations(STATIONS_LIST)
stations = file_lines[1::2]
names = file_lines[0::2]

player = mpv.MPV(
      video=False,
      audio_device=AUDIO_DEVICE,
      cache="yes",
      demuxer_max_bytes="1M",
      network_timeout=10,
      #log_handler=print,
)

player.volume = 40
current_idx = 4
last_turn_time = 0
DEBOUNCE_SEC = 0.25  # Prevents accidental double-jumps on mechanical clicks
state_lock = threading.Lock()

on_switch = Button(23, bounce_time=0.05)
def switch_on():
    print("switch is on")
    #play on
    play_station(current_idx)
def switch_off():
    print("switch is off")
    #play off
    player.stop()
on_switch.when_pressed = switch_on
on_switch.when_released = switch_off
if on_switch.is_pressed:
    switch_on()
else:
    switch_off()
   
def next_station():
    global current_idx, last_turn_time
    now = time.monotonic()
    with state_lock:
        if now - last_turn_time < DEBOUNCE_SEC:
            return
        last_turn_time = now
        current_idx = (current_idx + 1) % len(stations)
        idx_to_play = current_idx
    play_station(idx_to_play)
    display_station(current_idx)

def prev_station():
    global current_idx, last_turn_time
    now = time.monotonic()
    with state_lock:
        if now - last_turn_time < DEBOUNCE_SEC:
            return
        last_turn_time = now
        current_idx = (current_idx - 1) % len(stations)
        idx_to_play = current_idx
    play_station(idx_to_play)
    display_station(current_idx)
    
def increase_volume():
    #Volume=min(100,Volume+5)
    #player.volume=Volume
    player.volume = min(100, player.volume + 5)
    print(f"Volume: {player.volume}%")
    display_station(current_idx)
    
def decrease_volume(): 
    #Volume=max(0,Volume-5)
    #player.volume(Volume)    
    player.volume = max(0, player.volume - 5)
    print(f"Volume: {player.volume}%")
    display_station(current_idx)
    
# Set up the rotary encoder (max_steps=0 allows unlimited spinning)
#encoder = RotaryEncoder(a=PIN_CLK, b=PIN_DT, max_steps=0)
encoder1.when_rotated_clockwise = next_station
encoder1.when_rotated_counter_clockwise = prev_station
encoder2.when_rotated_clockwise = increase_volume
encoder2.when_rotated_counter_clockwise = decrease_volume


    
display_station(current_idx) 

def main():
    current_idx = 4
   
    if on_switch.is_pressed:  #12/26/26
        play_station(current_idx)
    print("\nControls: [n]ext | [p]revious | [+] volume up | [-] volume down | [q]uit")




    try:
       while True:
         #time.sleep(1)
         try:
            cmd = input("> ").strip().lower()
            if cmd == "n":
               current_idx = (current_idx+1) % len(stations)
               print(f"current station: '{current_idx}'")
               play_station(current_idx)
            elif cmd == "p":
               current_idx = (current_idx-1) % len(stations)
               play_station(current_idx)
            elif cmd == "+":
               #Volume=min(100,Volume+5)
               #player.volume=Volume
               player.volume = min(100, player.volume + 5)
               display_station(current_idx)
               print(f"updated Volume: {player.volume}%")
            elif cmd == "-":
               #Volume=max(0,Volume-5)
               #player.volume=Volume
               player.volume = max(0, player.volume -5)
               print(f"updated Volume: {player.volume}%")
               display_station(current_idx)
            elif cmd == "q":
               break
         except EOFError:
             time.sleep(1)
    except KeyboardInterrupt:
       pass
    finally:
       player.terminate()
       print("player stopped")

if __name__ == "__main__":
    main()
