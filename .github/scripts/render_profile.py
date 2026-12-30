"""Generate minimalist dark/light SVG profile cards for UserPvp. (UserCrazyLove)."""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

USERNAME = os.environ.get("PROFILE_USERNAME", "UserCrazyLove")
DISPLAY_NAME = os.environ.get("PROFILE_DISPLAY_NAME", "UserPvp")
SUBTITLE = "Android Kernel · Reverse Engineering · AI Tooling"
TERMINAL_CMD = "whoami"
TERMINAL_OUT = "OP13 Linux 7.3 · KernelSU · Xposed · Rust · Agents"
HEADER_TAG = "sm8750 · linux 7.3 · re"
STACK_TAGS = ["Kotlin", "Rust", "C / Shell", "JavaScript", "Python"]
CONTACT_TG = "@vipdog69"
CONTACT_EMAIL = "bu1337shi@gmail.com"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    createdAt
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    allRepos: repositories(ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg_start": "#111720",
        "bg_end": "#0d1117",
        "bar_bg": "#131922",
        "border": "#262c36",
        "divider": "#21262d",
        "glow": "#58a6ff",
        "glow_opacity": "0.08",
        "dot_chrome": "#30363d",
        "live_dot": "#3fb950",
        "title": "#f0f6fc",
        "accent": "#58a6ff",
        "text": "#c9d1d9",
        "muted": "#8b949e",
        "subtle": "#6e7681",
        "chip_bg": "#161b22",
        "chip_border": "#2b323b",
        "chip_text": "#c9d1d9",
        "term_bg": "#0a0e13",
        "term_border": "#21262d",
        "bar_track": "#161b22",
        "lang_fallback": "#8b949e",
        "other_color": "#484f58",
    },
    "light": {
        "bg_start": "#ffffff",
        "bg_end": "#f8fafc",
        "bar_bg": "#f6f8fa",
        "border": "#d0d7de",
        "divider": "#e1e7ed",
        "glow": "#0969da",
        "glow_opacity": "0.05",
        "dot_chrome": "#d0d7de",
        "live_dot": "#1a7f37",
        "title": "#1f2328",
        "accent": "#0969da",
        "text": "#24292f",
        "muted": "#57606a",
        "subtle": "#6e7781",
        "chip_bg": "#f6f8fa",
        "chip_border": "#d8dee4",
        "chip_text": "#24292f",
        "term_bg": "#f3f6f9",
        "term_border": "#d8dee4",
        "bar_track": "#eaeef2",
        "lang_fallback": "#6e7781",
        "other_color": "#adb5bd",
    },
}

LANG_PALETTE = {
    "JavaScript": ("#e3c565", "#c99b18"),
    "Shell": ("#7ee787", "#2da44e"),
    "C": ("#8b949e", "#57606a"),
    "Python": ("#58a6ff", "#0969da"),
    "Kotlin": ("#bc8cff", "#8250df"),
    "Rust": ("#e59872", "#b3592d"),
    "TypeScript": ("#56a5eb", "#1f6feb"),
    "PowerShell": ("#79c0ff", "#0550ae"),
    "CSS": ("#a371f7", "#6639ba"),
    "HTML": ("#f0883e", "#bc4c00"),
    "Assembly": ("#d29922", "#9a6700"),
}


def fetch_github_stats(username: str, token: str | None) -> dict:
    if not token:
        raise RuntimeError("Missing GH_TOKEN / GITHUB_TOKEN for GitHub GraphQL API.")

    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {"login": username},
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{username}-profile-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))

    if body.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {body['errors']}")

    user = body["data"]["user"]
    owned_nodes = user["repositories"]["nodes"]
    stars = sum(int(r.get("stargazerCount") or 0) for r in owned_nodes)
    total_repos = int(user["allRepos"]["totalCount"])
    contributions = int(user["contributionsCollection"]["contributionCalendar"]["totalContributions"])
    since_year = str(user["createdAt"])[:4]

    lang_bytes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for repo in owned_nodes:
        for edge in (repo.get("languages") or {}).get("edges") or []:
            size = int(edge.get("size") or 0)
            if size <= 0:
                continue
            node = edge["node"]
            name = node["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + size
            if node.get("color"):
                lang_colors[name] = node["color"]

    total_bytes = sum(lang_bytes.values()) or 1
    ranked = sorted(lang_bytes.items(), key=lambda item: item[1], reverse=True)
    top_langs = []
    shown_bytes = 0
    for name, size in ranked[:5]:
        pct = round(size * 100.0 / total_bytes, 1)
        if pct < 0.1:
            continue
        top_langs.append({
            "name": name,
            "pct": pct,
            "color": lang_colors.get(name, "#8b949e"),
        })
        shown_bytes += size

    other_bytes = max(0, total_bytes - shown_bytes)
    other_pct = round(other_bytes * 100.0 / total_bytes, 1)
    if other_pct >= 0.5:
        top_langs.append({"name": "Other", "pct": other_pct, "color": None})

    return {
        "contributions": contributions,
        "repos": total_repos,
        "stars": stars,
        "since": since_year,
        "languages": top_langs,
    }


def lang_color(lang: dict, mode: str, theme: dict) -> str:
    name = lang["name"]
    if name == "Other":
        return theme["other_color"]
    if name in LANG_PALETTE:
        return LANG_PALETTE[name][0 if mode == "dark" else 1]
    return lang.get("color") or theme["lang_fallback"]


def format_num(n: int) -> str:
    if n >= 10000:
        return f"{n / 1000:.1f}k"
    return f"{n:,}"


def render_svg(stats: dict, mode: str) -> str:
    t = THEMES[mode]
    w, h = 760, 326
    font_sans = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Helvetica, Arial, sans-serif"
    font_mono = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

    # Build minimal stack chips (left column)
    chips_svg = []
    cx = 28
    cy = 180
    for tag in STACK_TAGS:
        chip_w = max(56, int(len(tag) * 6.9 + 20))
        chips_svg.append(
            f'<rect x="{cx}" y="{cy}" width="{chip_w}" height="23" rx="6" '
            f'fill="{t["chip_bg"]}" stroke="{t["chip_border"]}" stroke-width="1"/>'
            f'<text x="{cx + chip_w / 2:.1f}" y="{cy + 15.2}" text-anchor="middle" '
            f'font-family="{font_mono}" font-size="10.8" fill="{t["chip_text"]}">{escape(tag)}</text>'
        )
        cx += chip_w + 8

    # Build segmented language bar
    bar_x = 28
    bar_y = 236
    bar_w = 704
    bar_h = 6
    gap = 2.5
    langs = stats["languages"]
    total_pct = sum(item["pct"] for item in langs) or 100.0
    usable_w = bar_w - gap * max(0, len(langs) - 1)

    bar_segments = []
    cur_x = float(bar_x)
    for idx, lang in enumerate(langs):
        seg_w = (lang["pct"] / total_pct) * usable_w
        if idx == len(langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cur_x)
        else:
            seg_w = max(4.0, seg_w)
        color = lang_color(lang, mode, t)
        bar_segments.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" '
            f'rx="2" fill="{color}"/>'
        )
        cur_x += seg_w + gap

    # Legend items with exact tspan dx spacing across any OS font
    legend_svg = []
    ly = 266
    est_widths = [14 + len(l["name"]) * 6.2 + 5 + len(f'{l["pct"]:.1f}%') * 6.5 for l in langs]
    n_items = len(langs)
    item_gap = (bar_w - sum(est_widths)) / max(1, n_items - 1) if n_items > 1 else 0.0
    item_gap = max(14.0, min(28.0, item_gap))
    lx = float(bar_x)
    for lang, ew in zip(langs, est_widths):
        color = lang_color(lang, mode, t)
        name = escape(lang["name"])
        pct_str = f'{lang["pct"]:.1f}%'
        legend_svg.append(
            f'<circle cx="{lx + 3.5:.1f}" cy="{ly - 3.8}" r="3.5" fill="{color}"/>'
            f'<text x="{lx + 11.5:.1f}" y="{ly}" font-family="{font_sans}" font-size="11.5">'
            f'<tspan font-weight="500" fill="{t["text"]}">{name}</tspan>'
            f'<tspan dx="5" font-family="{font_mono}" font-size="10.8" fill="{t["subtle"]}">{pct_str}</tspan>'
            f'</text>'
        )
        lx += ew + item_gap

    # Metrics 2x2 grid in right column
    metrics = [
        (526, 98, format_num(stats["contributions"]), "CONTRIBUTIONS"),
        (648, 98, format_num(stats["repos"]), "REPOSITORIES"),
        (526, 170, format_num(stats["stars"]), "STARS EARNED"),
        (648, 170, str(stats["since"]), "ACTIVE SINCE"),
    ]
    metrics_svg = []
    for mx, my, val, label in metrics:
        metrics_svg.append(
            f'<text x="{mx}" y="{my}" font-family="{font_sans}" font-size="25" '
            f'font-weight="700" letter-spacing="-0.6" fill="{t["title"]}">{escape(val)}</text>'
            f'<text x="{mx}" y="{my + 18}" font-family="{font_mono}" font-size="9.5" '
            f'font-weight="500" letter-spacing="0.9" fill="{t["subtle"]}">{escape(label)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{escape(DISPLAY_NAME)}. — {escape(SUBTITLE)}">
  <defs>
    <linearGradient id="bg-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t["bg_start"]}"/>
      <stop offset="100%" stop-color="{t["bg_end"]}"/>
    </linearGradient>
    <radialGradient id="glow-{mode}" cx="86%" cy="14%" r="58%">
      <stop offset="0%" stop-color="{t["glow"]}" stop-opacity="{t["glow_opacity"]}"/>
      <stop offset="100%" stop-color="{t["glow"]}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="card-clip-{mode}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>
    </clipPath>
    <clipPath id="bar-clip-{mode}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="3"/>
    </clipPath>
  </defs>
  <style>
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    @keyframes blink {{
      0%, 48% {{ opacity: 1; }}
      52%, 100% {{ opacity: 0; }}
    }}
    @media (prefers-reduced-motion: no-preference) {{
      .live-dot {{ animation: pulse 2.8s ease-in-out infinite; }}
      .caret {{ animation: blink 1.15s steps(1) infinite; }}
    }}
  </style>

  <g clip-path="url(#card-clip-{mode})">
    <rect width="{w}" height="{h}" fill="url(#bg-{mode})"/>
    <rect width="{w}" height="{h}" fill="url(#glow-{mode})"/>

    <!-- Minimal top chrome bar -->
    <rect x="0" y="0" width="{w}" height="38" fill="{t["bar_bg"]}"/>
    <line x1="0" y1="38.5" x2="{w}" y2="38.5" stroke="{t["divider"]}" stroke-width="1"/>
    <circle cx="24" cy="19" r="3.8" fill="{t["dot_chrome"]}"/>
    <circle cx="38" cy="19" r="3.8" fill="{t["dot_chrome"]}"/>
    <circle cx="52" cy="19" r="3.8" fill="{t["dot_chrome"]}"/>

    <text x="720" y="22.8" text-anchor="end" font-family="{font_mono}" font-size="11" fill="{t["subtle"]}">{escape(HEADER_TAG)}</text>
    <circle cx="732" cy="19" r="3" fill="{t["live_dot"]}" class="live-dot"/>

    <!-- Main vertical divider -->
    <line x1="496.5" y1="62" x2="496.5" y2="202" stroke="{t["divider"]}" stroke-width="1"/>

    <!-- Identity block -->
    <text x="28" y="92" font-family="{font_sans}" font-size="33" font-weight="700" letter-spacing="-0.9" fill="{t["title"]}">{escape(DISPLAY_NAME)}<tspan fill="{t["accent"]}">.</tspan></text>
    <text x="28" y="118" font-family="{font_sans}" font-size="13.2" font-weight="400" fill="{t["muted"]}">{escape(SUBTITLE)}</text>

    <!-- Minimal terminal prompt pill -->
    <rect x="28" y="135" width="442" height="31" rx="7" fill="{t["term_bg"]}" stroke="{t["term_border"]}" stroke-width="1"/>
    <text x="40" y="154.5" font-family="{font_mono}" font-size="11.2">
      <tspan fill="{t["accent"]}">$</tspan><tspan dx="5" fill="{t["muted"]}">{escape(TERMINAL_CMD)}</tspan><tspan dx="7" fill="{t["subtle"]}">/</tspan><tspan dx="7" fill="{t["text"]}">{escape(TERMINAL_OUT)}</tspan><tspan dx="4" fill="{t["accent"]}" class="caret">_</tspan>
    </text>

    <!-- Minimal stack tags -->
    {''.join(chips_svg)}

    <!-- Live GitHub telemetry -->
    {''.join(metrics_svg)}

    <!-- Language spectrum footer -->
    <line x1="28" y1="220.5" x2="732" y2="220.5" stroke="{t["divider"]}" stroke-width="1"/>
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="3" fill="{t["bar_track"]}"/>
    <g clip-path="url(#bar-clip-{mode})">
      {''.join(bar_segments)}
    </g>
    {''.join(legend_svg)}

    <!-- Minimal contact status bar -->
    <rect x="0" y="290" width="{w}" height="36" fill="{t["bar_bg"]}"/>
    <line x1="0" y1="290.5" x2="{w}" y2="290.5" stroke="{t["divider"]}" stroke-width="1"/>
    <g transform="translate(28, 302.5)" stroke="{t["accent"]}" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round" fill="none">
      <path d="M10.5 1.2L1.1 4.9L4.7 6.4L9.3 2.7L6.0 7.4L6.0 10.2L7.8 8.3L9.7 9.6L10.5 1.2Z"/>
    </g>
    <text x="44" y="311.8" font-family="{font_mono}" font-size="11" fill="{t["text"]}">{escape(CONTACT_TG)}</text>
    <text x="115" y="311.8" font-family="{font_mono}" font-size="11" fill="{t["subtle"]}">·</text>
    <g transform="translate(131, 303.2)" stroke="{t["accent"]}" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round" fill="none">
      <rect x="0.8" y="0.8" width="11.4" height="8.4" rx="1.6"/>
      <path d="M1.4 1.8L6.5 5.6L11.6 1.8"/>
    </g>
    <text x="149" y="311.8" font-family="{font_mono}" font-size="11" fill="{t["text"]}">{escape(CONTACT_EMAIL)}</text>
    <text x="732" y="311.8" text-anchor="end" font-family="{font_mono}" font-size="10.8" fill="{t["subtle"]}">github.com/{escape(USERNAME)}</text>
  </g>

  <!-- Crisp outer hairline border -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" stroke="{t["border"]}" stroke-width="1"/>
</svg>
'''


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    stats = fetch_github_stats(USERNAME, token)
    out_dir = Path("profile")
    out_dir.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        (out_dir / f"card-{mode}.svg").write_text(render_svg(stats, mode), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
