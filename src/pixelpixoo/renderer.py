"""64×64 canvas helpers and a compact 5×7 bitmap font."""

from __future__ import annotations

from PIL import Image, ImageDraw

SIZE = 64

Color = tuple[int, int, int]

BLACK: Color = (0, 0, 0)
WHITE: Color = (255, 255, 255)
DIM: Color = (120, 120, 120)
RED: Color = (220, 60, 60)
ORANGE: Color = (255, 140, 40)
YELLOW: Color = (255, 210, 60)
GREEN: Color = (60, 200, 100)
CYAN: Color = (60, 200, 220)
BLUE: Color = (60, 120, 255)
PURPLE: Color = (180, 80, 220)
GRAY: Color = (90, 90, 90)


def parse_hex_color(value: object) -> str:
    """Normalize to lowercase #rrggbb, or '' if empty/invalid."""
    text = str(value or "").strip()
    if not text:
        return ""
    if text.startswith("#"):
        text = text[1:]
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    if len(text) != 6:
        return ""
    try:
        int(text, 16)
    except ValueError:
        return ""
    return f"#{text.lower()}"


def hex_to_rgb(value: str) -> Color | None:
    """Parse #rrggbb (or rrggbb) into an RGB tuple."""
    normalized = parse_hex_color(value)
    if not normalized:
        return None
    raw = normalized[1:]
    return (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))

# 5×7 glyphs keyed by character. Each row is 5 bits left-aligned in a string of '#' / '.'.
_FONT_5X7: dict[str, tuple[str, ...]] = {
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    ":": (".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", "..#..", "..#.."),
    ",": (".....", ".....", ".....", ".....", ".....", "..#..", ".#..."),
    "/": ("....#", "...#.", "..#..", ".#...", "#....", ".....", "....."),
    "%": ("#...#", "...#.", "..#..", ".#...", "#...#", ".....", "....."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", ".....", "..#..", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", ".....", "..#..", "..#.."),
    "°": (".##..", ".#.#.", ".##..", ".....", ".....", ".....", "....."),
    "→": (".....", "...#.", ".#.#.", "#####", ".#.#.", "...#.", "....."),
}


def new_canvas(bg: Color = BLACK) -> Image.Image:
    return Image.new("RGB", (SIZE, SIZE), bg)


# 3×5 glyphs for dense / tiny layouts
_FONT_3X5: dict[str, tuple[str, ...]] = {
    " ": ("...", "...", "...", "...", "..."),
    "0": (".#.", "#.#", "#.#", "#.#", ".#."),
    "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("##.", "..#", ".#.", "#..", "###"),
    "3": ("##.", "..#", ".#.", "..#", "##."),
    "4": ("#.#", "#.#", "###", "..#", "..#"),
    "5": ("###", "#..", "##.", "..#", "##."),
    "6": (".##", "#..", "##.", "#.#", ".#."),
    "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": (".#.", "#.#", ".#.", "#.#", ".#."),
    "9": (".#.", "#.#", ".##", "..#", "##."),
    "A": (".#.", "#.#", "###", "#.#", "#.#"),
    "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": (".##", "#..", "#..", "#..", ".##"),
    "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"),
    "F": ("###", "#..", "##.", "#..", "#.."),
    "G": (".##", "#..", "#.#", "#.#", ".##"),
    "H": ("#.#", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"),
    "J": ("..#", "..#", "..#", "#.#", ".#."),
    "K": ("#.#", "#.#", "##.", "#.#", "#.#"),
    "L": ("#..", "#..", "#..", "#..", "###"),
    # M stays 3-wide; N is 4-wide so the diagonal + both stems stay readable
    "M": ("#.#", "###", "#.#", "#.#", "#.#"),
    "N": ("#..#", "##.#", "#.#.", "#.##", "#..#"),
    "O": (".#.", "#.#", "#.#", "#.#", ".#."),
    "P": ("##.", "#.#", "##.", "#..", "#.."),
    "Q": (".#.", "#.#", "#.#", ".#.", "..#"),
    "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "S": (".##", "#..", ".#.", "..#", "##."),
    "T": ("###", ".#.", ".#.", ".#.", ".#."),
    "U": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "V": ("#.#", "#.#", "#.#", ".#.", ".#."),
    "W": ("#.#", "#.#", "#.#", "###", "#.#"),
    "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
    "Y": ("#.#", "#.#", ".#.", ".#.", ".#."),
    "Z": ("###", "..#", ".#.", "#..", "###"),
    "-": ("...", "...", "###", "...", "..."),
    "+": ("...", ".#.", "###", ".#.", "..."),
    ":": ("...", ".#.", "...", ".#.", "..."),
    ".": ("...", "...", "...", "...", ".#."),
    ",": ("...", "...", "...", ".#.", "#.."),
    "/": ("..#", "..#", ".#.", "#..", "#.."),
    "%": ("#.#", "..#", ".#.", "#..", "#.#"),
    "'": (".#.", ".#.", "...", "...", "..."),
    "!": (".#.", ".#.", ".#.", "...", ".#."),
    "?": ("##.", "..#", ".#.", "...", ".#."),
    "°": ("##.", "#.#", "##.", "...", "..."),
    "→": ("...", "#.#", "###", "#.#", "..."),
}


def _glyph_cols(pattern: tuple[str, ...], *, tiny: bool) -> int:
    if pattern and pattern[0]:
        return len(pattern[0])
    return 3 if tiny else 5


def draw_text(
    img: Image.Image,
    text: str,
    x: int,
    y: int,
    color: Color = WHITE,
    *,
    scale: int = 1,
    spacing: int = 1,
    tiny: bool = False,
) -> int:
    """Draw text. Returns width consumed in pixels."""
    draw = ImageDraw.Draw(img)
    cursor = x
    font = _FONT_3X5 if tiny else _FONT_5X7
    for ch in text.upper():
        pattern = font.get(ch) or font.get("?") or _FONT_5X7["?"]
        for row, bits in enumerate(pattern):
            for col, bit in enumerate(bits):
                if bit != "#":
                    continue
                px = cursor + col * scale
                py = y + row * scale
                if scale == 1:
                    if 0 <= px < SIZE and 0 <= py < SIZE:
                        draw.point((px, py), fill=color)
                else:
                    draw.rectangle(
                        [px, py, px + scale - 1, py + scale - 1],
                        fill=color,
                    )
        cursor += _glyph_cols(pattern, tiny=tiny) * scale + spacing
    return cursor - x - spacing if text else 0


def text_width(
    text: str, scale: int = 1, spacing: int = 1, *, tiny: bool = False
) -> int:
    if not text:
        return 0
    font = _FONT_3X5 if tiny else _FONT_5X7
    total = 0
    for i, ch in enumerate(text.upper()):
        pattern = font.get(ch) or font.get("?") or _FONT_5X7["?"]
        total += _glyph_cols(pattern, tiny=tiny) * scale
        if i < len(text) - 1:
            total += spacing
    return total


def draw_centered(
    img: Image.Image,
    text: str,
    y: int,
    color: Color = WHITE,
    *,
    scale: int = 1,
    tiny: bool = False,
    spacing: int = 1,
) -> None:
    w = text_width(text, scale=scale, spacing=spacing, tiny=tiny)
    x = max(0, (SIZE - w) // 2)
    draw_text(img, text, x, y, color, scale=scale, spacing=spacing, tiny=tiny)


def draw_label_bar(
    img: Image.Image,
    label: str,
    color: Color = CYAN,
    *,
    height: int = 9,
    tiny: bool = False,
) -> None:
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, SIZE - 1, max(6, height) - 1], fill=(20, 20, 28))
    y = 1 if height <= 8 else 2
    spacing = 0 if tiny else 1
    text = label.upper().strip()
    while text and text_width(text, tiny=tiny, spacing=spacing) > SIZE - 4:
        text = text[:-1]
    if text:
        draw_text(img, text, 2, y, color, tiny=tiny, spacing=spacing)


def begin_screen(
    theme: object,
    label: str,
    accent: Color = CYAN,
    *,
    bg: Color = BLACK,
) -> tuple[Image.Image, int]:
    """Create a 64×64 canvas with a label bar; return ``(img, body_y)``.

    ``theme`` is a :class:`~pixelpixoo.theme.Theme`-like object with
    ``header_h`` and ``use_tiny_font``.
    """
    header_h = int(getattr(theme, "header_h", 9))
    tiny = bool(getattr(theme, "use_tiny_font", False))
    img = new_canvas(bg)
    draw_label_bar(img, label, accent, height=header_h, tiny=tiny)
    return img, header_h + 2


def draw_hero(
    img: Image.Image,
    text: str,
    y: int,
    color: Color,
    theme: object,
    *,
    max_width: int = 60,
) -> int:
    """Draw scaled centered hero text; return the next y cursor."""
    prefer = int(getattr(theme, "hero", 2))
    tiny = bool(getattr(theme, "use_tiny_font", False))
    spacing = int(getattr(theme, "spacing", 1))
    line_gap = int(getattr(theme, "line_gap", 1))
    scale = fit_scale(text, max_width, prefer=prefer, tiny=tiny)
    draw_centered(
        img, text, y, color, scale=scale, tiny=tiny, spacing=spacing
    )
    glyph_h = 5 if tiny else 7
    return y + glyph_h * scale + line_gap


def fill_rect(
    img: Image.Image, x: int, y: int, w: int, h: int, color: Color
) -> None:
    ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill=color)


def set_pixel(img: Image.Image, x: int, y: int, color: Color) -> None:
    if 0 <= x < SIZE and 0 <= y < SIZE:
        img.putpixel((x, y), color)


def error_frame(message: str = "ERR") -> Image.Image:
    img = new_canvas()
    draw_label_bar(img, "ERROR", RED)
    draw_centered(img, message[:10], 28, RED)
    return img


def fit_scale(text: str, max_width: int, *, prefer: int = 2, tiny: bool = False) -> int:
    for scale in range(prefer, 0, -1):
        if text_width(text, scale=scale, tiny=tiny) <= max_width:
            return scale
    return 1
