"""Rode Runner — Classic Lode Runner style puzzle-platformer in Pygame."""

from rode_runner.app import RodeRunnerApp


def main() -> None:
    """Launch the Rode Runner desktop game."""
    app = RodeRunnerApp()
    app.run()
