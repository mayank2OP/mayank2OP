"""Update assets/github-telemetry.svg using live GitHub REST API data."""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = "mayank2OP"
OUT_PATH = Path(__file__).resolve().parents[1] / "assets" / "github-telemetry.svg"

LANG_COLORS = {
    "Java": "#F0C065",
    "TypeScript": "#78A9FF",
    "CSS": "#8D82EA",
    "Python": "#58D8B0",
    "JavaScript": "#DDA56F",
}
OTHER_COLOR = "#6F829D"
SHIPPED_SYSTEMS = "05"


def gh_get(url: str, accept: str = "application/vnd.github+json") -> dict | list:
    headers = {"Accept": accept, "User-Agent": "mayank2OP-telemetry-updater"}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics() -> tuple[int, str, list[tuple[str, float, str]]]:
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    public_repos = int(user.get("public_repos", 16))

    commits_label = "125+"
    try:
        commits = gh_get(
            f"https://api.github.com/search/commits?q=author:{USERNAME}&per_page=1",
            accept="application/vnd.github.cloak-preview+json",
        )
        total_commits = int(commits.get("total_count", 125))
        commits_label = f"{total_commits}+" if total_commits >= 100 else str(total_commits)
    except urllib.error.HTTPError:
        pass

    repos = gh_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100")
    totals: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        langs = gh_get(repo["languages_url"])
        for lang, byte_count in langs.items():
            # Exclude serialized .ipynb output JSON so shares reflect authored code.
            if lang == "Jupyter Notebook":
                continue
            totals[lang] = totals.get(lang, 0) + int(byte_count)

    total_bytes = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    top_five = ranked[:5]
    other_bytes = sum(val for _, val in ranked[5:])

    segments: list[tuple[str, float, str]] = []
    for lang, val in top_five:
        pct = (val / total_bytes) * 100.0
        segments.append((lang, pct, LANG_COLORS.get(lang, "#9BBDFB")))
    if other_bytes > 0:
        segments.append(("Other", (other_bytes / total_bytes) * 100.0, OTHER_COLOR))

    return public_repos, commits_label, segments


def build_svg(public_repos: int, commits_label: str, segments: list[tuple[str, float, str]]) -> str:
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    bar_total_w = 732
    gap = 3
    usable_w = bar_total_w - gap * (len(segments) - 1)

    bar_rects: list[str] = []
    legend_items: list[str] = []
    cur_x = 0
    legend_x = 5

    for idx, (label, pct, color) in enumerate(segments):
        if idx == len(segments) - 1:
            seg_w = max(8, bar_total_w - cur_x)
        else:
            seg_w = max(8, round(usable_w * (pct / 100.0)))
        rx = 5 if idx in (0, len(segments) - 1) else 2
        bar_rects.append(
            f'      <rect x="{cur_x}" y="20" width="{seg_w}" height="10" rx="{rx}" fill="{color}"/>'
        )
        cur_x += seg_w + gap

        legend_text = f"{label} {pct:.1f}%"
        text_color = "#9FB1CA" if label == "Other" else "#D4DFEF"
        legend_items.append(
            f'      <circle cx="{legend_x}" cy="48" r="4" fill="{color}"/>\n'
            f'      <text x="{legend_x + 9}" y="51.5" fill="{text_color}" '
            f'font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9">{legend_text}</text>'
        )
        legend_x += len(legend_text) * 5.7 + 26

    bars_block = "\n".join(bar_rects)
    legend_block = "\n".join(legend_items)

    return f"""<svg width="1200" height="236" viewBox="0 0 1200 236" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="telClip">
      <rect x="1" y="1" width="1198" height="234" rx="24"/>
    </clipPath>
    <linearGradient id="telBg" x1="0" y1="0" x2="1200" y2="236" gradientUnits="userSpaceOnUse">
      <stop stop-color="#070C17"/>
      <stop offset=".55" stop-color="#0B1325"/>
      <stop offset="1" stop-color="#101226"/>
    </linearGradient>
    <linearGradient id="telBorder" x1="0" y1="0" x2="1200" y2="236" gradientUnits="userSpaceOnUse">
      <stop stop-color="#78A9FF"/>
      <stop offset=".5" stop-color="#8D82EA"/>
      <stop offset="1" stop-color="#58D8B0"/>
    </linearGradient>
    <pattern id="telGrid" width="44" height="44" patternUnits="userSpaceOnUse">
      <path d="M44 0H0V44" stroke="#B6CDFF" stroke-opacity=".05"/>
    </pattern>
    <filter id="telGlow" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <g clip-path="url(#telClip)">
    <rect width="1200" height="236" fill="url(#telBg)"/>
    <rect width="1200" height="236" fill="url(#telGrid)"/>

    <text x="32" y="34" fill="#78A9FF" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="9.5" letter-spacing="1.8">00 / LIVE GITHUB TELEMETRY &amp; LANGUAGE FOOTPRINT</text>
    <g transform="translate(608 23)">
      <rect width="156" height="20" rx="10" fill="#58D8B0" fill-opacity=".1" stroke="#58D8B0" stroke-opacity=".34"/>
      <circle cx="13" cy="10" r="3.5" fill="#58D8B0" filter="url(#telGlow)">
        <animate attributeName="opacity" values=".35;1;.35" dur="2.2s" repeatCount="indefinite"/>
      </circle>
      <text x="24" y="13.5" fill="#9BF0D5" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.2" letter-spacing="1">SYNCED · {today}</text>
    </g>

    <g transform="translate(32 54)">
      <rect width="174" height="86" rx="14" fill="#78A9FF" fill-opacity=".06" stroke="#78A9FF" stroke-opacity=".28"/>
      <text x="16" y="23" fill="#78A9FF" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8" letter-spacing="1.2">SHIPPED SYSTEMS</text>
      <text x="16" y="56" fill="#F6F8FD" font-family="Inter,Segoe UI,-apple-system,BlinkMacSystemFont,sans-serif" font-size="28" font-weight="750" letter-spacing="-1">{SHIPPED_SYSTEMS}</text>
      <text x="16" y="73" fill="#8C9FB8" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.2">Live Web &amp; APIs</text>
    </g>

    <g transform="translate(218 54)">
      <rect width="174" height="86" rx="14" fill="#8D82EA" fill-opacity=".06" stroke="#8D82EA" stroke-opacity=".28"/>
      <text x="16" y="23" fill="#B2A8F9" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8" letter-spacing="1.2">PUBLIC REPOS</text>
      <text x="16" y="56" fill="#F6F8FD" font-family="Inter,Segoe UI,-apple-system,BlinkMacSystemFont,sans-serif" font-size="28" font-weight="750" letter-spacing="-1">{public_repos}</text>
      <text x="16" y="73" fill="#8C9FB8" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.2">github.com/{USERNAME}</text>
    </g>

    <g transform="translate(404 54)">
      <rect width="174" height="86" rx="14" fill="#58D8B0" fill-opacity=".06" stroke="#58D8B0" stroke-opacity=".28"/>
      <text x="16" y="23" fill="#79E4C2" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8" letter-spacing="1.2">INDEXED COMMITS</text>
      <text x="16" y="56" fill="#F6F8FD" font-family="Inter,Segoe UI,-apple-system,BlinkMacSystemFont,sans-serif" font-size="28" font-weight="750" letter-spacing="-1">{commits_label}</text>
      <text x="16" y="73" fill="#8C9FB8" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.2">Continuous Delivery</text>
    </g>

    <g transform="translate(590 54)">
      <rect width="174" height="86" rx="14" fill="#F0C065" fill-opacity=".06" stroke="#F0C065" stroke-opacity=".28"/>
      <text x="16" y="23" fill="#F5CF85" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8" letter-spacing="1.2">PRIMARY STACK</text>
      <text x="16" y="56" fill="#F6F8FD" font-family="Inter,Segoe UI,-apple-system,BlinkMacSystemFont,sans-serif" font-size="23" font-weight="750" letter-spacing="-0.8">Polyglot</text>
      <text x="16" y="73" fill="#8C9FB8" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.2">Java · TS · Python</text>
    </g>

    <g transform="translate(32 158)">
      <text y="10" fill="#8EA2BE" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.2" letter-spacing="1.2">CODEBASE DISTRIBUTION ACROSS SOURCE REPOS</text>
      <rect y="20" width="732" height="10" rx="5" fill="#FFFFFF" fill-opacity=".07"/>
{bars_block}

{legend_block}
    </g>

    <g transform="translate(792 22)">
      <rect width="376" height="192" rx="18" fill="#FFFFFF" fill-opacity=".035" stroke="#D2E0FF" stroke-opacity=".16"/>
      <line x1="20" y1="1" x2="280" y2="1" stroke="#FFFFFF" stroke-opacity=".2"/>
      <text x="22" y="28" fill="#78A9FF" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.5" letter-spacing="1.6">POINT OF VIEW</text>
      <text x="22" y="58" fill="#F2F6FD" font-family="Inter,Segoe UI,-apple-system,BlinkMacSystemFont,sans-serif" font-size="16" font-weight="650" letter-spacing="-0.3">Not another layer of noise.</text>
      <text x="22" y="83" fill="#B8C8E0" font-family="Georgia,'Times New Roman',serif" font-size="15.5" font-style="italic">Clear, considered digital products</text>
      <text x="22" y="105" fill="#9EB0CA" font-family="Inter,Segoe UI,-apple-system,BlinkMacSystemFont,sans-serif" font-size="13.5">where interaction, engineering,</text>
      <text x="22" y="125" fill="#9EB0CA" font-family="Inter,Segoe UI,-apple-system,BlinkMacSystemFont,sans-serif" font-size="13.5">and purpose move as one system.</text>

      <line x1="22" y1="145" x2="354" y2="145" stroke="#D2E0FF" stroke-opacity=".12"/>
      <text x="22" y="170" fill="#8EA2BE" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="8.5" letter-spacing="1">VERCEL · RENDER · CLOUDFLARE · NEON · DOCKER</text>
    </g>
  </g>

  <rect x="1" y="1" width="1198" height="234" rx="24" stroke="url(#telBorder)" stroke-opacity=".3" stroke-width="1.5"/>
</svg>
"""


def main() -> None:
    public_repos, commits_label, segments = fetch_metrics()
    OUT_PATH.write_text(build_svg(public_repos, commits_label, segments), encoding="utf-8")


if __name__ == "__main__":
    main()
