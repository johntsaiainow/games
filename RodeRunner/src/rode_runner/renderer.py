"""Pixel-art sprite generator, game world renderer, and UI overlays for Rode Runner."""

from __future__ import annotations

import math
import pygame

from rode_runner.constants import (
    COLOR_ACCENT,
    COLOR_BAR,
    COLOR_BAR_HIGHLIGHT,
    COLOR_BEAM,
    COLOR_BG,
    COLOR_BG_GRID,
    COLOR_BRICK_BASE,
    COLOR_BRICK_DARK,
    COLOR_BRICK_LIGHT,
    COLOR_BRICK_MORTAR,
    COLOR_DANGER,
    COLOR_EXIT_GLOW,
    COLOR_EXIT_LADDER,
    COLOR_GOLD,
    COLOR_GOLD_HIGHLIGHT,
    COLOR_GOLD_SHADOW,
    COLOR_GUARD_DARK,
    COLOR_GUARD_SUIT,
    COLOR_GUARD_VISOR,
    COLOR_HUD_BG,
    COLOR_HUD_BORDER,
    COLOR_LADDER,
    COLOR_LADDER_SHADOW,
    COLOR_PLAYER_SKIN,
    COLOR_PLAYER_SUIT,
    COLOR_PLAYER_TRIM,
    COLOR_PLAYER_VISOR,
    COLOR_SOLID_BASE,
    COLOR_SOLID_DARK,
    COLOR_SOLID_LIGHT,
    COLOR_SUCCESS,
    COLOR_TEXT,
    COLOR_TEXT_DIM,
    GRID_COLS,
    GRID_ROWS,
    HOLE_WARN_TIME,
    PLAYFIELD_HEIGHT,
    PLAYFIELD_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TILE_SIZE,
    Tile,
)
from rode_runner.engine import GameState, Guard, Player
from rode_runner.levels import LEVELS


def _make_surface(w: int = TILE_SIZE, h: int = TILE_SIZE) -> pygame.Surface:
    return pygame.Surface((w, h), pygame.SRCALPHA)


class Renderer:
    """Renders tiles, entities, particles, HUD, and menu screens."""

    def __init__(self) -> None:
        self.font_title = pygame.font.SysFont("monospace", 48, bold=True)
        self.font_large = pygame.font.SysFont("monospace", 28, bold=True)
        self.font_med = pygame.font.SysFont("monospace", 18, bold=True)
        self.font_small = pygame.font.SysFont("monospace", 14, bold=True)
        self.font_tiny = pygame.font.SysFont("monospace", 12, bold=False)

        self.brick_surf = self._build_brick_tile()
        self.solid_surf = self._build_solid_tile()
        self.ladder_surf = self._build_ladder_tile(COLOR_LADDER, COLOR_LADDER_SHADOW)
        self.exit_ladder_surf = self._build_ladder_tile(COLOR_EXIT_LADDER, COLOR_EXIT_GLOW)
        self.bar_surf = self._build_bar_tile()
        self.gold_surf = self._build_gold_tile()
        self.life_icon = self._build_life_icon()

    # ------------------------------------------------------------------
    # Cached tile builders
    # ------------------------------------------------------------------
    def _build_brick_tile(self) -> pygame.Surface:
        s = _make_surface()
        s.fill(COLOR_BRICK_MORTAR)
        # 2 rows of staggered bricks inside 32x32
        rects = [
            (1, 1, 14, 13),
            (17, 1, 14, 13),
            (1, 16, 7, 14),
            (10, 16, 13, 14),
            (25, 16, 6, 14),
        ]
        for rx, ry, rw, rh in rects:
            pygame.draw.rect(s, COLOR_BRICK_BASE, (rx, ry, rw, rh))
            pygame.draw.line(s, COLOR_BRICK_LIGHT, (rx, ry), (rx + rw - 1, ry), 2)
            pygame.draw.line(s, COLOR_BRICK_DARK, (rx, ry + rh - 2), (rx + rw - 1, ry + rh - 1), 2)
        return s

    def _build_solid_tile(self) -> pygame.Surface:
        s = _make_surface()
        s.fill(COLOR_SOLID_DARK)
        pygame.draw.rect(s, COLOR_SOLID_BASE, (2, 2, TILE_SIZE - 4, TILE_SIZE - 4))
        pygame.draw.line(s, COLOR_SOLID_LIGHT, (2, 2), (TILE_SIZE - 3, 2), 2)
        pygame.draw.line(s, COLOR_SOLID_LIGHT, (2, 2), (2, TILE_SIZE - 3), 2)
        # Corner rivets
        for cx, cy in ((6, 6), (TILE_SIZE - 7, 6), (6, TILE_SIZE - 7), (TILE_SIZE - 7, TILE_SIZE - 7)):
            pygame.draw.circle(s, COLOR_SOLID_LIGHT, (cx, cy), 2)
        return s

    def _build_ladder_tile(
        self, main_col: tuple[int, int, int], shadow_col: tuple[int, int, int]
    ) -> pygame.Surface:
        s = _make_surface()
        # Left & right vertical rails
        pygame.draw.rect(s, shadow_col, (6, 0, 4, TILE_SIZE))
        pygame.draw.rect(s, shadow_col, (22, 0, 4, TILE_SIZE))
        pygame.draw.rect(s, main_col, (7, 0, 2, TILE_SIZE))
        pygame.draw.rect(s, main_col, (23, 0, 2, TILE_SIZE))
        # Horizontal rungs
        for ry in (4, 12, 20, 28):
            pygame.draw.rect(s, shadow_col, (8, ry, 16, 3))
            pygame.draw.rect(s, main_col, (8, ry, 16, 2))
        return s

    def _build_bar_tile(self) -> pygame.Surface:
        s = _make_surface()
        pygame.draw.rect(s, (72, 86, 112), (0, 5, TILE_SIZE, 5))
        pygame.draw.rect(s, COLOR_BAR, (0, 6, TILE_SIZE, 3))
        pygame.draw.line(s, COLOR_BAR_HIGHLIGHT, (0, 6), (TILE_SIZE - 1, 6), 1)
        return s

    def _build_gold_tile(self) -> pygame.Surface:
        s = _make_surface()
        # Beveled gold chest
        pygame.draw.rect(s, COLOR_GOLD_SHADOW, (5, 11, 22, 16), border_radius=3)
        pygame.draw.rect(s, COLOR_GOLD, (6, 12, 20, 14), border_radius=3)
        pygame.draw.rect(s, COLOR_GOLD_HIGHLIGHT, (7, 13, 18, 4), border_radius=2)
        # Center band & clasp
        pygame.draw.rect(s, COLOR_GOLD_SHADOW, (14, 12, 4, 14))
        pygame.draw.rect(s, (255, 255, 255), (15, 16, 2, 4))
        return s

    def _build_life_icon(self) -> pygame.Surface:
        s = _make_surface(20, 20)
        pygame.draw.circle(s, COLOR_PLAYER_SKIN, (10, 5), 4)
        pygame.draw.rect(s, COLOR_PLAYER_SUIT, (6, 9, 8, 7), border_radius=2)
        pygame.draw.rect(s, COLOR_PLAYER_TRIM, (6, 12, 8, 2))
        return s

    # ------------------------------------------------------------------
    # Dynamic character drawing
    # ------------------------------------------------------------------
    def _draw_runner(self, surf: pygame.Surface, player: Player, is_guard: bool = False, carrying_gold: bool = False, trapped: bool = False) -> None:
        px = int(player.x * TILE_SIZE)
        py = int(player.y * TILE_SIZE)
        cx = px + TILE_SIZE // 2

        suit = COLOR_GUARD_SUIT if is_guard else COLOR_PLAYER_SUIT
        trim = COLOR_GUARD_DARK if is_guard else COLOR_PLAYER_TRIM
        visor = COLOR_GUARD_VISOR if is_guard else COLOR_PLAYER_VISOR
        head = (220, 38, 38) if is_guard else COLOR_PLAYER_SKIN

        phase = player.anim_time * 10.0
        stride = int(round(math.sin(phase) * 4)) if not trapped else int(round(math.sin(phase * 1.8) * 2))

        # Subtle shadow under feet when standing
        if not player.is_falling and not player.is_hanging and not trapped:
            pygame.draw.ellipse(surf, (0, 0, 0, 90), (cx - 8, py + 28, 16, 4))

        # Legs
        if player.is_climbing:
            ly1 = py + 21 + (2 if math.sin(phase) > 0 else -1)
            ly2 = py + 21 + (-1 if math.sin(phase) > 0 else 2)
            pygame.draw.line(surf, trim, (cx - 4, py + 19), (cx - 5, ly1 + 6), 3)
            pygame.draw.line(surf, trim, (cx + 4, py + 19), (cx + 5, ly2 + 6), 3)
        elif player.is_hanging:
            pygame.draw.line(surf, trim, (cx - 3, py + 20), (cx - 4 + stride // 2, py + 29), 3)
            pygame.draw.line(surf, trim, (cx + 3, py + 20), (cx + 4 - stride // 2, py + 29), 3)
        else:
            pygame.draw.line(surf, trim, (cx - 3, py + 20), (cx - 4 - stride, py + 30), 3)
            pygame.draw.line(surf, trim, (cx + 3, py + 20), (cx + 4 + stride, py + 30), 3)

        # Torso
        body_y = py + (12 if player.is_hanging else 10)
        pygame.draw.rect(surf, suit, (cx - 6, body_y, 12, 11), border_radius=2)
        pygame.draw.rect(surf, trim, (cx - 6, body_y + 5, 12, 2))

        # Arms
        if player.is_hanging:
            # Arms stretched up to bar at py + 7
            pygame.draw.line(surf, suit, (cx - 5, body_y + 2), (cx - 5 + stride // 2, py + 7), 3)
            pygame.draw.line(surf, suit, (cx + 5, body_y + 2), (cx + 5 - stride // 2, py + 7), 3)
        elif player.is_climbing:
            ay1 = body_y - 3 if math.sin(phase) > 0 else body_y + 4
            ay2 = body_y + 4 if math.sin(phase) > 0 else body_y - 3
            pygame.draw.line(surf, suit, (cx - 6, body_y + 2), (cx - 9, ay1), 3)
            pygame.draw.line(surf, suit, (cx + 6, body_y + 2), (cx + 9, ay2), 3)
        elif player.is_falling:
            pygame.draw.line(surf, suit, (cx - 6, body_y + 2), (cx - 11, body_y - 4), 3)
            pygame.draw.line(surf, suit, (cx + 6, body_y + 2), (cx + 11, body_y - 4), 3)
        else:
            pygame.draw.line(surf, suit, (cx - 6, body_y + 2), (cx - 9 + stride, body_y + 7), 3)
            pygame.draw.line(surf, suit, (cx + 6, body_y + 2), (cx + 9 - stride, body_y + 7), 3)

        # Head & Visor
        head_y = py + (7 if player.is_hanging else 5)
        pygame.draw.circle(surf, head, (cx, head_y), 5)
        if not is_guard:
            # Adventurer cap / helmet rim
            pygame.draw.rect(surf, COLOR_PLAYER_TRIM, (cx - 6, head_y - 5, 12, 3), border_radius=1)
        visor_x = cx + (1 if player.facing > 0 else -5)
        pygame.draw.rect(surf, visor, (visor_x, head_y - 2, 5, 3), border_radius=1)

        # Carried gold indicator above guard
        if carrying_gold:
            pygame.draw.rect(surf, COLOR_GOLD_SHADOW, (cx - 6, py - 6, 12, 8), border_radius=2)
            pygame.draw.rect(surf, COLOR_GOLD, (cx - 5, py - 5, 10, 6), border_radius=1)

    # ------------------------------------------------------------------
    # Playfield & HUD rendering
    # ------------------------------------------------------------------
    def render_game(self, surf: pygame.Surface, state: GameState) -> None:
        """Render active level playfield, entities, particles, and HUD."""
        surf.fill(COLOR_BG)

        # Subtle background grid lines for depth
        for c in range(0, PLAYFIELD_WIDTH, TILE_SIZE):
            pygame.draw.line(surf, COLOR_BG_GRID, (c, 0), (c, PLAYFIELD_HEIGHT))
        for r in range(0, PLAYFIELD_HEIGHT, TILE_SIZE):
            pygame.draw.line(surf, COLOR_BG_GRID, (0, r), (PLAYFIELD_WIDTH, r))

        # Static & dynamic tiles
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                px = c * TILE_SIZE
                py = r * TILE_SIZE
                raw = state.grid[r][c]

                if (c, r) in state.dug_holes:
                    hole = state.dug_holes[(c, r)]
                    # Regrowth warning animation during final HOLE_WARN_TIME
                    if hole.timer <= HOLE_WARN_TIME:
                        progress = 1.0 - (hole.timer / HOLE_WARN_TIME)
                        h_fill = max(4, int(TILE_SIZE * progress))
                        sub = self.brick_surf.subsurface((0, TILE_SIZE - h_fill, TILE_SIZE, h_fill))
                        # Flash softly while regrowing
                        if int(hole.timer * 14) % 2 == 0:
                            surf.blit(sub, (px, py + TILE_SIZE - h_fill))
                        else:
                            ghost = sub.copy()
                            ghost.set_alpha(150)
                            surf.blit(ghost, (px, py + TILE_SIZE - h_fill))
                    else:
                        pygame.draw.rect(surf, (24, 18, 22), (px + 2, py + 2, TILE_SIZE - 4, TILE_SIZE - 4))
                    continue

                if raw == Tile.BRICK:
                    surf.blit(self.brick_surf, (px, py))
                elif raw == Tile.SOLID:
                    surf.blit(self.solid_surf, (px, py))
                elif raw == Tile.TRAPDOOR:
                    if (c, r) in state.triggered_trapdoors:
                        ghost = self.brick_surf.copy()
                        ghost.set_alpha(95)
                        surf.blit(ghost, (px, py))
                        pygame.draw.rect(surf, COLOR_DANGER, (px + 2, py + 2, TILE_SIZE - 4, TILE_SIZE - 4), 1)
                    else:
                        surf.blit(self.brick_surf, (px, py))
                elif raw == Tile.LADDER:
                    surf.blit(self.ladder_surf, (px, py))
                elif raw == Tile.BAR:
                    surf.blit(self.bar_surf, (px, py))
                elif raw == Tile.EXIT:
                    if state.exit_revealed:
                        # Pulsing emerald exit glow
                        pulse = 0.75 + 0.25 * math.sin(state.elapsed_time * 7.0)
                        glow = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                        glow.fill((94, 242, 162, int(45 * pulse)))
                        surf.blit(glow, (px, py))
                        surf.blit(self.exit_ladder_surf, (px, py))

        # Gold chests with gentle sparkle bob
        bob = math.sin(state.elapsed_time * 4.5) * 2.0
        for gc, gr in state.gold_items:
            gx = gc * TILE_SIZE
            gy = int(gr * TILE_SIZE + bob)
            surf.blit(self.gold_surf, (gx, gy))
            # Periodic glint
            if int((state.elapsed_time * 3.0 + gc + gr) % 5) == 0:
                pygame.draw.circle(surf, (255, 255, 220), (gx + 22, gy + 14), 2)

        # Digging laser beams
        for beam in state.dig_beams:
            sx = int((beam.start_x + 0.5) * TILE_SIZE)
            sy = int((beam.start_y + 0.55) * TILE_SIZE)
            tx = int((beam.target_col + 0.5) * TILE_SIZE)
            ty = int((beam.target_row + 0.4) * TILE_SIZE)
            pygame.draw.line(surf, COLOR_BEAM, (sx, sy), (tx, ty), 4)
            pygame.draw.line(surf, (255, 255, 255), (sx, sy), (tx, ty), 2)

        # Guards
        for g in state.guards:
            if g.state == "RESPAWNING":
                continue
            self._draw_runner(
                surf,
                g,  # type: ignore[arg-type]
                is_guard=True,
                carrying_gold=g.carrying_gold,
                trapped=(g.state == "TRAPPED"),
            )

        # Player (unless dead)
        if not state.player_dead:
            self._draw_runner(surf, state.player, is_guard=False)

        # Particles
        for p in state.particles:
            alpha = max(0, min(255, int(255 * (p.life / p.max_life))))
            ps = pygame.Surface((p.size, p.size), pygame.SRCALPHA)
            ps.fill((*p.color, alpha))
            surf.blit(ps, (int(p.x * TILE_SIZE), int(p.y * TILE_SIZE)))

        # Floating score popups
        for ft in state.floating_texts:
            txt_surf = self.font_small.render(ft.text, True, ft.color)
            tx = int(ft.x * TILE_SIZE - txt_surf.get_width() // 2)
            ty = int(ft.y * TILE_SIZE)
            surf.blit(txt_surf, (tx, ty))

        # Banner toast (e.g. exit revealed)
        if state.banner_timer > 0.0 and state.banner_message:
            banner_surf = self.font_med.render(state.banner_message, True, COLOR_EXIT_LADDER)
            pad_x, pad_y = 18, 8
            bw = banner_surf.get_width() + pad_x * 2
            bh = banner_surf.get_height() + pad_y * 2
            bx = (PLAYFIELD_WIDTH - bw) // 2
            by = 16
            panel = pygame.Surface((bw, bh), pygame.SRCALPHA)
            panel.fill((10, 16, 28, 220))
            pygame.draw.rect(panel, COLOR_EXIT_LADDER, (0, 0, bw, bh), 2, border_radius=6)
            surf.blit(panel, (bx, by))
            surf.blit(banner_surf, (bx + pad_x, by + pad_y))

    def render_hud(
        self,
        surf: pygame.Surface,
        state: GameState,
        high_score: int,
        muted: bool,
    ) -> None:
        """Render bottom status bar."""
        hud_rect = pygame.Rect(0, PLAYFIELD_HEIGHT, SCREEN_WIDTH, SCREEN_HEIGHT - PLAYFIELD_HEIGHT)
        pygame.draw.rect(surf, COLOR_HUD_BG, hud_rect)
        pygame.draw.line(surf, COLOR_HUD_BORDER, (0, PLAYFIELD_HEIGHT), (SCREEN_WIDTH, PLAYFIELD_HEIGHT), 2)

        y_lbl = PLAYFIELD_HEIGHT + 10
        y_val = PLAYFIELD_HEIGHT + 30

        def draw_stat(x: int, label: str, val: str, val_color: tuple[int, int, int] = COLOR_TEXT) -> None:
            l_s = self.font_tiny.render(label, True, COLOR_TEXT_DIM)
            v_s = self.font_med.render(val, True, val_color)
            surf.blit(l_s, (x, y_lbl))
            surf.blit(v_s, (x, y_val))

        draw_stat(20, "SCORE", f"{state.score:06d}", COLOR_ACCENT)
        draw_stat(140, "HI-SCORE", f"{max(high_score, state.score):06d}", COLOR_TEXT)
        draw_stat(275, f"LVL {state.level_def.number}/{len(LEVELS)}", state.level_def.name, COLOR_PLAYER_SUIT)

        gold_left = len(state.gold_items) + sum(1 for g in state.guards if g.carrying_gold)
        gold_txt = "EXIT OPEN!" if state.exit_revealed else f"{gold_left}/{state.total_gold}"
        gold_col = COLOR_EXIT_LADDER if state.exit_revealed else COLOR_GOLD
        draw_stat(535, "GOLD", gold_txt, gold_col)

        # Lives icons
        l_s = self.font_tiny.render("LIVES", True, COLOR_TEXT_DIM)
        surf.blit(l_s, (685, y_lbl))
        for i in range(max(0, state.lives)):
            if i < 6:
                surf.blit(self.life_icon, (685 + i * 22, y_val + 1))

        # Audio & quick keys hint
        mute_txt = "MUTE:ON" if muted else "SND:ON"
        mute_col = COLOR_DANGER if muted else COLOR_SUCCESS
        m_s = self.font_tiny.render(f"[M] {mute_txt}", True, mute_col)
        r_s = self.font_tiny.render("[R] RETRY  [P] PAUSE", True, COLOR_TEXT_DIM)
        surf.blit(m_s, (SCREEN_WIDTH - m_s.get_width() - 16, y_lbl))
        surf.blit(r_s, (SCREEN_WIDTH - r_s.get_width() - 16, y_val + 6))

    # ------------------------------------------------------------------
    # Full-screen & overlay UI states
    # ------------------------------------------------------------------
    def render_title_screen(
        self,
        surf: pygame.Surface,
        selected_level_idx: int,
        high_score: int,
        elapsed: float,
    ) -> None:
        """Render the arcade title screen with level selector and controls."""
        surf.fill(COLOR_BG)
        for c in range(0, SCREEN_WIDTH, TILE_SIZE):
            pygame.draw.line(surf, COLOR_BG_GRID, (c, 0), (c, SCREEN_HEIGHT))
        for r in range(0, SCREEN_HEIGHT, TILE_SIZE):
            pygame.draw.line(surf, COLOR_BG_GRID, (0, r), (SCREEN_WIDTH, r))

        # Decorative brick floor & animated runner chasing gold
        floor_y = SCREEN_HEIGHT - TILE_SIZE * 2
        for c in range(GRID_COLS):
            surf.blit(self.brick_surf, (c * TILE_SIZE, floor_y))
            surf.blit(self.solid_surf, (c * TILE_SIZE, floor_y + TILE_SIZE))

        demo_x = ((elapsed * 4.2) % (GRID_COLS + 4)) - 2
        demo_player = Player(x=demo_x, y=floor_y / TILE_SIZE - 1, facing=1, anim_time=elapsed)
        demo_guard = Guard(
            x=demo_x - 3.2,
            y=floor_y / TILE_SIZE - 1,
            spawn_col=0,
            spawn_row=0,
            facing=1,
            anim_time=elapsed,
        )
        self._draw_runner(surf, demo_player, is_guard=False)
        self._draw_runner(surf, demo_guard, is_guard=True)  # type: ignore[arg-type]

        # Title header
        title = self.font_title.render("RODE RUNNER", True, COLOR_ACCENT)
        shadow = self.font_title.render("RODE RUNNER", True, (120, 53, 15))
        tx = (SCREEN_WIDTH - title.get_width()) // 2
        surf.blit(shadow, (tx + 3, 45))
        surf.blit(title, (tx, 42))

        sub = self.font_med.render("CLASSIC GOLD-HEIST PUZZLE PLATFORMER", True, COLOR_PLAYER_SUIT)
        surf.blit(sub, ((SCREEN_WIDTH - sub.get_width()) // 2, 102))

        hi = self.font_small.render(f"HIGH SCORE: {high_score:06d}", True, COLOR_GOLD)
        surf.blit(hi, ((SCREEN_WIDTH - hi.get_width()) // 2, 134))

        # Level selection panel
        lvl = LEVELS[selected_level_idx]
        box_w, box_h = 560, 110
        bx = (SCREEN_WIDTH - box_w) // 2
        by = 172
        pygame.draw.rect(surf, (18, 25, 42), (bx, by, box_w, box_h), border_radius=10)
        pygame.draw.rect(surf, COLOR_HUD_BORDER, (bx, by, box_w, box_h), 2, border_radius=10)

        lbl = self.font_small.render("SELECT STARTING LEVEL  (LEFT / RIGHT ARROWS)", True, COLOR_TEXT_DIM)
        lvl_txt = self.font_large.render(f"<  {lvl.number}. {lvl.name}  >", True, COLOR_TEXT)
        desc = self.font_tiny.render(lvl.subtitle, True, COLOR_GOLD_HIGHLIGHT)
        surf.blit(lbl, ((SCREEN_WIDTH - lbl.get_width()) // 2, by + 14))
        surf.blit(lvl_txt, ((SCREEN_WIDTH - lvl_txt.get_width()) // 2, by + 40))
        surf.blit(desc, ((SCREEN_WIDTH - desc.get_width()) // 2, by + 80))

        # Controls card
        ctrl_w, ctrl_h = 560, 125
        cx = (SCREEN_WIDTH - ctrl_w) // 2
        cy = 302
        pygame.draw.rect(surf, (16, 22, 36), (cx, cy, ctrl_w, ctrl_h), border_radius=10)
        pygame.draw.rect(surf, (38, 50, 74), (cx, cy, ctrl_w, ctrl_h), 1, border_radius=10)

        lines = [
            ("MOVE / CLIMB", "Arrow Keys  or  W A S D"),
            ("DIG LEFT / RIGHT", "Z / X   or   Q / E   or   J / K"),
            ("RETRY / PAUSE / MUTE", "R  /  P or Esc  /  M"),
        ]
        for idx, (k_lbl, v_lbl) in enumerate(lines):
            ly = cy + 18 + idx * 34
            ks = self.font_small.render(k_lbl, True, COLOR_TEXT_DIM)
            vs = self.font_small.render(v_lbl, True, COLOR_TEXT)
            surf.blit(ks, (cx + 28, ly))
            surf.blit(vs, (cx + ctrl_w - vs.get_width() - 28, ly))

        # Blinking start prompt
        if int(elapsed * 2.2) % 2 == 0:
            start = self.font_med.render("PRESS ENTER OR SPACE TO START", True, COLOR_SUCCESS)
            surf.blit(start, ((SCREEN_WIDTH - start.get_width()) // 2, 448))

    def render_center_overlay(
        self,
        surf: pygame.Surface,
        heading: str,
        subheading: str,
        hint: str,
        accent_color: tuple[int, int, int] = COLOR_ACCENT,
    ) -> None:
        """Render translucent modal overlay centered over the playfield."""
        dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((6, 10, 18, 175))
        surf.blit(dim, (0, 0))

        box_w, box_h = 580, 190
        bx = (SCREEN_WIDTH - box_w) // 2
        by = (SCREEN_HEIGHT - box_h) // 2
        pygame.draw.rect(surf, (16, 22, 38), (bx, by, box_w, box_h), border_radius=12)
        pygame.draw.rect(surf, accent_color, (bx, by, box_w, box_h), 2, border_radius=12)

        h_s = self.font_large.render(heading, True, accent_color)
        s_s = self.font_small.render(subheading, True, COLOR_TEXT)
        t_s = self.font_small.render(hint, True, COLOR_TEXT_DIM)

        surf.blit(h_s, ((SCREEN_WIDTH - h_s.get_width()) // 2, by + 34))
        surf.blit(s_s, ((SCREEN_WIDTH - s_s.get_width()) // 2, by + 88))
        surf.blit(t_s, ((SCREEN_WIDTH - t_s.get_width()) // 2, by + 136))
