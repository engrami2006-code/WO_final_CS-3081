"""Makes QR code PNGs for the poster:  python tools/make_qr.py <github-url> <video-url>

Needs `pip install segno` (not part of requirements.txt because the project itself does not use it).
Writes tools/qr_github.png and tools/qr_video.png. Insert them in the two QR boxes of the poster.
"""

import sys

import segno

if len(sys.argv) != 3:
    sys.exit(__doc__)
for name, url in (("github", sys.argv[1]), ("video", sys.argv[2])):
    segno.make(url, error="m").save(f"tools/qr_{name}.png", scale=20, border=2)
    print("wrote", f"tools/qr_{name}.png", "for", url)
