import os
import sys
import io
import requests
from PIL import Image

def download_panorama(panoid, zoom=3, output_path="static/challenge.jpg"):
    # zoom 3 has 8 columns (x=0..7) and 4 rows (y=0..3)
    cols = 2 ** zoom
    rows = 2 ** (zoom - 1)
    tile_width = 512
    tile_height = 512

    pano_width = cols * tile_width
    pano_height = rows * tile_height
    print(f"Downloading panorama {panoid} at zoom {zoom} ({cols}x{rows} tiles = {pano_width}x{pano_height})...")

    panorama = Image.new("RGB", (pano_width, pano_height))
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})

    success_count = 0
    total_tiles = cols * rows

    for y in range(rows):
        for x in range(cols):
            url = f"https://streetviewpixels-pa.clients6.google.com/v1/tile?cb_client=maps_sv.tactile&panoid={panoid}&x={x}&y={y}&zoom={zoom}"
            resp = session.get(url, timeout=10)
            if resp.status_code == 200:
                try:
                    tile = Image.open(io.BytesIO(resp.content))
                    panorama.paste(tile, (x * tile_width, y * tile_height))
                    success_count += 1
                except Exception as e:
                    print(f"Error opening tile ({x}, {y}): {e}")
            else:
                print(f"Failed tile ({x}, {y}): HTTP {resp.status_code}")

    print(f"Downloaded {success_count}/{total_tiles} tiles.")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    panorama.save(output_path, "JPEG", quality=90)
    print(f"Saved panorama to {output_path}")

if __name__ == "__main__":
    panoid = sys.argv[1] if len(sys.argv) > 1 else "vrBFSnXJeqHmV1-A-TCSGA"
    out = sys.argv[2] if len(sys.argv) > 2 else "static/challenge.jpg"
    download_panorama(panoid, zoom=3, output_path=out)
