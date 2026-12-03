import atexit
import subprocess
import threading
import evdev
from evdev import ecodes
import pulsectl

TARGET_VOL_PCT = 50  # Pinned system volume % so Kubuntu volume stays unchanged

# --- 0. PipeWire Keep-Alive ---
def start_silent_keepalive():
    proc = subprocess.Popen(
        ["pw-play", "--rate=8000", "--channels=1", "--format=s16", "/dev/zero"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    atexit.register(proc.terminate)
    return proc

# --- 1. Track Skip & Play/Pause Detection (evdev) ---
def find_jlab_input():
    devices = [evdev.InputDevice(path) for path in evdev.list_devices()]
    for device in devices:
        if "JLab" in device.name or "AVRCP" in device.name:
            device.grab()  # Blocks Kubuntu from receiving these key events
            return device
    return None

def listen_media_keys():
    device = find_jlab_input()
    if not device:
        print("JLab AVRCP device not found. Make sure earbuds are connected.")
        return

    print(f"Exclusively listening for media keys on: {device.name} ({device.path})")
    try:
        for event in device.read_loop():
            if event.type == ecodes.EV_KEY and event.value == 1:
                if event.code in (ecodes.KEY_PLAYPAUSE, ecodes.KEY_PLAYCD, ecodes.KEY_PAUSECD):
                    print("[EVENT] Play / Pause")
                elif event.code == ecodes.KEY_NEXTSONG:
                    print("[EVENT] Next Song")
                elif event.code == ecodes.KEY_PREVIOUSSONG:
                    print("[EVENT] Previous Song")
                elif event.code == ecodes.KEY_VOLUMEUP:
                    print("[EVENT] Key Volume Up")
                elif event.code == ecodes.KEY_VOLUMEDOWN:
                    print("[EVENT] Key Volume Down")
    finally:
        device.ungrab()
        print("Released JLab input grab.")

# --- 2. Exclusive AVRCP Volume Up/Down Detection (PipeWire / PulseAudio) ---
def listen_volume_changes():
    with pulsectl.Pulse('jlab-volume-listener') as pulse:
        default_sink_name = pulse.server_info().default_sink_name
        sink = pulse.get_sink_by_name(default_sink_name)
        
        # Save original volume to restore on exit, then pin to TARGET_VOL_PCT
        original_vol = pulse.volume_get_all_chans(sink)
        atexit.register(lambda: pulse.volume_set_all_chans(sink, original_vol))
        pulse.volume_set_all_chans(sink, TARGET_VOL_PCT / 100.0)

        def on_sink_event(ev):
            if ev.facility == pulsectl.PulseEventFacilityEnum.sink:
                raise pulsectl.PulseLoopStop

        print(f"Monitoring exclusive volume taps on: {sink.description} (pinned at {TARGET_VOL_PCT}%)")
        while True:
            pulse.event_mask_set('sink')
            pulse.event_callback_set(on_sink_event)
            pulse.event_listen()

            current_sink = pulse.get_sink_by_name(pulse.server_info().default_sink_name)
            new_vol = round(pulse.volume_get_all_chans(current_sink) * 100)

            # Ignore the event triggered by our own reset back to TARGET_VOL_PCT
            if new_vol == TARGET_VOL_PCT:
                continue

            if new_vol > TARGET_VOL_PCT:
                print("[EVENT] Volume Up")
            elif new_vol < TARGET_VOL_PCT:
                print("[EVENT] Volume Down")

            # Snap Kubuntu's volume back immediately
            pulse.volume_set_all_chans(current_sink, TARGET_VOL_PCT / 100.0)

if __name__ == "__main__":
    start_silent_keepalive()

    t_keys = threading.Thread(target=listen_media_keys, daemon=True)
    t_vol = threading.Thread(target=listen_volume_changes, daemon=True)

    t_keys.start()
    t_vol.start()

    try:
        t_keys.join()
    except KeyboardInterrupt:
        print("\nStopped.")
