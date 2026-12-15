import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone

def fetch_url(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9"
        }
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def parse_rss_items(xml_text, store):
    count = 0
    items = re.findall(r"<item>(.*?)</item>", xml_text, re.S)
    for it in items:
        m_date = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", it)
        m_desc = re.search(r"<description>(.*?)</description>", it, re.S)
        if m_date and m_desc:
            iso = f"{m_date.group(3)}-{int(m_date.group(2)):02d}-{int(m_date.group(1)):02d}"
            # Loại bỏ thẻ HTML trong description trước khi lọc số
            clean_desc = re.sub(r"<[^>]+>", " ", m_desc.group(1))
            # Lọc các cụm số giải (2 đến 5 chữ số), bỏ qua số thứ tự giải 1..7 đứng lẻ
            raw_nums = re.findall(r"(?<!\d)\d{2,5}(?!\d)", clean_desc)
            # Tìm vị trí bắt đầu từ giải ĐB (thường là số 5 chữ số đầu tiên)
            start_idx = next((i for i, v in enumerate(raw_nums) if len(v) == 5), 0)
            valid_27 = [x[-2:] for x in raw_nums[start_idx:] if len(x) >= 2]
            if len(valid_27) >= 27:
                store[iso] = {"numbers": valid_27[:27], "source": "live"}
                count += 1
    return count

def main():
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            store = json.load(f)
    except Exception:
        store = {}

    rss_sources = [
        "https://xoso.com.vn/rss/xo-so-mien-bac.rss",
        "https://xosodaiphat.com/rss/xo-so-mien-bac-xsmb.rss",
        "https://www.minhngoc.net.vn/rss/xo-so-mien-bac.rss"
    ]

    total_added = 0
    for url in rss_sources:
        try:
            print("Trying:", url)
            xml = fetch_url(url)
            added = parse_rss_items(xml, store)
            print(f"-> Parsed {added} days from {url}")
            total_added += added
            if added > 0:
                break
        except Exception as e:
            print(f"-> Failed {url}: {e}")

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)

    print(f"Finished. Total stored days: {len(store)}")

if __name__ == "__main__":
    main()
