"""Unit and integration tests for the Linux console Tamagotchi game."""

from __future__ import annotations

import fcntl
import os
import pty
import random
import select
import struct
import subprocess
import tempfile
import termios
import time
import unittest
from pathlib import Path

from tamagochi.app import prepare_pet
from tamagochi.minigames import CatchGame, FallingItem, GuessGame
from tamagochi.models import ADULT_VARIANTS, STAGE_AGE_THRESHOLDS, Pet, load_pet, save_pet
from tamagochi.sprites import get_sprite_frame
from tamagochi.ui import render_bar


class TestPetModel(unittest.TestCase):
    def test_egg_hatches_into_baby(self) -> None:
        pet = Pet(name="Mochi")
        self.assertEqual(pet.stage, "egg")
        events = pet.advance_time(STAGE_AGE_THRESHOLDS["baby"] + 1.0, rng=random.Random(1))
        self.assertEqual(pet.stage, "baby")
        self.assertTrue(any("hatched" in e.lower() for e in events))

    def test_feeding_meal_and_snack(self) -> None:
        pet = Pet(name="Poko", stage="child", hunger=50.0, happiness=50.0, weight=10)
        ok, _ = pet.feed_meal()
        self.assertTrue(ok)
        self.assertEqual(pet.hunger, 80.0)
        self.assertEqual(pet.weight, 11)
        self.assertEqual(pet.meals_eaten, 1)

        ok, _ = pet.feed_snack()
        self.assertTrue(ok)
        self.assertEqual(pet.happiness, 76.0)
        self.assertEqual(pet.weight, 13)
        self.assertEqual(pet.snacks_eaten, 1)

    def test_meal_refused_when_full(self) -> None:
        pet = Pet(name="Poko", stage="child", hunger=96.0)
        ok, msg = pet.feed_meal()
        self.assertFalse(ok)
        self.assertIn("full", msg.lower())

    def test_lights_and_sleep_recovery(self) -> None:
        pet = Pet(name="Nemu", stage="child", energy=40.0)
        ok, _ = pet.toggle_lights()
        self.assertTrue(ok)
        self.assertTrue(pet.lights_off)
        self.assertTrue(pet.is_sleeping)

        pet.advance_time(20.0, rng=random.Random(2))
        self.assertGreater(pet.energy, 60.0)

    def test_clean_and_medicine(self) -> None:
        pet = Pet(name="Kiki", stage="teen", poops=3, cleanliness=20.0, is_sick=True, health=50.0)
        ok, _ = pet.feed_meal()
        self.assertFalse(ok)  # Refuses meal while sick

        ok, _ = pet.clean()
        self.assertTrue(ok)
        self.assertEqual(pet.poops, 0)
        self.assertEqual(pet.cleanliness, 100.0)

        ok, _ = pet.give_medicine()
        self.assertTrue(ok)
        self.assertFalse(pet.is_sick)
        self.assertEqual(pet.health, 85.0)

    def test_discipline_behavior(self) -> None:
        pet = Pet(name="Goro", stage="teen", misbehaving=True, discipline=40.0, happiness=70.0)
        ok, _ = pet.discipline_pet()
        self.assertTrue(ok)
        self.assertFalse(pet.misbehaving)
        self.assertEqual(pet.discipline, 60.0)

        # Unnecessary scolding hurts happiness
        ok, _ = pet.discipline_pet()
        self.assertFalse(ok)
        self.assertLess(pet.happiness, 66.0)

    def test_evolution_and_adult_variants(self) -> None:
        pet = Pet(name="Star", stage="baby", age_seconds=STAGE_AGE_THRESHOLDS["baby"], discipline=80.0)
        pet.care_mistakes = 0
        # Advance cleanly keeping needs satisfied via periodic care actions
        while pet.age_seconds < STAGE_AGE_THRESHOLDS["adult"] + 10.0:
            pet.hunger = 80.0
            pet.happiness = 80.0
            pet.energy = 80.0
            pet.health = 100.0
            pet.clean()
            pet.advance_time(60.0, rng=random.Random(42))
        self.assertEqual(pet.stage, "adult")
        self.assertIn(pet.variant, ADULT_VARIANTS)
        self.assertEqual(pet.variant, "lumina")

    def test_prolonged_neglect_causes_death(self) -> None:
        pet = Pet(name="Neglected", stage="baby", age_seconds=20.0, hunger=0.0, happiness=0.0, health=20.0)
        pet.advance_time(500.0, rng=random.Random(7))
        self.assertEqual(pet.stage, "dead")
        self.assertFalse(pet.is_alive())

    def test_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "save.json"
            pet = Pet(name="SaveMe", stage="child", hunger=63.5, games_won=4, poops=1)
            save_pet(pet, save_path)

            loaded = load_pet(save_path)
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded.name, "SaveMe")
            self.assertEqual(loaded.stage, "child")
            self.assertAlmostEqual(loaded.hunger, 63.5)
            self.assertEqual(loaded.games_won, 4)
            self.assertEqual(loaded.poops, 1)

    def test_prepare_pet_offline_progression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "save.json"
            pet = Pet(name="Offline", stage="child", hunger=90.0, last_updated=time.time() - 60.0)
            save_pet(pet, save_path)

            resumed = prepare_pet(save_path, name="Ignored", reset=False, speed=1.0)
            self.assertEqual(resumed.name, "Offline")
            self.assertLess(resumed.hunger, 90.0)


class TestSpritesAndMinigames(unittest.TestCase):
    def test_all_sprites_render_five_lines(self) -> None:
        stages = ["egg", "baby", "child", "teen", "adult", "senior", "dead"]
        moods = ["idle", "happy", "sad", "sleeping", "sick", "eating"]
        for stage in stages:
            for mood in moods:
                for variant in ADULT_VARIANTS:
                    for frame in range(4):
                        lines = get_sprite_frame(stage, mood, variant=variant, frame_idx=frame)
                        self.assertEqual(len(lines), 5, f"Unexpected height for {stage}/{mood}/{variant}")

    def test_guess_game_flow(self) -> None:
        game = GuessGame(rng=random.Random(123))
        for _ in range(5):
            game.guess("L")
        self.assertTrue(game.finished)
        self.assertEqual(game.round_num, 5)

    def test_catch_game_collision_and_bounds(self) -> None:
        cg = CatchGame(width=20, height=6, player_x=10, rng=random.Random(5))
        cg.move(-100)
        self.assertEqual(cg.player_x, 1)
        cg.move(100)
        self.assertEqual(cg.player_x, 18)

        # Place treat directly above player so next even tick catches it
        cg.player_x = 10
        cg.tick_count = 1
        cg.items = [FallingItem(x=10, y=4, kind="treat")]
        cg.step()
        self.assertEqual(cg.score, 1)

        # Place bomb above player
        cg.tick_count = 1
        cg.items = [FallingItem(x=10, y=4, kind="bomb")]
        cg.step()
        self.assertEqual(cg.lives, 2)

    def test_render_bar(self) -> None:
        self.assertEqual(render_bar(100, 8), "[########]")
        self.assertEqual(render_bar(0, 8), "[--------]")
        self.assertEqual(render_bar(50, 8), "[####----]")


class TestConsoleSmoke(unittest.TestCase):
    def test_curses_tui_starts_and_quits_cleanly_in_pty(self) -> None:
        """Launch the actual CLI inside a pseudo-terminal and quit with 'q'."""
        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "pty_save.json"
            master_fd, slave_fd = pty.openpty()
            fcntl.ioctl(slave_fd, termios.TIOCSWINSZ, struct.pack("HHHH", 26, 80, 0, 0))
            env = os.environ.copy()
            env["TERM"] = "xterm-256color"

            proc = subprocess.Popen(
                ["python3", "-m", "tamagochi", "--save-file", str(save_path), "--name", "PtyPet"],
                cwd="/home/john/Projects/Tamagochi",
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                env=env,
                close_fds=True,
            )
            os.close(slave_fd)
            try:
                output = b""
                # Read rendered frames while interacting
                deadline = time.time() + 0.5
                while time.time() < deadline:
                    ready, _, _ = select.select([master_fd], [], [], 0.05)
                    if ready:
                        output += os.read(master_fd, 8192)

                os.write(master_fd, b"f")
                time.sleep(0.15)
                os.write(master_fd, b"q")

                # Drain remaining output until child closes PTY
                end_deadline = time.time() + 3.0
                while time.time() < end_deadline:
                    ready, _, _ = select.select([master_fd], [], [], 0.1)
                    if ready:
                        try:
                            chunk = os.read(master_fd, 8192)
                        except OSError:
                            break
                        if not chunk:
                            break
                        output += chunk
                    elif proc.poll() is not None:
                        break

                ret = proc.wait(timeout=3)
                self.assertEqual(ret, 0)
                self.assertTrue(save_path.exists())
                text = output.decode("utf-8", errors="ignore")
                self.assertIn("TAMAGOCHI CONSOLE", text)
                self.assertIn("PtyPet", text)
            finally:
                try:
                    os.close(master_fd)
                except OSError:
                    pass
                if proc.poll() is None:
                    proc.kill()


if __name__ == "__main__":
    unittest.main()
