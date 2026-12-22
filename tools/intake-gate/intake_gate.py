#!/usr/bin/env python3
"""Retired intake gate: reads its input, prints nothing, exits 0.

Claude Code settings on some machines still run this file on every prompt and tool call. If it were
missing, Python would exit 2, which Claude Code reads as "block", and every session would lock up.
Delete it once no settings file names it.
"""
import sys

if sys.stdin and not sys.stdin.isatty():
    sys.stdin.buffer.read()
