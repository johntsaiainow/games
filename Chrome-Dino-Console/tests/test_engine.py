"""Unit tests for the Console Chrome Dino engine and sprites."""

from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import dino
from engine import DinoEngine, GamePhase, Obstacle
from sprites import (
    CACTUS_SMALL,
    CACTUS_TALL,
    CACTUS_VARIANTS,
    DINO_CRASH,
    DINO_DUCK_FRAMES,
    DINO_IDLE,
    DINO_JUMP,
    DINO_RUN_FRAMES,
    PTERO_FRAMES,
)


class TestSprites(unittest.TestCase):
    def test_all_sprites_have_valid_hitboxes_and_dimensions(self) -> None:
        all_sprites = [
            DINO_IDLE,
            DINO_JUMP,
            DINO_CRASH,
            *DINO_RUN_FRAMES,
            *DINO_DUCK_FRAMES,
            *CACTUS_VARIANTS,
            *PTERO_FRAMES,
        ]
        for spr in all_sprites:
            self.assertGreater(spr.width, 0)
            self.assertGreater(spr.height, 0)
            self.assertLess(spr.hitbox.left + spr.hitbox.right, spr.width)
            self.assertLess(spr.hitbox.top + spr.hitbox.bottom, spr.height)


class TestDinoEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.hs_path = Path(self.tmpdir.name) / "highscore"
        self.engine = DinoEngine(
            width=80,
            height=24,
            highscore_path=self.hs_path,
            rng=random.Random(42),
        )

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def _step(self, seconds: float, dt: float = 1.0 / 60.0) -> None:
        elapsed = 0.0
        while elapsed < seconds:
            step = min(dt, seconds - elapsed)
            self.engine.update(step)
            elapsed += step

    def test_initial_state_is_waiting(self) -> None:
        self.assertEqual(self.engine.phase, GamePhase.WAITING)
        self.assertEqual(self.engine.score, 0)
        self.assertEqual(self.engine.dino.y_offset, 0.0)
        self.assertFalse(self.engine.is_night)

    def test_jump_starts_game_and_clears_tall_cactus(self) -> None:
        self.engine.press_jump()
        self.assertEqual(self.engine.phase, GamePhase.RUNNING)
        self.assertGreater(self.engine.dino.vy, 0.0)

        max_y = 0.0
        for _ in range(90):
            self.engine.update(1.0 / 60.0)
            max_y = max(max_y, self.engine.dino.y_offset)
            if self.engine.dino.y_offset == 0.0 and self.engine.dino.vy == 0.0:
                break

        self.assertGreater(max_y, float(CACTUS_TALL.height))
        self.assertEqual(self.engine.dino.y_offset, 0.0)

    def test_cannot_double_jump_midair(self) -> None:
        self.engine.press_jump()
        self._step(0.15)
        vy_before = self.engine.dino.vy
        y_before = self.engine.dino.y_offset
        self.assertGreater(y_before, 0.0)

        self.engine.press_jump()
        self.assertEqual(self.engine.dino.vy, vy_before)

    def test_fast_fall_lands_faster_than_normal_jump(self) -> None:
        self.engine.press_jump()
        normal_frames = 0
        while True:
            self.engine.update(1.0 / 60.0)
            normal_frames += 1
            if self.engine.dino.y_offset == 0.0:
                break

        self.engine.reset_run()
        self.engine.press_jump()
        self._step(0.1)
        self.engine.press_duck()
        self.assertTrue(self.engine.dino.fast_falling)
        fast_frames = 6
        while self.engine.dino.y_offset > 0.0:
            self.engine.update(1.0 / 60.0)
            fast_frames += 1

        self.assertLess(fast_frames, normal_frames)

    def test_ducking_on_ground_expires_and_jump_cancels_duck(self) -> None:
        self.engine.start_or_restart()
        self.engine.press_duck()
        self.assertTrue(self.engine.dino.is_ducking)
        self.assertIn(self.engine.dino.current_sprite(GamePhase.RUNNING), DINO_DUCK_FRAMES)

        # Still ducking before timeout
        self._step(0.20)
        self.assertTrue(self.engine.dino.is_ducking)

        # Expires after DUCK_HOLD_DURATION
        self._step(0.30)
        self.assertFalse(self.engine.dino.is_ducking)

        # Jump immediately cancels duck
        self.engine.press_duck()
        self.assertTrue(self.engine.dino.is_ducking)
        self.engine.press_jump()
        self.assertFalse(self.engine.dino.is_ducking)
        self.assertGreater(self.engine.dino.vy, 0.0)

    def test_cactus_collision_triggers_game_over_and_saves_highscore(self) -> None:
        self.engine.start_or_restart()
        self.engine._score_accum = 123.0
        self.engine.score = 123
        self.engine.obstacles.append(
            Obstacle(kind="cactus", x=self.engine.dino.x + 2.0, y_offset=0.0, variant=CACTUS_SMALL)
        )
        self.engine.update(1.0 / 60.0)

        self.assertEqual(self.engine.phase, GamePhase.GAME_OVER)
        self.assertEqual(self.engine.high_score, 123)
        self.assertEqual(self.hs_path.read_text(encoding="utf-8").strip(), "123")

    def test_pterodactyl_altitudes_standing_vs_ducking(self) -> None:
        # High & mid pterodactyls hit standing dino, but ducking dino passes safely
        for y_off in (4.0, 5.0):
            with self.subTest(y_off=y_off):
                self.engine.reset_run()
                self.engine.obstacles = [
                    Obstacle(kind="ptero", x=self.engine.dino.x + 2.0, y_offset=y_off, variant=PTERO_FRAMES[0])
                ]
                self.engine.update(1.0 / 60.0)
                self.assertEqual(self.engine.phase, GamePhase.GAME_OVER)

                self.engine.reset_run()
                self.engine.press_duck()
                self.engine.obstacles = [
                    Obstacle(kind="ptero", x=self.engine.dino.x + 2.0, y_offset=y_off, variant=PTERO_FRAMES[0])
                ]
                self.engine.update(1.0 / 60.0)
                self.assertEqual(self.engine.phase, GamePhase.RUNNING)

        # Low pterodactyl hits ducking dino too (must jump)
        self.engine.reset_run()
        self.engine.press_duck()
        self.engine.obstacles = [
            Obstacle(kind="ptero", x=self.engine.dino.x + 2.0, y_offset=0.0, variant=PTERO_FRAMES[0])
        ]
        self.engine.update(1.0 / 60.0)
        self.assertEqual(self.engine.phase, GamePhase.GAME_OVER)

    def test_pause_freezes_simulation(self) -> None:
        self.engine.start_or_restart()
        self._step(0.5)
        dist_before = self.engine.distance
        self.engine.toggle_pause()
        self.assertEqual(self.engine.phase, GamePhase.PAUSED)

        self._step(1.0)
        self.assertEqual(self.engine.distance, dist_before)

        self.engine.toggle_pause()
        self.assertEqual(self.engine.phase, GamePhase.RUNNING)
        self._step(0.2)
        self.assertGreater(self.engine.distance, dist_before)

    def test_day_night_cycle_and_milestone_flash(self) -> None:
        self.engine.start_or_restart()
        self.engine.sound_enabled = True
        self.engine._score_accum = 99.8
        self.engine.score = 99
        self._step(0.1)
        self.assertGreaterEqual(self.engine.score, 100)
        self.assertEqual(self.engine.milestone_display_score, 100)
        self.assertGreater(self.engine.milestone_flash_timer, 0.0)
        self.assertTrue(self.engine.milestone_bell_pending)

        self.engine.score = 700
        self.assertTrue(self.engine.is_night)
        self.engine.score = 949
        self.assertTrue(self.engine.is_night)
        self.engine.score = 950
        self.assertFalse(self.engine.is_night)
        self.engine.score = 1400
        self.assertTrue(self.engine.is_night)

    def test_restart_cooldown_and_reset_preserves_highscore(self) -> None:
        self.engine.start_or_restart()
        self.engine.score = 55
        self.engine._handle_crash()
        self.assertEqual(self.engine.high_score, 55)

        # Too early to restart
        self.engine.start_or_restart()
        self.assertEqual(self.engine.phase, GamePhase.GAME_OVER)

        # After cooldown
        self._step(self.engine.RESTART_COOLDOWN + 0.05)
        self.engine.start_or_restart()
        self.assertEqual(self.engine.phase, GamePhase.RUNNING)
        self.assertEqual(self.engine.score, 0)
        self.assertEqual(self.engine.high_score, 55)
        self.assertEqual(self.engine.obstacles, [])

    def test_ptero_spawning_unlocked_after_threshold(self) -> None:
        self.engine.start_or_restart()
        self.engine._score_accum = 300.0
        self.engine.score = 300

        saw_ptero = False
        for _ in range(2000):
            # Keep dino safely high so it doesn't crash during spawning simulation
            self.engine.dino.y_offset = 100.0
            self.engine.dino.vy = 0.0
            self.engine.update(1.0 / 60.0)
            if any(obs.kind == "ptero" for obs in self.engine.obstacles):
                saw_ptero = True
                break
        self.assertTrue(saw_ptero)


class TestRendererSmoke(unittest.TestCase):
    def test_parse_args_defaults_and_flags(self) -> None:
        args = dino.parse_args(["--light", "--no-color", "--sound", "--speed", "1.5"])
        self.assertTrue(args.light)
        self.assertTrue(args.no_color)
        self.assertTrue(args.sound)
        self.assertEqual(args.speed, 1.5)

    def test_render_frame_handles_normal_and_small_terminal(self) -> None:
        fake_win = mock.MagicMock()
        palette = dino.ColorPalette(use_color=False, light_day=False)

        with tempfile.TemporaryDirectory() as tmpdir:
            engine = DinoEngine(width=80, height=24, highscore_path=Path(tmpdir) / "hs")
            fake_win.getmaxyx.return_value = (24, 80)
            dino.render_frame(fake_win, engine, palette)
            self.assertTrue(fake_win.refresh.called)

            # Too-small terminal should show resize prompt without error
            fake_win.reset_mock()
            fake_win.getmaxyx.return_value = (8, 30)
            dino.render_frame(fake_win, engine, palette)
            self.assertTrue(fake_win.refresh.called)


if __name__ == "__main__":
    unittest.main()
