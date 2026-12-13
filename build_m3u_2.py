import json
import os
from pathlib import Path
import urllib.request

DEFAULT_JSON_URL = "https://allinonereborn2.online/jtv-fetch/jstarcookie/cookie.json"
OUTPUT_M3U = Path("playlist2.m3u")

json_url = os.environ.get("SECOND_JSON_URL", "").strip() or DEFAULT_JSON_URL
if not json_url:
    raise SystemExit("SECOND_JSON_URL or DEFAULT_JSON_URL is not set")

req = urllib.request.Request(
    json_url,
    headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json, */*",
    },
)

with urllib.request.urlopen(req, timeout=30) as resp:
    raw_text = resp.read().decode("utf-8").strip()

if not raw_text:
    raise SystemExit("Fetched cookie.json is empty")

data = json.loads(raw_text)

def find_channels(node):
    found = []
    if isinstance(node, dict):
        if any(k in node for k in ("final_url", "mpd_url", "url")):
            found.append(node)
        else:
            for val in node.values():
                found.extend(find_channels(val))
    elif isinstance(node, list):
        for item in node:
            found.extend(find_channels(item))
    return found

channels = find_channels(data)

lines = ["#EXTM3U"]
written = 0

for ch in channels:
    status = str(ch.get("status") or "success").strip().lower()
    if status and status not in ("success", "ok", "active"):
        continue

    ch_id = str(ch.get("channel_id") or ch.get("id") or "").strip()
    name = str(ch.get("channel_name") or ch.get("name") or "Unknown Channel").strip()
    group = str(ch.get("group") or ch.get("category") or "").strip()
    logo = str(ch.get("logo") or "").strip()
    stream_url = str(
        ch.get("final_url") or ch.get("mpd_url") or ch.get("url") or ""
    ).strip()

    if not stream_url:
        continue

    lines.append(
        f'#EXTINF:-1 tvg-id="{ch_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}",{name}'
    )
    lines.append(stream_url)
    written += 1

if written == 0:
    print("DEBUG - Top-level keys/type:", type(data).__name__, list(data.keys()) if isinstance(data, dict) else "")
    raise SystemExit("No valid channel entries were written to playlist2.m3u")

OUTPUT_M3U.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {written} channels to {OUTPUT_M3U}")
