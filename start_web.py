#!/usr/bin/env python3
"""Start the frontend Next.js server."""
import os
import subprocess
import sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "apps", "web"))

# Run npm dev
process = subprocess.Popen(
    ["npm", "run", "dev"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

print("Frontend starting...")
for line in process.stdout:
    print(line, end="")
    if "Ready" in line or "started server" in line or "error" in line.lower():
        sys.stdout.flush()
