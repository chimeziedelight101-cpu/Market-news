import os
import feedparser
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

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

seen_links = set()
if os.path.exists(SEEN_FILE):
    with open(SEEN_FILE, "r") as f:
        seen_links = set(line.strip() for line in f if line.strip())

def send_telegram(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": text})

new_links = []
for desk, feeds in DESK_FEEDS.items():
    kws = KEYWORDS[desk]
    badge = BADGES[desk]
    for feed_url in feeds:
        feed = feedparser.parse(feed_url)
        for entry in feed.entries[:10]:
            link = entry.get("link", "").strip()
            title = entry.get("title", "").strip()
            key = f"{desk}|{link}"
            if link and key not in seen_links:
                seen_links.add(key)
                new_links.append(key)
                text_check = f"{title} {entry.get('summary', '')}".lower()
                if any(kw in text_check for kw in kws):
                    send_telegram(f"{badge} {title}\n{link}")

if new_links:
    all_links = list(seen_links)[-800:]
    with open(SEEN_FILE, "w") as f:
        f.write("\n".join(all_links) + "\n")
        
