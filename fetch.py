import json
import os
import re
import urllib.request

DATA_FILE = "data.json"


def fetch_clean_text(target_url):
    # Gọi trực tiếp URL sạch qua r.jina.ai với header X-No-Cache để tránh lỗi 404/redirect do query string
    jina_url = f"https://r.jina.ai/{target_url}"
    req = urllib.request.Request(
        jina_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "X-No-Cache": "true",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def extract_27_prizes(block_text):
    # Loại bỏ ngày tháng dạng dd/mm/yyyy hoặc dd-mm-yyyy để không nhầm thành số giải
    cleaned = re.sub(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b", " ", block_text)
    tokens = re.findall(r"\b\d{2,5}\b", cleaned)
    if len(tokens) >= 27:
        return [t[-2:] for t in tokens[:27]]
    return None


def parse_page(text, store):
    # Hỗ trợ cả dấu gạch chéo (16/12/2026) lẫn dấu gạch ngang (16-12-2026)
    date_matches = list(re.finditer(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", text))
    for i, m in enumerate(date_matches):
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if not (2024 <= year <= 2030 and 1 <= month <= 12 and 1 <= day <= 31):
            continue
        iso_date = f"{year:04d}-{month:02d}-{day:02d}"

        start_pos = m.end()
        end_pos = date_matches[i + 1].start() if i + 1 < len(date_matches) else start_pos + 1600
        chunk = text[start_pos : min(end_pos, start_pos + 1600)]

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

    # Quét đa nguồn (xoso.com.vn + xskt.com.vn + minhngoc) để đảm bảo luôn bắt được ngày mới nhất
    urls = [
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-p1.html",
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-30-ngay.html",
        "https://xskt.com.vn/xsmb",
        "https://www.minhngoc.net.vn/ket-qua-xo-so/mien-bac.html",
    ]

    if len(store) < 120:
        for p in range(2, 6):
            urls.append(f"https://xoso.com.vn/xo-so-mien-bac/xsmb-p{p}.html")

    for url in urls:
        try:
            print(f"Fetching: {url}")
            txt = fetch_clean_text(url)
            print(f" -> Length: {len(txt)} chars")
            parse_page(txt, store)
        except Exception as e:
            print(f" -> Error: {e}")

    sorted_dates = sorted(store.keys())[-130:]
    trimmed_store = {d: store[d] for d in sorted_dates}

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(trimmed_store, f, ensure_ascii=False, indent=2)

    print(f"Done! Total saved days: {len(trimmed_store)}")
    if sorted_dates:
        print(f"Latest date in data.json: {sorted_dates[-1]}")


if __name__ == "__main__":
    main()
