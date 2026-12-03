import subprocess
import atexit

def start_silent_keepalive():
    # Stream 1-channel, 8kHz silent PCM from /dev/zero directly to PipeWire
    proc = subprocess.Popen(
        ["pw-play", "--rate=8000", "--channels=1", "--format=s16", "/dev/zero"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    # Automatically kill the silent stream when your Python script exits
    atexit.register(proc.terminate)
    return proc

if __name__ == "__main__":
    keepalive_proc = start_silent_keepalive()
    print("PipeWire keep-alive running (PID:", keepalive_proc.pid, ")")
    
    # Your main loop or listener joins go here...
    input("Press Enter to stop...\n")
