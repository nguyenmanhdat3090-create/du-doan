import json
import re
import urllib.request

def fetch_text(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7"
        }
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def main():
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            store = json.load(f)
    except Exception:
        store = {}

    added = 0

    # Nguồn 1: RSS xoso.com.vn
    try:
        xml = fetch_text("https://xoso.com.vn/rss/xo-so-mien-bac.rss")
        items = re.findall(r"<item>(.*?)</item>", xml, re.S)
        for it in items:
            m_date = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", it)
            m_desc = re.search(r"<description>(.*?)</description>", it, re.S)
            if m_date and m_desc:
                iso = f"{m_date.group(3)}-{int(m_date.group(2)):02d}-{int(m_date.group(1)):02d}"
                nums = [x[-2:] for x in re.findall(r"\b\d{2,5}\b", m_desc.group(1))]
                if len(nums) >= 27:
                    store[iso] = {"numbers": nums[:27], "source": "live"}
                    added += 1
        print(f"RSS parsed: {added} items")
    except Exception as e:
        print("RSS fetch skipped:", e)

    # Nguồn 2: Trang HTML xsmb-p1.html dự phòng
    if added == 0:
        try:
            html = fetch_text("https://xoso.com.vn/xo-so-mien-bac/xsmb-p1.html")
            tables = re.findall(r"<table.*?</table>", html, re.S)
            for tbl in tables:
                m_date = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", tbl)
                if m_date:
                    clean_text = re.sub(r"<[^>]+>", " ", tbl)
                    nums = [x[-2:] for x in re.findall(r"\b\d{2,5}\b", clean_text)]
                    if len(nums) >= 27:
                        iso = f"{m_date.group(3)}-{int(m_date.group(2)):02d}-{int(m_date.group(1)):02d}"
                        store[iso] = {"numbers": nums[:27], "source": "live"}
                        added += 1
            print(f"HTML parsed: {added} items")
        except Exception as e:
            print("HTML fetch skipped:", e)

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)
    print(f"Done. Total saved days in data.json: {len(store)}")

if __name__ == "__main__":
    main()
