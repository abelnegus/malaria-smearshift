#!/usr/bin/env python3
"""Compare two images side by side and print how different they are.

Usage:  python view_pair.py "<image A>" "<image B>" "<output.jpg>"

Both images are opened WITHOUT applying the EXIF rotation flag (same as the audit script), shrunk to the
same size, and written as: A | B | difference (brighter = more different).
Prints the mean absolute pixel difference (0 = identical, 255 = opposite):
  below about 4   -> the same photograph (maybe saved in a different format)
  above about 12  -> different photographs that merely look alike
"""
import sys
from PIL import Image, ImageChops, ImageStat

Image.MAX_IMAGE_PIXELS = None


def load(p):
    with Image.open(p) as im:
        return im.convert("RGB").resize((800, 600))


if len(sys.argv) != 4:
    sys.exit(__doc__)
a, b = load(sys.argv[1]), load(sys.argv[2])
d = ImageChops.difference(a, b)
mean = sum(ImageStat.Stat(d).mean) / 3
boost = d.point(lambda v: min(255, v * 4))
sheet = Image.new("RGB", (2400, 600))
for i, im in enumerate((a, b, boost)):
    sheet.paste(im, (i * 800, 0))
sheet.save(sys.argv[3], quality=88)
print(f"mean absolute difference: {mean:.2f} (of 255)")
print(f"saved {sys.argv[3]}")
