#!/usr/bin/env python3
"""Retired `skills-maintain` command: checks nothing, exits 0.

Git hooks in other repos may still call it, and any other exit code would block their commits. It says
so on stderr because a silent success would read as a passed check. Delete it once nothing calls it.
"""
import sys

print("skills-maintain is retired and checked nothing; remove this call", file=sys.stderr)
