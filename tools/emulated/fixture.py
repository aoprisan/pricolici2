#!/usr/bin/env python3
"""Writes one captured structure of run.sh as a text fixture.

usage: fixture.py BINARY STRUCTURE SOURCE > FILE.hex
"""
import sys

data = open(sys.argv[1], "rb").read()
print("pricolici-fixture 1\nkind: emulated")
print(f"structure: {sys.argv[2]}\nsource: {sys.argv[3]}\nredacted: none\nsize: {len(data)}\n")
for at in range(0, len(data), 32):
    print(f"{at:04x}: {data[at:at + 32].hex(' ')}")
