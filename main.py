import json
import os
import subprocess
from typing import Callable
import socket
import vlc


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

"""
https://www.myinstants.com/en/index/gb/

# use "curl -OJ" to fetch
https://www.myinstants.com/media/sounds/talking-benn-yes.mp3
https://www.myinstants.com/media/sounds/talking-bennnn-noo.mp3

https://www.myinstants.com/media/sounds/vine-boom.mp3

https://www.myinstants.com/media/sounds/among-us-role-reveal-sound.mp3

https://www.myinstants.com/media/sounds/squeak_full.mp3

https://www.myinstants.com/media/sounds/minecraft-villager-sound-effect.mp3

# use ", yt-dlp -t mp3" to fetch
# mtf song
https://www.youtube.com/watch?v=2SwKjxUl1HQ

# elevator music
https://www.youtube.com/watch?v=xy_NKN75Jhw

# outro song
# https://www.youtube.com/watch?v=3_-a9nVZYjk 
https://www.youtube.com/watch?v=KTK2T6Terj8
"""
# place sound files in sound/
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


def run_cmd(cmd):
    subprocess.run(
        cmd,
        stdout=logs,
        stderr=logs,
    )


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


# https://github.com/mjbrusso/AudioPlayer/blob/master/audioplayer/audioplayer_linux.py
class Player:
    def __init__(self, sink) -> None:
        # Create VLC instance with extra audio options

        os.environ.setdefault("PULSE_SINK", sink)
        self.instance = vlc.Instance()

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


def main():
    os.chdir(os.path.dirname(__file__))

    global logs
    open("logs.log", "w").close()
    logs = open("logs.log", "a")

    print("Creating modules...")
    load_modules()

    # print("Linking nodes...")
    link_nodes()

    play = Player(pw_nodes["soundboard"])

    print("Create keybinds...")
    hotkeys: dict[int, Callable] = {}
    for i, name in binds.items():
        if name == "":
            continue

        hotkeys[f"keypad {i}"] = lambda n=name: play.play(f"sound/{n}")

    hotkeys["keypad enter"] = lambda: play.toggle()
    hotkeys["keypad +"] = play.inc_vol
    hotkeys["keypad -"] = play.dec_vol

    print("Connecting to socket...")
    socket_path = "/tmp/keyevents.sock"
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.connect(socket_path)

    print("Finished setup")
    buffer = ""
    while True:
        data = client.recv(1024).decode()
        buffer += data

        *lines, buffer = buffer.split("\n")

        for line in lines:
            d = json.loads(line)
            hotkeys.get(f"{'keypad ' * d['is_keypad']}{d['name']}", lambda: None)()


def print_scancodes():
    import keyboard

    while True:
        # Wait for the next event.
        event = keyboard.read_event()
        print(event.scan_code)


if __name__ == "__main__":
    main()
