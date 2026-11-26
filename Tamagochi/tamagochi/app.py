"""CLI application entrypoint for the Linux console Tamagotchi game."""

from __future__ import annotations

import argparse
import curses
import sys
import time
from pathlib import Path
from typing import List, Optional

from .models import DEFAULT_SAVE_PATH, Pet, load_pet, save_pet
from .ui import TamagochiUI


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="tamagochi",
        description="Retro Tamagotchi virtual pet game for the Linux console.",
    )
    parser.add_argument(
        "--name",
        default="Tama",
        help="Name for a new pet when starting fresh (default: Tama).",
    )
    parser.add_argument(
        "--save-file",
        type=Path,
        default=DEFAULT_SAVE_PATH,
        help=f"Path to JSON save file (default: {DEFAULT_SAVE_PATH}).",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Start with a fresh egg, replacing any existing save.",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Simulation speed multiplier, e.g. 5 for fast evolution (default: 1.0).",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable terminal colors.",
    )
    return parser


def prepare_pet(save_path: Path, name: str, reset: bool, speed: float) -> Pet:
    """Load an existing pet and simulate offline time, or create a fresh egg."""
    pet = None if reset else load_pet(save_path)
    if pet is None:
        pet = Pet(name=name[:12] or "Tama")
        save_pet(pet, save_path)
        return pet

    elapsed = max(0.0, time.time() - pet.last_updated)
    if elapsed > 1.0:
        pet.advance_time(elapsed * max(0.5, speed))
        save_pet(pet, save_path)
    return pet


def main(argv: Optional[List[str]] = None) -> int:
    """Run the Tamagotchi console game."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not sys.stdin.isatty() or not sys.stdout.isatty():
        print("Tamagotchi requires an interactive terminal (TTY).", file=sys.stderr)
        return 1

    pet = prepare_pet(
        save_path=args.save_file,
        name=args.name,
        reset=args.reset,
        speed=args.speed,
    )

    def _launch(stdscr: "curses._CursesWindow") -> None:
        ui = TamagochiUI(
            stdscr=stdscr,
            pet=pet,
            save_path=args.save_file,
            speed=args.speed,
            use_color=not args.no_color,
        )
        ui.run()

    try:
        curses.wrapper(_launch)
    except KeyboardInterrupt:
        save_pet(pet, args.save_file)
    return 0
