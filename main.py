import os
import subprocess
import asyncio
from typing import Callable
import keyboard
import socket
import vlc
from urllib.request import pathname2url

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst

Gst.init(None)


# Dictionary of PipeWire node names
pw_nodes = {
    "soundboard": "soundboard_sink",
    "sinc": "sinc_sink",
    "virt_mic": "virt_mic_source",
    # get with pw-link [-i|-o] -I
    "speaker": "bluez_output.AC_80_0A_2E_81_6A.1",
    "mic": "alsa_input.usb-HP__Inc_HyperX_QuadCast_S-00.analog-stereo",
    "process": "SCPSL.exe",
}


def run_cmd(cmd):
    subprocess.run(
        cmd,
        # stdout=asyncio.subprocess.DEVNULL,
        # stderr=asyncio.subprocess.DEVNULL,
        stdout=logs,
        stderr=logs,
    )


async def run_async(cmd):
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        # stdout=asyncio.subprocess.DEVNULL,
        # stderr=asyncio.subprocess.DEVNULL,
        stdout=logs,
        stderr=logs,
    )
    await proc.wait()
    return proc.returncode


def load_modules():
    # REF: https://superuser.com/questions/1675877/how-to-create-a-new-pipewire-virtual-device-that-to-combines-an-real-input-and-o
    run_cmd(["pactl", "unload-module", "module-null-sink"])

    run_cmd(
        [
            "pactl",
            "load-module",
            "module-null-sink",
            "media.class=Audio/Sink",
            f"sink_name={pw_nodes['soundboard']}",
            "channel_map=stereo",
        ]
    )

    run_cmd(
        [
            "pactl",
            "load-module",
            "module-null-sink",
            "media.class=Audio/Sink",
            f"sink_name={pw_nodes['sinc']}",
            "channel_map=stereo",
        ]
    )

    run_cmd(
        [
            "pactl",
            "load-module",
            "module-null-sink",
            "media.class=Audio/Source/Virtual",
            f"sink_name={pw_nodes['virt_mic']}",
            "channel_map=front-left,front-right",
        ]
    )


def link_stereo(src, dest):
    """Create stereo links between two nodes."""
    run_cmd(["pw-link", f"{src}_FL", f"{dest}_FL"])
    run_cmd(["pw-link", f"{src}_FR", f"{dest}_FR"])


# you can debug with 
# , helvum
def link_nodes():
    # Hear soundboard myself
    link_stereo(
        f"{pw_nodes['soundboard']}:monitor",
        f"{pw_nodes['speaker']}:playback",
    )

    # Join soundboard and mic
    link_stereo(
        f"{pw_nodes['soundboard']}:monitor",
        f"{pw_nodes['sinc']}:playback",
    )
    link_stereo(
        f"{pw_nodes['mic']}:capture",
        f"{pw_nodes['sinc']}:playback",
    )

    # Route combined signal to virtual mic
    link_stereo(
        f"{pw_nodes['sinc']}:monitor",
        f"{pw_nodes['virt_mic']}:input",
    )

    # Connect virtual mic to game
    link_stereo(
        f"{pw_nodes['virt_mic']}:capture",
        f"{pw_nodes['process']}:input",
    )

"""
https://www.myinstants.com/en/index/gb/


https://www.myinstants.com/en/instant/talking-benn-yes-13112/
https://www.myinstants.com/en/instant/talking-bennnn-noo-14770/

https://www.myinstants.com/en/instant/vine-boom-sound-70972/

https://www.myinstants.com/en/instant/among-us-role-reveal-sound-34956/

https://www.myinstants.com/en/instant/full-squeak-2688/

https://www.myinstants.com/en/instant/villager-blow/

# mtf song
https://www.youtube.com/watch?v=2SwKjxUl1HQ

# elevator music
https://www.youtube.com/watch?v=xy_NKN75Jhw

# outro song
# full
https://www.youtube.com/watch?v=3_-a9nVZYjk 
# drop
https://www.youtube.com/watch?v=KTK2T6Terj8
"""
# 0 is play / pause
binds = {
    1: "vine-boom.mp3",
    2: "squeak.mp3",
    3: "villager.mp3",
    4: "amongus-role-reveal.mp3",
    5: "",
    6: "",
    7: "mtf-song.mp3",
    8: "elevator-music.mp3",
    9: "outro-song.mp3",
}


# https://github.com/mjbrusso/AudioPlayer/blob/master/audioplayer/audioplayer_linux.py
class Player:
    def __init__(self, sink) -> None:
        # Create VLC instance with extra audio options

        os.environ.setdefault("PULSE_SINK", sink)
        self.instance = vlc.Instance(
            # [
            #     "--aout=pulse",
            #     f"--alsa-audio-device={sink}",
            # ]
        )

        self.file = None
        self.player = self.instance.media_player_new()

    def play(self, file):
        self.file = file

        print("play", file)
        media = self.instance.media_new(file)
        self.player.set_media(media)
        self.player.play()

    def toggle(self):
        self.player.pause()

        if self.player.is_playing():
            print("play", self.file)
        else:
            print("pause", self.file)

    def inc_vol(self):
        v = min(self.player.audio_get_volume() + 5, 100)
        print(f"Set vol to {v}%")
        self.player.audio_set_volume(v)

    def dec_vol(self):
        v = max(self.player.audio_get_volume() - 5, 0)
        print(f"Set vol to {v}%")
        self.player.audio_set_volume(v)


class Codes:
    np_enter = 96
    np_plus = 78
    np_dot = 83
    np_minus = 74
    np_mul = 55
    np_div = 98

    num0 = 82
    num1 = 79
    num2 = 80
    num3 = 81
    num4 = 75
    num5 = 76
    num6 = 77
    num7 = 71
    num8 = 72
    num9 = 73


hotkeys: dict[int, Callable] = {}


# https://github.com/boppreh/keyboard/blob/d232de09bda50ecb5211ebcc59b85bc6da6aaa24/keyboard/_canonical_names.py
def main():
    os.chdir(os.path.dirname(__file__))
    # os.makedirs("sound/wav", exist_ok=True)

    global logs
    open("logs.log", "w").close()
    logs = open("logs.log", "a")

    print("Creating modules...")
    load_modules()

    # print("Linking nodes...")
    link_nodes()

    play = Player(pw_nodes["soundboard"])

    print("Create keybinds...")
    for i, name in binds.items():
        if name == "":
            continue

        hotkeys[getattr(Codes, f"num{i}")] = lambda n=name: play.play(f"sound/{n}")

    hotkeys[Codes.np_enter] = lambda: play.toggle()
    hotkeys[Codes.np_plus] = play.inc_vol
    hotkeys[Codes.np_minus] = play.dec_vol

    socket_path = "/tmp/keyevents.sock"
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.connect(socket_path)

    print("Finished setup")
    while True:
        data = client.recv(1024).decode()

        for scan_code in data.split():
            scan_code = int(scan_code)
            # print(scan_code)

            hotkeys.get(scan_code, lambda: None)()

    # keyboard.wait()


def print_scancodes():
    while True:
        # Wait for the next event.
        event = keyboard.read_event()
        print(event.scan_code)


if __name__ == "__main__":
    main()
