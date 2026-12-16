import json
import os
import re
import time
import urllib.request
from datetime import datetime, timedelta

DATA_FILE = "data.json"


def fetch_clean_text(target_url):
    # Gắn tham số thời gian + header X-No-Cache để ép r.jina.ai lấy dữ liệu mới nhất, không dùng cache cũ
    sep = "&" if "?" in target_url else "?"
    fresh_target = f"{target_url}{sep}nocache={int(time.time())}"
    jina_url = f"https://r.jina.ai/{fresh_target}"

    req = urllib.request.Request(
        jina_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "X-No-Cache": "true",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def extract_27_prizes(block_text):
    # Loại bỏ các cụm ngày tháng dd/mm/yyyy để không nhầm thành số giải
    cleaned = re.sub(r"\b\d{1,2}/\d{1,2}/\d{4}\b", " ", block_text)
    tokens = re.findall(r"\b\d{2,5}\b", cleaned)
    if len(tokens) >= 27:
        return [t[-2:] for t in tokens[:27]]
    return None


def parse_page(text, store):
    # Tìm tất cả các mốc ngày dd/mm/yyyy trong văn bản
    date_matches = list(re.finditer(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", text))
    for i, m in enumerate(date_matches):
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if not (2024 <= year <= 2030 and 1 <= month <= 12 and 1 <= day <= 31):
            continue
        iso_date = f"{year:04d}-{month:02d}-{day:02d}"

        start_pos = m.end()
        end_pos = date_matches[i + 1].start() if i + 1 < len(date_matches) else start_pos + 1500
        chunk = text[start_pos : min(end_pos, start_pos + 1500)]

        prizes = extract_27_prizes(chunk)
        if prizes and len(prizes) == 27:
            store[iso_date] = {"numbers": prizes, "source": "live"}


def main():
    store = {}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                store = json.load(f)
        except Exception:
            store = {}

    # Ưu tiên quét trang trực tiếp xsmb-p1.html trước (luôn cập nhật sớm nhất), sau đó quét trang 30 ngày và các trang phân trang
    urls = [
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-p1.html",
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-30-ngay.html",
    ]

    # Nếu kho dữ liệu chưa đủ 120 ngày thì quét thêm các trang lịch sử cũ hơn
    if len(store) < 120:
        for p in range(2, 6):
            urls.append(f"https://xoso.com.vn/xo-so-mien-bac/xsmb-p{p}.html")

    for url in urls:
        try:
            print(f"Fetching: {url}")
            txt = fetch_clean_text(url)
            parse_page(txt, store)
        except Exception as e:
            print(f"Error fetching {url}: {e}")

    # Giữ lại tối đa 130 ngày gần nhất sắp xếp theo thứ tự thời gian
    sorted_dates = sorted(store.keys())[-130:]
    trimmed_store = {d: store[d] for d in sorted_dates}

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(trimmed_store, f, ensure_ascii=False, indent=2)

    print(f"Done! Total saved days: {len(trimmed_store)}")
    if sorted_dates:
        print(f"Latest date in data.json: {sorted_dates[-1]}")


if __name__ == "__main__":
    main()
