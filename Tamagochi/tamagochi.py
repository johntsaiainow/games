#!/usr/bin/env python3
"""Launcher script for the Linux console Tamagotchi game."""

from __future__ import annotations

import sys

from tamagochi.app import main


if __name__ == "__main__":
    sys.exit(main())
