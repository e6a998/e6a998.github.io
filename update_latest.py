# 版 20261225-4: 最新の音楽作品・非音楽作品をYouTube RSSと年表の❄行から取得してindex.htmlを更新する
import csv, html, io, re, urllib.request, xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
MUSIC_CH = ["UCVQERweC0G4HLhR30GgQKtA", "UC_cFMXV9ROE1Vngy2OIEJPg"]  # 全て彩の所為です。/ 六花
NON_MUSIC_CH = ["UCbHU7tuiDtEfIKMUxS1wz_g"]  # 橘 / 模倣月報
OWN_AUTHORS = {"橘", "橘 / 模倣月報", "六花", "全て彩の所為です。"}
MUSIC_CATS = {"曲", "アレンジ", "メドレー"}
NON_MUSIC_CATS = {"企画", "総集編"}
NENPYO_SID = "1kkVYxRtlby7KuCcAO4ATT_4ruHUoIYZRN2bDoew8T9w"
NENPYO_GIDS = {2025: 1309922952, 2026: 922117181, 2027: 795135545}

def rss_latest(channel_ids):
    best = None
    for cid in channel_ids:
        url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
        root = ET.fromstring(urllib.request.urlopen(url, timeout=30).read())
        channel = root.findtext("a:author/a:name", "", NS)
        for e in root.findall("a:entry", NS):
            item = {"title": e.findtext("a:title", "", NS),
                    "date": e.findtext("a:published", "", NS)[:10],
                    "vid": e.findtext("yt:videoId", "", NS),
                    "channel": channel}
            if best is None or item["date"] > best["date"]:
                best = item
    return best

def exact_datetime(vid):
    """動画ページから正確な公開日時（JST）を取る。取れなければNone。"""
    try:
        req = urllib.request.Request(
            f"https://www.youtube.com/watch?v={vid}",
            headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
        m = re.search(r'"publishDate":"([^"]+)"', page)
        if m:
            dt = datetime.fromisoformat(m.group(1))
            return dt.astimezone(timezone(timedelta(hours=9)))
    except Exception:
        pass
    return None

def nenpyo_latest(cats):
    """年表のバッジ欄に❄が付いた合作行（自分の名義以外）の最新。
    日付空欄は直前の日付行で近似し、上位候補は動画ページの公開日時で確定する。"""
    candidates = []
    today = date.today()
    for year in (today.year - 1, today.year, today.year + 1):
        gid = NENPYO_GIDS.get(year)
        if gid is None:
            continue
        url = (f"https://docs.google.com/spreadsheets/d/{NENPYO_SID}"
               f"/export?format=csv&gid={gid}")
        try:
            text = urllib.request.urlopen(url, timeout=60).read().decode("utf-8")
        except Exception:
            continue
        last_date = f"{year}-01-01"
        for row in csv.reader(io.StringIO(text)):
            row = row + [""] * 9
            m = re.match(r"(\d{1,2})/(\d{1,2})$", row[0].strip())
            if m:
                last_date = f"{year}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
            title, author, badge, cat, link = row[2], row[3], row[4], row[5], row[8]
            if "❄" not in badge or cat not in cats:
                continue
            if author.strip() in OWN_AUTHORS:
                continue
            vm = re.search(r"(?:v=|youtu\.be/|/live/|/shorts/)([\w-]{11})", link)
            if not vm or last_date > today.isoformat():
                continue
            candidates.append({"title": title.strip(), "date": last_date,
                               "vid": vm.group(1), "channel": author.strip()})
    if not candidates:
        return None
    candidates.sort(key=lambda x: x["date"])
    best = None
    for item in candidates[-8:]:
        dt = exact_datetime(item["vid"])
        if dt:
            item["date"] = dt.date().isoformat()
            item["dt"] = dt.isoformat()
        if best is None or item.get("dt", item["date"]) >= best.get("dt", best["date"]):
            best = item
    return best

def pick(rss, nenpyo):
    if rss and "dt" not in rss:
        dt = exact_datetime(rss["vid"])
        if dt:
            rss["dt"] = dt.isoformat()
    if nenpyo and (rss is None or nenpyo.get("dt", nenpyo["date"]) > rss.get("dt", rss["date"])):
        return nenpyo
    return rss

def card(label, item):
    t, d, v, c = (html.escape(item[k]) for k in ("title", "date", "vid", "channel"))
    return (f'    <div class="latest-card">\n'
            f'      <button class="latest-play" type="button" data-vid="{v}" aria-label="{t}を再生">'
            f'<img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="" loading="lazy">'
            f'<span class="latest-play-icon" aria-hidden="true">▶</span></button>\n'
            f'      <span class="latest-label">{label}</span>\n'
            f'      <a class="latest-title" href="https://www.youtube.com/watch?v={v}">{t}</a>\n'
            f'      <span class="latest-meta">{c} ・ {d}</span>\n'
            f'    </div>')

music = pick(rss_latest(MUSIC_CH), nenpyo_latest(MUSIC_CATS))
non_music = pick(rss_latest(NON_MUSIC_CH), nenpyo_latest(NON_MUSIC_CATS))
section = ("  <h2>最新</h2>\n  <div class=\"latest\">\n"
           + card("音楽作品", music) + "\n"
           + card("非音楽作品", non_music) + "\n  </div>")

p = Path(__file__).with_name("index.html")
s = p.read_text(encoding="utf-8")
s2 = re.sub(r"  <!-- latest:start -->.*?  <!-- latest:end -->",
            "  <!-- latest:start -->\n" + section + "\n  <!-- latest:end -->",
            s, flags=re.S)
if s2 != s:
    p.write_text(s2, encoding="utf-8")
    print("updated", music["title"], "/", non_music["title"])
else:
    print("unchanged", music["title"], "/", non_music["title"])
