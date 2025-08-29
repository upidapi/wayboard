import os
import subprocess
import asyncio
import keyboard

# Dictionary of PipeWire node names
pw_nodes = {
    "soundboard": "soundboard_sink",
    "sinc": "sinc_sink",
    "virt_mic": "virt_mic_source",
    # get with pw-link [-i|-o] -I
    "speaker": "alsa_output.pci-0000_00_1f.3.analog-stereo",
    "mic": "alsa_input.pci-0000_00_1f.3.analog-stereo",
    "process": "game_process_sink",
}

logs = open("logs.log", "a")


def run_cmd(cmd):
    subprocess.run(
        cmd,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
        # stdout=logs,
        # stderr=logs,
    )


async def run_async(cmd):
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await proc.wait()
    return proc.returncode


def load_modules():
    # REF: https://superuser.com/questions/1675877/how-to-create-a-new-pipewire-virtual-device-that-to-combines-an-real-input-and-o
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


def link_nodes():
    # Hear soundboard myself
    link_stereo(f"{pw_nodes['soundboard']}:monitor", f"{pw_nodes['speaker']}:playback")

    # Join soundboard and mic
    link_stereo(f"{pw_nodes['soundboard']}:monitor", f"{pw_nodes['sinc']}:input")
    link_stereo(f"{pw_nodes['mic']}:capture", f"{pw_nodes['sinc']}:input")

    # Route combined signal to virtual mic
    link_stereo(f"{pw_nodes['sinc']}:capture", f"{pw_nodes['virt_mic']}:input")

    # Connect virtual mic to game
    link_stereo(f"{pw_nodes['virt_mic']}:capture", f"{pw_nodes['process']}:playback")


# 0 is play / pause
binds = {
    1: "test.mp3",
    2: "test.mp3",
    3: "",
    4: "",
    5: "",
    6: "",
    7: "",
    8: "",
    9: "",
}

async def get_wav(file):
    base = ".".join(file.split(".")[:-1])
    name = f"sound/wav/{base}.wav"

    file = f"sound/{file}"

    if os.path.exists(name):
        return name

    if not os.path.exists(file):
        raise Exception(f'"{file}" not found')

    print(f"converting {file} to wav")
    print(["ffmpeg", "-i", file, name])
    await run_async(["ffmpeg", "-y", "-i", file, name])

    return name


class Player:
    def __init__(self):
        self.proc = None

    def start(self, file):
        self.stop()

        self.proc = asyncio.run(
            asyncio.create_subprocess_exec(
                *["pw-cat", get_wav(file)],
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
        )

    def stop(self):
        if self.proc is not None:
            self.proc.terminate()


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


# https://github.com/boppreh/keyboard/blob/d232de09bda50ecb5211ebcc59b85bc6da6aaa24/keyboard/_canonical_names.py
async def main():
    print("a")
    load_modules()

    print("b")
    link_nodes()

    print("c")
    play = Player()

    for i, name in binds.items():
        keyboard.add_hotkey(
            getattr(Codes, f"num{i}"),
            play.start,
            args=(f"sound/{name}",),
        )

    # converting to wav
    await asyncio.gather(*[get_wav(f) for f in binds.values() if f != ""])

    keyboard.wait()


def print_scancodes():
    while True:
        # Wait for the next event.
        event = keyboard.read_event()
        print(event.scan_code)


if __name__ == "__main__":
    asyncio.run(main())
