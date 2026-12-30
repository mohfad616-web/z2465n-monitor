import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
STATE_FILE = "seen_state.json"

# ضيف هنا أي روابط صفحات أو منتديات تريد تراقبها مستقبلاً
WATCH_URLS = [
    # مثال:
    # "https://xdaforums.com/...",
]

KEYWORDS = ["z2465n", "neo 3 gt", "myos 16", "dump", "firmware", "vendor_boot"]


def send_telegram(text: str) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        print("ERROR: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is missing.")
        sys.exit(1)

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": text,
        "disable_web_page_preview": "true",
    }).encode("utf-8")

    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read().decode("utf-8", errors="ignore")
        if resp.status != 200:
            raise RuntimeError(f"Telegram HTTP {resp.status}: {body}")


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_state(state: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def fetch_page(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; Z2465N-Monitor/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def main() -> None:
    state = load_state()
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    is_first_run = not bool(state.get("initialized"))

    alerts = []

    for url in WATCH_URLS:
        try:
            html = fetch_page(url)
            content_hash = hashlib.sha256(html.encode("utf-8")).hexdigest()
            prev_hash = state.get("urls", {}).get(url)

            if prev_hash and prev_hash != content_hash:
                lower_html = html.lower()
                matched = [kw for kw in KEYWORDS if kw in lower_html]
                alerts.append(
                    f"🔔 تحديث جديد تم رصده:\n{url}\n"
                    f"الكلمات المطابقة: {', '.join(matched) if matched else 'تغيير عام بالصفحة'}"
                )

            state.setdefault("urls", {})[url] = content_hash
        except Exception as e:
            print(f"WARN: failed to fetch {url}: {e}")

    if is_first_run:
        state["initialized"] = True
        state["last_run"] = now_str
        save_state(state)
        send_telegram(
            f"✅ تم تفعيل بوت مراقبة Z2465N بنجاح!\n"
            f"الوقت: {now_str}\n"
            f"عدد الروابط المراقبة حالياً: {len(WATCH_URLS)}"
        )
        print("First run complete. Test alert sent.")
        return

    state["last_run"] = now_str
    save_state(state)

    if alerts:
        send_telegram("\n\n".join(alerts))
        print(f"Sent {len(alerts)} alert(s).")
    else:
        print("No new changes detected.")


if __name__ == "__main__":
    main()
