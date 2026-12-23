import os
import time
import feedparser
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()

DESK_FEEDS = {
    "CRUDE": [
        "https://oilprice.com/rss/main",
        "https://investinglive.com/feed/news",
        "https://www.eia.gov/rss/todayinenergy.xml",
        "https://www.eia.gov/petroleum/weekly/includes/week_in_petroleum_rss.xml",
    ],
    "USDJPY": [
        "https://investinglive.com/feed/centralbank",
        "https://investinglive.com/feed/forexorders",
        "https://www.investing.com/rss/news_1.rss",
        "https://www.boj.or.jp/en/rss/whatsnew.xml",
        "https://www.federalreserve.gov/feeds/press_all.xml",
    ],
    "CRYPTO": [
        "https://investinglive.com/feed/cryptocurrency",
        "https://feeds.feedburner.com/CoinDesk",
        "https://cointelegraph.com/rss",
        "https://www.sec.gov/news/pressreleases.rss",
        "https://news.bitcoin.com/feed/",
    ],
}

KEYWORDS = {
    "CRUDE": [
        "crude", "oil", "opec", "brent", "wti", "inventory", "inventories",
        "petroleum", "refinery", "sanction", "strait of hormuz", "supply", "output",
        # Geopolitical / War Catalysts
        "iran", "iraq", "hormuz", "tanker", "blockade", "houthi",
        "missile", "strike", "war", "basra", "israel", "middle east",
    ],
    "USDJPY": [
        "boj", "ueda", "fed", "fomc", "rate", "yield", "treasury", "jgb",
        "intervention", "yen", "dollar", "cpi", "pce", "payroll", "inflation",
    ],
    "CRYPTO": [
        "bitcoin", "btc", "etf", "sec", "exploit", "hack", "quantum",
        "liquidation", "stablecoin", "regulation", "custody", "tariff",
    ],
}

BADGES = {
    "CRUDE": "🛢️ [CRUDE]",
    "USDJPY": "💴 [USD/JPY]",
    "CRYPTO": "₿ [CRYPTO]",
}

SEEN_FILE = "seen.txt"
HEADERS = {"User-Agent": "Mozilla/5.0 (MarketNewsBot/1.0)"}

seen_list = []
if os.path.exists(SEEN_FILE):
    with open(SEEN_FILE, "r", encoding="utf-8") as f:
        seen_list = [line.strip() for line in f if line.strip()]
seen_links = set(seen_list)

def send_telegram(text: str, retries: int = 3) -> bool:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                url,
                data={"chat_id": CHAT_ID, "text": text},
                timeout=15,
            )
            print("TG:", resp.status_code, resp.text[:200])
            if resp.status_code == 200:
                return True
        except requests.RequestException as exc:
            print(f"TG retry {attempt}/{retries} failed: {exc}")
        time.sleep(2 * attempt)
    return False

matched = 0
sent = 0
checked = 0

try:
    for desk, feeds in DESK_FEEDS.items():
        kws = KEYWORDS[desk]
        badge = BADGES[desk]
        for feed_url in feeds:
            try:
                r = requests.get(feed_url, headers=HEADERS, timeout=15)
                feed = feedparser.parse(r.content)
                entries = feed.entries[:10]
                print(f"[{desk}] {feed_url} -> HTTP {r.status_code}, entries={len(entries)}")
            except Exception as exc:
                print(f"[{desk}] {feed_url} -> ERROR {exc}")
                continue

            for entry in entries:
                link = (entry.get("link") or "").strip()
                title = (entry.get("title") or "").strip()
                if not link:
                    continue
                checked += 1
                key = f"{desk}|{link}"
                if key in seen_links:
                    continue

                text_check = f"{title} {entry.get('summary', '')}".lower()
                if any(kw in text_check for kw in kws):
                    matched += 1
                    ok = send_telegram(f"{badge} {title}\n{link}")
                    if ok:
                        sent += 1
                        seen_links.add(key)
                        seen_list.append(key)
                        time.sleep(0.5)
                else:
                    seen_links.add(key)
                    seen_list.append(key)
finally:
    print(f"Summary: checked={checked}, matched={matched}, sent={sent}, total_seen={len(seen_list)}")
    if seen_list:
        trimmed = seen_list[-800:]
        with open(SEEN_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(trimmed) + "\n")
            
