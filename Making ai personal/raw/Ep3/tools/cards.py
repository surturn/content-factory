"""Dark 1080x1920 placeholder cards: one per voiceover line, showing the line's
graphic note from EP3-scripts-and-clip-map.md. Text sits between 14% and 46% of
the height, so it never meets the top edge or the caption band (55-66%) and
stays out of the bottom third."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BG = (14, 15, 19)
FONT_BOLD = r"C:\Windows\Fonts\ariblk.ttf"
FONT_REG = r"C:\Windows\Fonts\segoeuib.ttf"


def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def make_card(path, tag, note, footer="Placeholder: needs OpenFilm or Blender graphic"):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # thin frame so the card reads as a placeholder, inside the safe area
    d.rounded_rectangle((90, 250, W - 90, 900), radius=28, outline=(70, 74, 86), width=3)
    f_tag = ImageFont.truetype(FONT_REG, 38)
    d.text((W // 2, 315), tag.upper(), font=f_tag, fill=(150, 156, 170), anchor="mm")
    size = 86
    while True:
        f_note = ImageFont.truetype(FONT_BOLD, size)
        lines = wrap(d, note.upper(), f_note, W - 260)
        lh = int(size * 1.18)
        if len(lines) * lh <= 420 or size <= 46:
            break
        size -= 6
    y = 575 - (len(lines) * lh) // 2 + lh // 2
    for ln in lines:
        d.text((W // 2, y), ln, font=f_note, fill=(255, 255, 255), anchor="mm")
        y += lh
    f_foot = ImageFont.truetype(FONT_REG, 32)
    d.text((W // 2, 845), footer, font=f_foot, fill=(120, 126, 140), anchor="mm")
    im.save(path)


if __name__ == "__main__":
    make_card("test_card.png", "Part 1 · VO line 3", "chip stack builds")
