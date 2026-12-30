"""Makes the photo of the opening black and white (data/photo.jpg). Nothing else is touched.

    pip install opencv-python-headless
    python tools/photo.py photo.jpg

A square photo works best, and the larger the better: about 1200 pixels keeps it sharp on every screen.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

SIZE = 1000
grey = cv2.cvtColor(cv2.imread(sys.argv[1]), cv2.COLOR_BGR2GRAY)
grey = cv2.resize(grey, (SIZE, SIZE), interpolation=cv2.INTER_LANCZOS4 if grey.shape[0] < SIZE else cv2.INTER_AREA).astype(np.float32) / 255
v = np.clip((grey - .04) / .92, 0, 1)
v = v * .55 + (v * v * (3 - 2 * v)) * .45  # a little more contrast, like black and white film
out = Path(__file__).resolve().parent.parent / "data" / "photo.jpg"
cv2.imwrite(str(out), (np.clip(v, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 84])
print("photo", out.stat().st_size // 1024, "KB")
