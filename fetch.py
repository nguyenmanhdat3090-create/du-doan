import json
import re
import time
import urllib.request

# Độ dài chữ số chuẩn của 27 giải Miền Bắc từ ĐB đến G7
EXPECTED_LENGTHS = [
    5,                      # ĐB (1)
    5,                      # G1 (1)
    5, 5,                   # G2 (2)
    5, 5, 5, 5, 5, 5,       # G3 (6)
    4, 4, 4, 4,             # G4 (4)
    4, 4, 4, 4, 4, 4,       # G5 (6)
    3, 3, 3,                # G6 (3)
    2, 2, 2, 2              # G7 (4)
]

def fetch_clean_text(target_url):
    reader_url = f"https://r.jina.ai/{target_url}"
    req = urllib.request.Request(
        reader_url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "X-Return-Format": "markdown"
        }
    )
    with urllib.request.urlopen(req, timeout=35) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def match_27_prizes(tokens):
    # Tìm chuỗi 27 số liên tiếp khớp chính xác độ dài (5,5,5,5,5..4..3..2)
    n = len(tokens)
    for i in range(n - 26):
        window = tokens[i:i + 27]
        if all(len(window[k]) == EXPECTED_LENGTHS[k] for k in range(27)):
            return [x[-2:] for x in window]
    return None

def parse_page(text, store):
    added = 0
    # Tách theo mốc ngày DD/MM/YYYY kể cả khi dính chữ phía trước (vd: Thứ Ba15/12/2026)
    parts = re.split(r"(?=(?<!\d)\d{1,2}[-/]\d{1,2}[-/]20\d{2}(?!\d))", text)
    for part in parts:
        m_date = re.match(r"(?<!\d)(\d{1,2})[-/](\d{1,2})[-/](20\d{2})(?!\d)", part)
        if not m_date:
            continue
        day, month, year = int(m_date.group(1)), int(m_date.group(2)), int(m_date.group(3))
        if not (1 <= day <= 31 and 1 <= month <= 12):
            continue
        iso = f"{year}-{month:02d}-{day:02d}"

        # Bỏ 3 số đầu chính là ngày/tháng/năm vừa khớp
        body = part[m_date.end():][:2200]
        tokens = re.findall(r"(?<!\d)\d{2,5}(?!\d)", body)
        prizes_27 = match_27_prizes(tokens)
        if prizes_27:
            store[iso] = {"numbers": prizes_27, "source": "live"}
            added += 1
    return added

def main():
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            store = json.load(f)
    except Exception:
        store = {}

    # Quét nhiều trang lịch sử để gom đủ tối đa 120 ngày gần nhất
    pages = [f"https://xoso.com.vn/xo-so-mien-bac/xsmb-p{p}.html" for p in range(1, 15)]

    for url in pages:
        try:
            print("Fetching:", url)
            txt = fetch_clean_text(url)
            added = parse_page(txt, store)
            print(f"-> Matched {added} valid days")
            if len(store) >= 125:
                break
            time.sleep(1.5)
        except Exception as e:
            print(f"-> Skipped {url}: {e}")

    # Sắp xếp giảm dần theo ngày cho dễ đọc
    sorted_store = dict(sorted(store.items(), key=lambda x: x[0], reverse=True))
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(sorted_store, f, ensure_ascii=False, indent=2)

    print(f"Done! Total valid days saved in data.json: {len(sorted_store)}")

if __name__ == "__main__":
    main()
