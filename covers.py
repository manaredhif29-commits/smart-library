"""Colors and generated cover pictures for books (no internet needed).

    color_for(category)              -> (strong "#rrggbb", soft "#rrggbb")
    make_cover(title, author, category, size=(150, 210)) -> PIL.Image
    cover_photo(title, author, category)                 -> ImageTk.PhotoImage (cached)
"""
import hashlib
import textwrap

from PIL import Image, ImageDraw, ImageFont

# category -> (strong color for the cover, soft color for table rows)
CATEGORY_COLORS = {
    "scifi": ("#1565C0", "#E3F2FD"),
    "history": ("#8D6E63", "#EFEBE9"),
    "romance": ("#C2185B", "#FCE4EC"),
    "mystery": ("#4527A0", "#EDE7F6"),
    "fantasy": ("#2E7D32", "#E8F5E9"),
    "programming": ("#00838F", "#E0F7FA"),
    "fiction": ("#EF6C00", "#FFF3E0"),
}
_FALLBACKS = [("#5D4037", "#EFEBE9"), ("#37474F", "#ECEFF1"),
              ("#AD1457", "#FCE4EC"), ("#558B2F", "#F1F8E9")]


def color_for(category: str):
    """Fixed colors for known categories; a stable color for any other one."""
    key = (category or "").strip().lower()
    if key in CATEGORY_COLORS:
        return CATEGORY_COLORS[key]
    idx = int(hashlib.md5(key.encode()).hexdigest(), 16) % len(_FALLBACKS)
    return _FALLBACKS[idx]


def _font(size, bold=False):
    names = (["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold
             else ["arial.ttf", "DejaVuSans.ttf"])
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)
    except TypeError:                      # very old Pillow
        return ImageFont.load_default()


def make_cover(title, author, category, size=(150, 210)) -> Image.Image:
    w, h = size
    strong, _ = color_for(category)
    img = Image.new("RGB", size, strong)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 10, h], fill=_darker(strong))   # spine
    d.rectangle([6, 6, w - 7, h - 7], outline="#FFFFFF", width=1)                # frame

    tf, af, cf = _font(int(h * 0.09), True), _font(int(h * 0.065)), _font(int(h * 0.055), True)
    y = int(h * 0.10)
    for line in textwrap.wrap(str(title), width=max(8, int(w / 13)))[:5]:
        d.text((w / 2 + 4, y), line, font=tf, fill="white", anchor="ma")
        y += int(h * 0.105)
    d.line([w * 0.3, h * 0.70, w * 0.75, h * 0.70], fill="white", width=1)
    for i, line in enumerate(textwrap.wrap(str(author), width=16)[:2]):
        d.text((w / 2 + 4, h * 0.73 + i * h * 0.075), line, font=af, fill="#F5F5F5", anchor="ma")
    d.text((w / 2 + 4, h * 0.92), str(category).upper(), font=cf, fill="#FFFFFFCC", anchor="ms")
    return img


def _darker(hex_color, factor=0.7):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * factor), int(g * factor), int(b * factor))


_cache = {}


def cover_photo(title, author, category, size=(150, 210)):
    """Tkinter-ready image; keep the returned object referenced while it is shown."""
    from PIL import ImageTk
    key = (title, author, category, size)
    if key not in _cache:
        _cache[key] = ImageTk.PhotoImage(make_cover(title, author, category, size))
    return _cache[key]
