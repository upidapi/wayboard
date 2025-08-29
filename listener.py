import socket
import keyboard

# Create a UNIX socket
server = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
socket_path = "/tmp/keyevents.sock"

try:
    import os
    os.unlink(socket_path)
except FileNotFoundError:
    pass

server.bind(socket_path)

def send_event(event):
    msg = f"{event.name}:{event.event_type}"
    server.sendto(msg.encode(), socket_path)

keyboard.hook(send_event)
keyboard.wait()  # keep running

