import threading
import evdev
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.label import Label

class bluetooth_input(App):
    def build(self):
        # Start the background listener for your JLab headphones
        threading.Thread(target=self.listen_bluetooth, daemon=True).start()
        return Label(text="JLab Go Sport+ Ready")

    def listen_bluetooth(self):
        devices = [evdev.InputDevice(path) for path in evdev.list_devices()]
        jlab_dev = None

        # Locate the JLab AVRCP media control node
        for dev in devices:
            if "jlab" in dev.name.lower() or "avrcp" in dev.name.lower():
                jlab_dev = dev
                print(f"Connected to: {dev.name} ({dev.path})")
                break

        if not jlab_dev:
            print("JLab AVRCP device not found. Connected devices:", [d.name for d in devices])
            return

        # Read hardware button events
        for event in jlab_dev.read_loop():
            if event.type == evdev.ecodes.EV_KEY and event.value == 1:  # 1 = Button pressed
                code = event.code
                print(f"JLab button event: {evdev.ecodes.KEY.get(code, code)}")

                if code in (evdev.ecodes.KEY_PLAYPAUSE, evdev.ecodes.KEY_PLAYCD, evdev.ecodes.KEY_PAUSECD):
                    Clock.schedule_once(lambda dt: self.on_play_pause())
                elif code == evdev.ecodes.KEY_NEXTSONG:
                    Clock.schedule_once(lambda dt: self.on_next_track())
                elif code == evdev.ecodes.KEY_PREVIOUSSONG:
                    Clock.schedule_once(lambda dt: self.on_prev_track())
                elif code == evdev.ecodes.KEY_VOLUMEUP:
                    Clock.schedule_once(lambda dt: self.on_vol_up())
                elif code == evdev.ecodes.KEY_VOLUMEDOWN:
                    Clock.schedule_once(lambda dt: self.on_vol_down())

    
    def on_play_pause(self):
        print("Triggered: Play / Pause")

    def on_next_track(self):
        print("Triggered: Next Track")

    def on_prev_track(self):
        print("Triggered: Previous Track")

    def on_vol_up(self):
        print("Triggered: Volume Up")

    def on_vol_down(self):
        print("Triggered: Volume Down")

if __name__ == '__main__':
    bluetooth_input().run()
