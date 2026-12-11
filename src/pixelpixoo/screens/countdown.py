"""Countdown-to-date screens."""

from __future__ import annotations

from datetime import datetime

from PIL import Image

from pixelpixoo.config import CountdownTarget
from pixelpixoo.renderer import (
    WHITE,
    begin_screen,
    draw_centered,
    draw_hero,
    draw_text,
    text_width,
)
from pixelpixoo.screens.base import BaseScreen
from pixelpixoo.theme import Theme, theme_for
from pixelpixoo.timeutil import (
    format_remaining_pair,
    parse_iso_datetime,
    remaining_seconds,
    urgency_color,
)


class CountdownScreen(BaseScreen):
    name = "countdown"
    error_label = "CD"

    def __init__(
        self,
        target: CountdownTarget,
        theme: Theme | None = None,
        *,
        now: datetime | None = None,
    ) -> None:
        super().__init__(need_client=False)
        self.target = target
        self.theme = theme or theme_for("normal")
        self.name = f"countdown:{target.label}"
        self._now = now

    def _render(self) -> Image.Image:
        target = parse_iso_datetime(self.target.at)
        remaining = remaining_seconds(target, now=self._now)
        primary, secondary = format_remaining_pair(remaining)
        accent = urgency_color(remaining, use_week_band=True)

        t = self.theme
        img, y = begin_screen(t, self.target.label.upper(), accent)
        draw_centered(
            img, "UNTIL", y, WHITE, tiny=t.use_tiny_font, spacing=t.spacing
        )
        y += t.body_h + t.line_gap
        draw_hero(img, primary, y, accent, t)
        draw_text(
            img,
            secondary,
            2,
            54,
            WHITE,
            tiny=t.use_tiny_font,
            spacing=t.spacing,
        )
        local_label = (
            target.astimezone(self._now.tzinfo).strftime("%m/%d")
            if self._now is not None and self._now.tzinfo is not None
            else target.astimezone().strftime("%m/%d")
        )
        draw_text(
            img,
            local_label,
            64 - text_width(local_label, tiny=t.use_tiny_font, spacing=t.spacing) - 2,
            54,
            WHITE,
            tiny=t.use_tiny_font,
            spacing=t.spacing,
        )
        return img
