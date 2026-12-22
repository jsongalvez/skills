#!/usr/bin/env python3
"""Retired plain-language guard: reads its input, answers `{}` (no opinion), exits 0.

Antigravity settings on some machines still run this file when a turn ends, and `{}` is what the old
guard answered when it had nothing to say. Delete it once no settings file names it.
"""
import sys

if sys.stdin and not sys.stdin.isatty():
    sys.stdin.buffer.read()
sys.stdout.write("{}")
