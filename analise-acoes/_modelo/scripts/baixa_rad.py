#!/usr/bin/env python3
"""Fetch a RAD/CVM document through a proxy that cuts long transfers: raw chunked body, decoded by hand,
retried until the decoded PDF ends with %%EOF. Usage: baixa_rad.py <url> <out>
The response is gzip-encoded with a chunked body inside; --compressed makes the transfer short enough to finish."""
import os, subprocess, sys, time
url, out = sys.argv[1], sys.argv[2]
def dechunk(b):
    o = bytearray(); i = 0
    while True:
        j = b.find(b"\r\n", i)
        if j < 0: return bytes(o), False
        n = int(b[i:j].split(b";")[0], 16)
        if n == 0: return bytes(o), True
        if j + 2 + n > len(b): return bytes(o), False
        o += b[j+2:j+2+n]; i = j + 2 + n + 2
for k in range(12):
    b = subprocess.run(["curl", "-s", "-m", "120", "--http1.1", "--compressed", url], capture_output=True).stdout
    body, done = (b, True) if b[:4] == b"%PDF" else dechunk(b)
    if body[:4] == b"%PDF" and body.rstrip().endswith(b"%%EOF"):
        tmp = os.path.join(os.path.expanduser("~"), os.path.basename(out) + ".part"); open(tmp, "wb").write(body)   # never /tmp (shared between sessions)
        if subprocess.run(["qpdf", "--check", tmp], capture_output=True).returncode in (0, 3):
            subprocess.run(["cp", tmp, out]); os.remove(tmp)
            print("ok", out, len(body), "tentativa", k + 1); sys.exit(0)
    time.sleep(1)
print("FALHA", out); sys.exit(1)
