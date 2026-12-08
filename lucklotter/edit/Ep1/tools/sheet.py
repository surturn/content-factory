import sys, glob, os
STEP = float(os.environ.get("STEP", "0.5"))
from PIL import Image, ImageDraw, ImageFont
f = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 26)
for s in sys.argv[1:]:
    files = sorted(glob.glob(f"frames/raw/{s}_*.png"))
    W, H = 640, 360; cols = 4; rows = (len(files)+cols-1)//cols
    sheet = Image.new("RGB", (W*cols, H*rows), "black")
    for i, p in enumerate(files):
        im = Image.open(p).resize((W, H)); d = ImageDraw.Draw(im)
        for x in range(0, 1281, 100):
            xx = x/2; d.line([(xx, H-18), (xx, H)], fill="yellow", width=1); d.text((xx+2, H-44), str(x), fill="yellow", font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14))
        d.text((8, 4), f"{i*STEP:.2f}s", fill="yellow", font=f)
        sheet.paste(im, ((i % cols)*W, (i//cols)*H))
    sheet.save(f"frames/{s}_sheet.jpg", quality=85)
