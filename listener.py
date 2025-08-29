import socket
import keyboard
import os
import pwd

if os.geteuid() != 0:
    raise Exception("must be run as root")

socket_path = "/tmp/keyevents.sock"

# Remove old socket if it exists
try:
    os.unlink(socket_path)
except FileNotFoundError:
    pass

# Create a UNIX STREAM socket
server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
server.bind(socket_path)
os.chown(socket_path, pwd.getpwnam("upidapi").pw_uid, 0)
server.listen(1)

print("Waiting for client...")
conn, _ = server.accept()
print("Client connected.")

def send_event(event):
    global conn
    if event.event_type == "down":  # only send on key press
        print("send", event.scan_code)
        try:
            conn.send(str(event.scan_code).encode() + b"\n")
        except BrokenPipeError:
            print("Client disconnected.")
            print("Waiting for client...")
            conn, _ = server.accept()
            print("Client connected.")

keyboard.hook(send_event)
keyboard.wait()  # keep running
