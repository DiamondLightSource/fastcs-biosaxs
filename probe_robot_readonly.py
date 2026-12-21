#!/usr/bin/env python3
"""Read-only probe of the BioSAXS robot's Exporter server (BSSC).

    python3 probe_exporter_simple.py <robot-host> [port]

Sends NAME, LIST, PLST and READ for every property, listens 5 s for pushed
events, and saves everything to a new probe_<date>_<time>.json each run.
It refuses to send anything else, so it can never run a method (EXEC) or
change a setting (WRTE).
Python 3.6+, standard library only.
"""

import json
import re
import socket
import sys
import time

STX, ETX = b"\x02", b"\x03"
READ_ONLY = re.compile(r"NAME|LIST|PLST|READ [A-Za-z0-9_]+")  # all we may send

host = sys.argv[1]
port = int(sys.argv[2]) if len(sys.argv) > 2 else 9001
try:
    sock = socket.create_connection((host, port), timeout=5)
except OSError as e:
    sys.exit(f"Cannot connect to {host}:{port}: {e}")
buf = b""
events = []


def next_message():
    global buf
    while ETX not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            sys.exit("Server closed the connection")
        buf += chunk
    message, buf = buf.split(ETX, 1)
    return message.lstrip(STX).decode(errors="replace")


def request(cmd):
    if not READ_ONLY.fullmatch(cmd):  # the read-only guard
        sys.exit(f"Refusing to send {cmd!r}: this probe is read-only")
    sock.sendall(STX + cmd.encode() + ETX)
    while True:
        reply = next_message()
        if not reply.startswith("EVT:"):
            return reply
        events.append(reply[4:])  # a pushed event, not our reply


def names(cmd):
    return [n for n in request(cmd)[4:].split("\t") if n]


results = {"name": request("NAME"), "methods": names("LIST")}
results["properties"] = names("PLST")
results["values"] = {}
for entry in results["properties"]:
    kind, name, access = entry.split()  # e.g. "double TemperatureSEU READ_WRITE"
    if access != "WRITE_ONLY" and name != "ImageJPG":
        results["values"][name] = request("READ " + name)

sock.settimeout(1)
deadline = time.time() + 5
while time.time() < deadline:
    try:
        events.append(next_message()[4:])
    except socket.timeout:
        pass
results["events"] = events
sock.close()

filename = time.strftime("probe_%Y%m%d_%H%M%S.json")  # a new file every run
with open(filename, "w") as f:
    json.dump(results, f, indent=2)
print("Saved", filename)
