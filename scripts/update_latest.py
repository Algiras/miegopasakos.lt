"""Put the 4 newest full episodes (not Shorts) from the YouTube feed into index.html and en/index.html."""
import html, io, re, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCyHvsOlNR3E3FCze5umlDrg"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
root = Path(__file__).resolve().parent.parent

feed = ET.fromstring(urllib.request.urlopen(FEED, timeout=30).read())
eps = []
for e in feed.findall("a:entry", NS):
    vid, title = e.find("yt:videoId", NS).text, e.find("a:title", NS).text
    # skip Shorts and compilations (their titles carry a length, and the site shows no durations)
    if "#short" in title.lower() or re.search(r"\d+\s*(min|val)", title, re.I):
        continue
    eps.append((vid, re.split(r"\s+[|✨]", title)[0].strip()))
eps = eps[:4]
if len(eps) < 4:
    raise SystemExit("feed has fewer than 4 episodes; leaving page as is")

for vid, _ in eps:
    poster = root / "img" / f"v_{vid}.jpg"
    if not poster.exists():
        # 1280x720 thumbnail; drop the top strip that carries the "MIEGO PASAKOS • N MIN" badge, keep 16:9
        im = Image.open(io.BytesIO(urllib.request.urlopen(f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg", timeout=30).read())).convert("RGB")
        w, h = im.size
        top = int(h * 0.15)
        cw = int((h - top) * 16 / 9)
        left = 0  # keep the left edge: the painted title starts there
        im.crop((left, top, left + cw, h)).resize((640, 360), Image.LANCZOS).save(poster, quality=85)

rows = "".join(f'        <div class="video reveal" data-id="{v}"><p>{html.escape(t)}</p></div>\n' for v, t in eps)
for page in (root / "index.html", root / "en" / "index.html"):
    s = page.read_text()
    s = re.sub(r"(<!-- latest:start[^>]*-->\n).*?(\s*<!-- latest:end -->)", lambda m: m.group(1) + rows.rstrip("\n") + m.group(2), s, flags=re.S)
    page.write_text(s)
