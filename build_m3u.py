import json
import os
from pathlib import Path
import urllib.request

DEFAULT_JSON_URL = "https://raw.githubusercontent.com/premiumplugx-arch/my-jtv-aggregator/main/channels.json"
OUTPUT_M3U = Path("playlist.m3u")

json_url = os.environ.get("CHANNELS_JSON_URL", "").strip() or DEFAULT_JSON_URL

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
    raise SystemExit("Fetched channels.json is empty")

data = json.loads(raw_text)
channels = data if isinstance(data, list) else data.get("channels", [])

lines = ["#EXTM3U"]
written = 0

for ch in channels:
    if not isinstance(ch, dict):
        continue

    ch_id = str(ch.get("id") or "").strip()
    name = str(ch.get("name") or "Unknown Channel").strip()
    group = str(ch.get("group") or "").strip()
    logo = str(ch.get("logo") or "").strip()
    stream_url = str(ch.get("mpd_url") or ch.get("url") or "").strip()
    user_agent = str(ch.get("user_agent") or "").strip()
    clearkey = str(ch.get("clearkey") or "").strip()

    headers = ch.get("headers") if isinstance(ch.get("headers"), dict) else {}
    cookie_raw = headers.get("cookie") if headers.get("cookie") is not None else ch.get("cookie")
    cookie = str(cookie_raw).strip() if cookie_raw is not None else ""
    if cookie.lower() == "null":
        cookie = ""

    if not stream_url:
        continue

    lines.append(
        f'#EXTINF:-1 tvg-id="{ch_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}",{name}'
    )

    if user_agent:
        lines.append(f"#EXTVLCOPT:http-user-agent={user_agent}")
    if cookie:
        lines.append(f"#EXTVLCOPT:http-cookie={cookie}")

    if clearkey:
        lines.append("#KODIPROP:inputstream.adaptive.license_type=clearkey")
        lines.append(f"#KODIPROP:inputstream.adaptive.license_key={clearkey}")

    pipe_parts = []
    if cookie:
        pipe_parts.append(f"Cookie={cookie}")
    if user_agent:
        pipe_parts.append(f"User-Agent={user_agent}")

    final_url = f"{stream_url}|{'&'.join(pipe_parts)}" if pipe_parts else stream_url
    lines.append(final_url)
    written += 1

if written == 0:
    raise SystemExit("No valid channel entries were written to playlist.m3u")

OUTPUT_M3U.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {written} channels to {OUTPUT_M3U}")
