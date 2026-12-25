# 版 20261225-1: 最新の音楽作品・非音楽作品をYouTube RSSから取得してindex.htmlを更新する
import re, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
MUSIC = ["UCVQERweC0G4HLhR30GgQKtA", "UC_cFMXV9ROE1Vngy2OIEJPg"]  # 全て彩の所為です。/ 六花
NON_MUSIC = ["UCbHU7tuiDtEfIKMUxS1wz_g"]  # 橘 / 模倣月報

def latest(channel_ids):
    best = None
    for cid in channel_ids:
        url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
        root = ET.fromstring(urllib.request.urlopen(url, timeout=30).read())
        channel = root.findtext("a:author/a:name", "", NS)
        for e in root.findall("a:entry", NS):
            item = {
                "title": e.findtext("a:title", "", NS),
                "date": e.findtext("a:published", "", NS)[:10],
                "vid": e.findtext("yt:videoId", "", NS),
                "channel": channel,
            }
            if best is None or item["date"] > best["date"]:
                best = item
    return best

def card(label, item):
    import html
    t, d, v, c = (html.escape(item[k]) for k in ("title", "date", "vid", "channel"))
    return (f'    <a class="latest-card" href="https://www.youtube.com/watch?v={v}">\n'
            f'      <img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="" loading="lazy">\n'
            f'      <span class="latest-label">{label}</span>\n'
            f'      <span class="latest-title">{t}</span>\n'
            f'      <span class="latest-meta">{c} ・ {d}</span>\n'
            f'    </a>')

section = ("  <h2>最新</h2>\n  <div class=\"latest\">\n"
           + card("音楽作品", latest(MUSIC)) + "\n"
           + card("非音楽作品", latest(NON_MUSIC)) + "\n  </div>")

p = Path(__file__).with_name("index.html")
s = p.read_text(encoding="utf-8")
s2 = re.sub(r"  <!-- latest:start -->.*?  <!-- latest:end -->",
            "  <!-- latest:start -->\n" + section + "\n  <!-- latest:end -->",
            s, flags=re.S)
if s2 != s:
    p.write_text(s2, encoding="utf-8")
    print("updated")
else:
    print("unchanged")
