"""Main Pygame application, input handling, high score persistence, and screen states."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pygame

from rode_runner.constants import (
    COLOR_ACCENT,
    COLOR_DANGER,
    COLOR_PLAYER_SUIT,
    COLOR_SUCCESS,
    FIXED_DT,
    FPS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    STARTING_LIVES,
)
from rode_runner.engine import GameState, InputState
from rode_runner.levels import LEVELS
from rode_runner.renderer import Renderer
from rode_runner.sound import SoundBank


def _highscore_path() -> Path:
    data_dir = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return data_dir / "rode_runner" / "highscore.json"


def load_high_score() -> int:
    """Load persisted high score from disk, returning 0 on error."""
    try:
        path = _highscore_path()
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return max(0, int(data.get("high_score", 0)))
    except (OSError, ValueError, TypeError):
        pass
    return 0


def save_high_score(score: int) -> None:
    """Persist high score safely to user data directory."""
    try:
        path = _highscore_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"high_score": int(score)}), encoding="utf-8")
    except OSError:
        pass


class RodeRunnerApp:
    """Top-level game loop and state controller."""

    def __init__(self) -> None:
        pygame.init()
        flags = pygame.SCALED
        try:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Rode Runner")

        self.clock = pygame.time.Clock()
        self.renderer = Renderer()
        self.sound = SoundBank()
        pygame.display.set_icon(self.renderer.gold_surf)

        self.high_score: int = load_high_score()
        self.screen_state: str = "TITLE"  # TITLE | LEVEL_INTRO | PLAYING | PAUSED | DEAD | LEVEL_CLEAR | VICTORY | GAME_OVER
        self.selected_level_idx: int = 0
        self.current_level_idx: int = 0
        self.state_timer: float = 0.0
        self.title_elapsed: float = 0.0
        self.running: bool = True

        self._level_start_score: int = 0
        self.game_state: GameState = GameState(LEVELS[0], score=0, lives=STARTING_LIVES)

    def start_new_run(self, level_idx: int) -> None:
        """Begin a fresh run starting at level_idx."""
        self.current_level_idx = level_idx % len(LEVELS)
        self._level_start_score = 0
        self.game_state = GameState(
            LEVELS[self.current_level_idx],
            score=0,
            lives=STARTING_LIVES,
        )
        self.screen_state = "LEVEL_INTRO"
        self.state_timer = 1.5

    def _reload_current_level(self, lives: int, score: int) -> None:
        self._level_start_score = score
        self.game_state = GameState(
            LEVELS[self.current_level_idx],
            score=score,
            lives=lives,
        )

    def _update_high_score(self) -> None:
        if self.game_state.score > self.high_score:
            self.high_score = self.game_state.score
            save_high_score(self.high_score)

    def _read_gameplay_input(self) -> InputState:
        keys = pygame.key.get_pressed()
        return InputState(
            left=bool(keys[pygame.K_LEFT] or keys[pygame.K_a]),
            right=bool(keys[pygame.K_RIGHT] or keys[pygame.K_d]),
            up=bool(keys[pygame.K_UP] or keys[pygame.K_w]),
            down=bool(keys[pygame.K_DOWN] or keys[pygame.K_s]),
            dig_left=bool(keys[pygame.K_z] or keys[pygame.K_q] or keys[pygame.K_j]),
            dig_right=bool(keys[pygame.K_x] or keys[pygame.K_e] or keys[pygame.K_k]),
        )

    def handle_events(self) -> None:
        """Process Pygame event queue."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type != pygame.KEYDOWN:
                continue

            key = event.key
            if key == pygame.K_m:
                self.sound.toggle_mute()
                continue

            if self.screen_state == "TITLE":
                if key in (pygame.K_LEFT, pygame.K_a):
                    self.selected_level_idx = (self.selected_level_idx - 1) % len(LEVELS)
                    self.sound.play("menu")
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    self.selected_level_idx = (self.selected_level_idx + 1) % len(LEVELS)
                    self.sound.play("menu")
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.sound.play("menu")
                    self.start_new_run(self.selected_level_idx)
                elif key == pygame.K_ESCAPE:
                    self.running = False

            elif self.screen_state == "LEVEL_INTRO":
                if key in (
                    pygame.K_RETURN,
                    pygame.K_SPACE,
                    pygame.K_LEFT,
                    pygame.K_RIGHT,
                    pygame.K_UP,
                    pygame.K_DOWN,
                    pygame.K_w,
                    pygame.K_a,
                    pygame.K_s,
                    pygame.K_d,
                ):
                    self.screen_state = "PLAYING"

            elif self.screen_state == "PLAYING":
                if key in (pygame.K_p, pygame.K_ESCAPE):
                    self.screen_state = "PAUSED"
                    self.sound.play("menu")
                elif key == pygame.K_r:
                    self._reload_current_level(self.game_state.lives, self._level_start_score)
                    self.sound.play("menu")

            elif self.screen_state == "PAUSED":
                if key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                    self.screen_state = "PLAYING"
                    self.sound.play("menu")
                elif key == pygame.K_r:
                    self._reload_current_level(self.game_state.lives, self._level_start_score)
                    self.screen_state = "PLAYING"
                    self.sound.play("menu")
                elif key in (pygame.K_BACKSPACE, pygame.K_t):
                    self.screen_state = "TITLE"
                    self.sound.play("menu")

            elif self.screen_state == "LEVEL_CLEAR":
                if key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._advance_after_clear()

            elif self.screen_state in ("GAME_OVER", "VICTORY"):
                if key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.screen_state = "TITLE"
                    self.sound.play("menu")
                elif key == pygame.K_r:
                    self.start_new_run(0)

    def _advance_after_clear(self) -> None:
        if self.current_level_idx + 1 < len(LEVELS):
            self.current_level_idx += 1
            self._reload_current_level(self.game_state.lives, self.game_state.score)
            self.screen_state = "LEVEL_INTRO"
            self.state_timer = 1.5
        else:
            self.screen_state = "VICTORY"

    def update(self, dt: float) -> None:
        """Advance app state by dt seconds."""
        if self.screen_state == "TITLE":
            self.title_elapsed += dt
            return

        if self.screen_state == "LEVEL_INTRO":
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self.screen_state = "PLAYING"
            return

        if self.screen_state == "PLAYING":
            inp = self._read_gameplay_input()
            self.game_state.step(dt, inp)
            for snd_name in self.game_state.pop_sound_events():
                self.sound.play(snd_name)
            self._update_high_score()

            if self.game_state.level_cleared:
                self.screen_state = "LEVEL_CLEAR"
                self.state_timer = 2.0
            elif self.game_state.player_dead:
                self.screen_state = "DEAD"
                self.state_timer = 1.15

        elif self.screen_state == "DEAD":
            self.game_state.step(dt, InputState())
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                if self.game_state.lives > 0:
                    self._reload_current_level(self.game_state.lives, self._level_start_score)
                    self.screen_state = "PLAYING"
                else:
                    self.screen_state = "GAME_OVER"

        elif self.screen_state == "LEVEL_CLEAR":
            self.game_state.step(dt, InputState())
            self.state_timer -= dt
            if self.state_timer <= 0.0:
                self._advance_after_clear()

    def render(self) -> None:
        """Draw current frame to display surface."""
        if self.screen_state == "TITLE":
            self.renderer.render_title_screen(
                self.screen,
                self.selected_level_idx,
                self.high_score,
                self.title_elapsed,
            )
        else:
            self.renderer.render_game(self.screen, self.game_state)
            self.renderer.render_hud(self.screen, self.game_state, self.high_score, self.sound.muted)

            if self.screen_state == "LEVEL_INTRO":
                lvl = self.game_state.level_def
                self.renderer.render_center_overlay(
                    self.screen,
                    f"LEVEL {lvl.number}: {lvl.name}",
                    lvl.subtitle,
                    "GET READY!  (PRESS ANY MOVEMENT KEY TO BEGIN)",
                    COLOR_PLAYER_SUIT,
                )
            elif self.screen_state == "PAUSED":
                self.renderer.render_center_overlay(
                    self.screen,
                    "PAUSED",
                    "[P / ESC] Resume   [R] Retry Level   [T] Title Screen",
                    f"CURRENT SCORE: {self.game_state.score:06d}",
                    COLOR_ACCENT,
                )
            elif self.screen_state == "LEVEL_CLEAR":
                self.renderer.render_center_overlay(
                    self.screen,
                    "VAULT CLEARED!",
                    f"LEVEL BONUS +1500   |   SCORE: {self.game_state.score:06d}",
                    "PRESS ENTER TO CONTINUE",
                    COLOR_SUCCESS,
                )
            elif self.screen_state == "GAME_OVER":
                self.renderer.render_center_overlay(
                    self.screen,
                    "GAME OVER",
                    f"FINAL SCORE: {self.game_state.score:06d}   |   HIGH SCORE: {self.high_score:06d}",
                    "[R] PLAY AGAIN   |   [ENTER] TITLE SCREEN",
                    COLOR_DANGER,
                )
            elif self.screen_state == "VICTORY":
                self.renderer.render_center_overlay(
                    self.screen,
                    "GRAND HEIST COMPLETE!",
                    f"ALL 8 VAULTS CLEARED!   FINAL SCORE: {self.game_state.score:06d}",
                    "[R] PLAY AGAIN   |   [ENTER] TITLE SCREEN",
                    COLOR_SUCCESS,
                )

        pygame.display.flip()

    def run(self, max_frames: int | None = None) -> None:
        """Execute main loop until quit or max_frames reached."""
        frames = 0
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            if dt <= 0.0:
                dt = FIXED_DT
            self.handle_events()
            self.update(dt)
            self.render()
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
        pygame.quit()
