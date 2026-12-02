#!/usr/bin/env python3
"""Generate animated GitHub profile SVG cards into profile/cards/.

Every SVG is self-contained for GitHub's image sandbox:
- No JavaScript; only inline <style> CSS keyframes and SMIL animations.
- Bricolage Grotesque (500/700/800) and Fragment Mono subsetted per card with
  fontTools to exact used glyphs and embedded as base64 WOFF data URIs.
- Exact text width measurements via each font's hmtx table.
- Brand logos sourced from profile/icons.json (simple-icons path data).
- Prefers-reduced-motion support and STATIC=1 final-frame rendering.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import io
import json
import math
import os
import random
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
CARDS_DIR = ROOT / "cards"
FONTS_DIR = ROOT / "fonts"
ICONS_PATH = ROOT / "icons.json"

STATIC_MODE = os.environ.get("STATIC", "").strip() == "1"
FORCE_SAMPLE = os.environ.get("FORCE_SAMPLE", "").strip() == "1"

# ---------------------------------------------------------------------------
# Profile Configuration (edit here to customize personal details & stats)
# ---------------------------------------------------------------------------
PROFILE: dict[str, Any] = {
    "username": "satabdirath",
    "name": "Satabdi Rath",
    "company": "IN22LABS",
    "location": "Chennai, India",
    "college": "B.Tech Computer Science & Engineering · 2018–2022",
    "learning": "GenAI, LLM Agents & Cloud Architecture",
    "status": "Building @ IN22LABS",
    "roles": [
        "Backend Software Developer @ IN22LABS",
        "ERP, RBAC & Workflow Systems Architect",
        "PHP · Laravel · Python · FastAPI",
        "GenAI Explorer & Classical Odissi Dancer",
    ],
    "about_chat": [
        ("q", "Who's behind @satabdirath?"),
        ("a", "Backend-focused dev at IN22LABS — 3+ yrs building ERP & workflow systems."),
        ("q", "What's your daily stack?"),
        ("a", "PHP, Laravel & MySQL at the core — plus Python, FastAPI, Node & React."),
        ("q", "What are you learning next?"),
        ("a", "GenAI workflows, LLM APIs & cloud backends. Also 7,000+ reads on Medium!"),
        ("q", "Any life outside the terminal?"),
        ("a", "Trained Odissi classical dancer — performed at World Culture Festival 2016."),
    ],
    "tech_rings": [
        {
            "title": "BACKEND & DATA",
            "color": "#FF8A3D",
            "direction": 1,
            "tilt_deg": -14,
            "tools": [
                "php", "laravel", "python", "fastapi", "nodedotjs", "express",
                "mysql", "postgresql", "mongodb", "redis", "graphql", "swagger",
            ],
        },
        {
            "title": "FRONTEND & CORE",
            "color": "#FFD45C",
            "direction": -1,
            "tilt_deg": 11,
            "tools": [
                "javascript", "typescript", "react", "nextdotjs", "html5", "css",
                "tailwindcss", "bootstrap", "vite", "jquery", "sass", "npm",
            ],
        },
        {
            "title": "CLOUD, AI & DEVOPS",
            "color": "#8FD694",
            "direction": 1,
            "tilt_deg": -14,
            "tools": [
                "docker", "kubernetes", "googlecloud", "cloudflare", "git", "github",
                "githubactions", "linux", "postman", "googlegemini", "langchain", "stripe",
            ],
        },
    ],
    "competitive": [
        {
            "platform": "LeetCode",
            "slug": "leetcode",
            "handle": "@satabdirath",
            "url": "https://leetcode.com/u/satabdirath/",
            "metric": "220+",
            "sub": "DSA Problems Solved",
            "badge": "Top 28%",
            "progress": 0.68,
            "bg": "#FF8A3D",
        },
        {
            "platform": "CodeChef",
            "slug": "codechef",
            "handle": "@satabdirath",
            "url": "https://www.codechef.com/users/satabdirath",
            "metric": "1540",
            "sub": "2★ Rated · Contests",
            "badge": "Div 3",
            "progress": 0.62,
            "bg": "#FF9EB1",
        },
        {
            "platform": "GeeksforGeeks",
            "slug": "geeksforgeeks",
            "handle": "@satabdirath",
            "url": "https://www.geeksforgeeks.org/user/satabdirath/",
            "metric": "185+",
            "sub": "Coding Score · Practice",
            "badge": "Streak",
            "progress": 0.72,
            "bg": "#8FD694",
        },
        {
            "platform": "HackerRank",
            "slug": "hackerrank",
            "handle": "@satabdirath",
            "url": "https://www.hackerrank.com/profile/satabdirath",
            "metric": "5★",
            "sub": "SQL & Problem Solving",
            "badge": "Gold",
            "progress": 0.85,
            "bg": "#FFD45C",
        },
    ],
    "projects": [
        {
            "name": "laundry_management_system",
            "url": "https://github.com/satabdirath/laundry_management_system",
            "description": "End-to-end laundry order, billing & workflow tracking platform built with modular PHP & MySQL.",
            "language": "PHP",
            "lang_color": "#777BB4",
            "tech": ["php", "mysql", "bootstrap", "javascript"],
            "stars": 7,
            "bg": "#FF8A3D",
        },
        {
            "name": "NGO-webiste-with-stripe-payment",
            "url": "https://github.com/satabdirath/NGO-webiste-with-stripe-payment",
            "description": "Non-profit campaign & donation portal featuring secure Stripe payment gateway checkout.",
            "language": "CSS",
            "lang_color": "#563D7C",
            "tech": ["html5", "css", "stripe", "javascript"],
            "stars": 1,
            "bg": "#FF9EB1",
        },
        {
            "name": "movie-discovery",
            "url": "https://github.com/satabdirath/movie-discovery",
            "description": "Interactive movie search and discovery web app with dynamic filtering, ratings & watchlists.",
            "language": "JavaScript",
            "lang_color": "#F1E05A",
            "tech": ["javascript", "react", "html5", "css"],
            "stars": 1,
            "bg": "#8FD694",
        },
        {
            "name": "contact_manager",
            "url": "https://github.com/satabdirath/contact_manager",
            "description": "Structured contact directory & CRUD workflow built with Laravel Blade views and relational SQL.",
            "language": "Blade",
            "lang_color": "#F7523F",
            "tech": ["laravel", "php", "mysql", "tailwindcss"],
            "stars": 0,
            "bg": "#FFD45C",
        },
    ],
    "links": [
        {"label": "GitHub", "slug": "github", "url": "https://github.com/satabdirath", "accent": "#FF8A3D"},
        {"label": "Email", "slug": "gmail", "url": "mailto:satabdirath2000@gmail.com", "accent": "#FF9EB1"},
        {"label": "LinkedIn", "slug": "linkedin", "url": "https://www.linkedin.com/in/satabdirath", "accent": "#FFD45C"},
        {"label": "LeetCode", "slug": "leetcode", "url": "https://leetcode.com/u/satabdirath/", "accent": "#FF8A3D"},
        {"label": "CodeChef", "slug": "codechef", "url": "https://www.codechef.com/users/satabdirath", "accent": "#FF9EB1"},
        {"label": "GeeksforGeeks", "slug": "geeksforgeeks", "url": "https://www.geeksforgeeks.org/user/satabdirath/", "accent": "#8FD694"},
        {"label": "HackerRank", "slug": "hackerrank", "url": "https://www.hackerrank.com/profile/satabdirath", "accent": "#8FD694"},
    ],
    "footer_text": "Thanks for stopping by — let's build something that scales.",
}

# Palette constants (no purple or cyan neon anywhere)
PALETTE = {
    "bg": "#0F1012",
    "surface": "#16181C",
    "surface_alt": "#1D2026",
    "border": "#26292E",
    "text": "#F3EEE6",
    "muted": "#A29C94",
    "tangerine": "#FF8A3D",
    "butter": "#FFD45C",
    "sage": "#8FD694",
    "blush": "#FF9EB1",
    "heat": ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"],
}


# ---------------------------------------------------------------------------
# Font Measurement & Per-Card WOFF Subsetting
# ---------------------------------------------------------------------------
class FontBank:
    """Loads local WOFF fonts, measures text via hmtx, and subsets per card."""

    FONT_SPECS = {
        "bricolage-500": ("Bricolage Grotesque", 500, "bricolage-grotesque-latin-500-normal.woff"),
        "bricolage-700": ("Bricolage Grotesque", 700, "bricolage-grotesque-latin-700-normal.woff"),
        "bricolage-800": ("Bricolage Grotesque", 800, "bricolage-grotesque-latin-800-normal.woff"),
        "mono-400": ("Fragment Mono", 400, "fragment-mono-latin-400-normal.woff"),
    }

    def __init__(self) -> None:
        self.raw_bytes: dict[str, bytes] = {}
        self.metrics: dict[str, tuple[dict[int, str], Any, int]] = {}
        for key, (_, _, filename) in self.FONT_SPECS.items():
            raw = (FONTS_DIR / filename).read_bytes()
            self.raw_bytes[key] = raw
            tt = TTFont(io.BytesIO(raw))
            self.metrics[key] = (tt.getBestCmap() or {}, tt["hmtx"], tt["head"].unitsPerEm)

    def measure(self, text: str, font_key: str, size_px: float) -> float:
        """Exact advance width in pixels from the font's hmtx table."""
        cmap, hmtx, upm = self.metrics[font_key]
        fallback_glyph = cmap.get(ord(" ")) or next(iter(cmap.values()))
        total_units = 0
        for ch in text:
            gname = cmap.get(ord(ch), fallback_glyph)
            total_units += hmtx[gname][0]
        return total_units * size_px / upm

    def wrap_lines(self, text: str, font_key: str, size_px: float, max_width: float, max_lines: int = 2) -> list[str]:
        """Word-wrap text using exact hmtx advance widths."""
        words = text.split()
        if not words:
            return [""]
        lines: list[str] = []
        cur = words[0]
        for w in words[1:]:
            candidate = f"{cur} {w}"
            if self.measure(candidate, font_key, size_px) <= max_width:
                cur = candidate
            else:
                lines.append(cur)
                cur = w
                if len(lines) == max_lines - 1:
                    break
        # Append remaining words if we exited early at max_lines - 1
        consumed = sum(len(ln.split()) for ln in lines)
        rest_words = words[consumed:]
        last = " ".join(rest_words)
        while self.measure(last, font_key, size_px) > max_width and len(last) > 4:
            last = last[:-4].rstrip() + "..."
        lines.append(last)
        return lines[:max_lines]

    def build_font_face_css(self, used_chars: dict[str, set[str]]) -> str:
        """Subset each used font weight to exact characters and emit @font-face rules."""
        rules: list[str] = []
        for key, chars in used_chars.items():
            if not chars:
                continue
            family, weight, _ = self.FONT_SPECS[key]
            text_payload = "".join(sorted(chars | {" "}))
            tt = TTFont(io.BytesIO(self.raw_bytes[key]))
            opts = Options(flavor="woff", layout_features=["*"], name_IDs=["*"])
            subsetter = Subsetter(opts)
            subsetter.populate(text=text_payload)
            subsetter.subset(tt)
            buf = io.BytesIO()
            tt.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            rules.append(
                f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;"
                f"src:url('data:font/woff;base64,{b64}') format('woff');}}"
            )
        return "\n".join(rules)


# ---------------------------------------------------------------------------
# Color & Icon Utilities
# ---------------------------------------------------------------------------
def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def darken_for_cream(hex_color: str) -> str:
    """Darken very light brand colors so icons stay crisp on cream 3D spheres."""
    r, g, b = hex_to_rgb(hex_color)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    if lum > 0.60:
        factor = 0.48 if lum > 0.78 else 0.62
        return rgb_to_hex(int(r * factor), int(g * factor), int(b * factor))
    if lum < 0.06:
        return "#1E2025"
    return f"#{hex_color.lstrip('#').upper()}"


def shade_hex(hex_color: str, factor: float) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return rgb_to_hex(int(r * factor), int(g * factor), int(b * factor))


def esc(val: Any) -> str:
    """Escape XML special characters including &."""
    return html.escape(str(val), quote=True)


def load_icons() -> dict[str, dict[str, str]]:
    return json.loads(ICONS_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# GitHub Data Fetching (GraphQL + Achievements Scraper + Sample Fallback)
# ---------------------------------------------------------------------------
def _http_request(url: str, data: bytes | None = None, headers: dict[str, str] | None = None, timeout: int = 15) -> bytes:
    hdrs = {"User-Agent": "satabdirath-profile-renderer"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_avatar_and_tiles(username: str, avatar_url: str | None = None) -> tuple[str, list[dict[str, Any]], bool]:
    """Fetch GitHub avatar, encode JPEG data URI, and sample ~450 circular color tiles."""
    url = avatar_url or f"https://avatars.githubusercontent.com/{username}?s=400"
    is_sample = False
    try:
        if FORCE_SAMPLE:
            raise RuntimeError("Forced sample mode")
        raw = _http_request(url, timeout=15)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        is_sample = True
        img = Image.new("RGB", (240, 240), (24, 26, 30))
        draw = ImageDraw.Draw(img)
        for y in range(240):
            for x in range(240):
                dx, dy = (x - 120) / 120.0, (y - 120) / 120.0
                d = math.hypot(dx, dy)
                r = int(max(20, min(255, 255 - d * 170 + 40 * math.sin(x * 0.05))))
                g = int(max(20, min(255, 165 - d * 95 + 35 * math.cos(y * 0.05))))
                b = int(max(20, min(255, 105 + 45 * math.sin((x + y) * 0.04))))
                draw.point((x, y), fill=(r, g, b))

    img_resized = img.resize((240, 240), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img_resized.save(buf, format="JPEG", quality=88, optimize=True)
    avatar_b64 = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    # Sample 24x24 grid -> keep circular core (~444-456 tiles)
    small = img_resized.resize((24, 24), Image.Resampling.BOX)
    rng = random.Random(42)
    tiles: list[dict[str, Any]] = []
    center = 11.5
    for gy in range(24):
        for gx in range(24):
            dist = math.hypot(gx - center, gy - center)
            if dist <= 11.95:
                r, g, b = small.getpixel((gx, gy))
                angle = rng.uniform(0, math.tau)
                spread = rng.uniform(75, 175)
                tiles.append({
                    "gx": gx,
                    "gy": gy,
                    "color": rgb_to_hex(r, g, b),
                    "dx": round(math.cos(angle) * spread, 1),
                    "dy": round(math.sin(angle) * spread, 1),
                    "rot": round(rng.uniform(-190, 190), 1),
                    "delay": round((dist / 12.0) * 0.55 + rng.uniform(0.0, 0.35), 2),
                })
    return avatar_b64, tiles, is_sample


def fetch_achievements(username: str) -> list[dict[str, Any]]:
    """Scrape unlocked GitHub achievements and tiers from github.com/USER?tab=achievements."""
    try:
        if FORCE_SAMPLE:
            raise RuntimeError("Forced sample")
        raw = _http_request(f"https://github.com/{username}?tab=achievements", timeout=15).decode("utf-8", "ignore")
        pattern = re.compile(
            r'achievement-badge-card[\s\S]{0,450}?<h3[^>]*>\s*([^<\n]+?)\s*</h3>'
            r'(?:[\s\S]{0,180}?achievement-tier-label[^>]*>\s*([^<\n]+?)\s*</span>)?'
        )
        found: list[dict[str, Any]] = []
        seen: set[str] = set()
        for title, tier in pattern.findall(raw):
            clean = title.strip()
            if clean and clean not in seen:
                seen.add(clean)
                found.append({"name": clean, "tier": tier.strip() if tier else "", "earned": True})
        if found:
            return found
    except Exception:
        pass
    return [
        {"name": "Pull Shark", "tier": "", "earned": True},
        {"name": "YOLO", "tier": "", "earned": True},
    ]


def _sample_calendar(today: dt.date) -> list[list[dict[str, Any]]]:
    """Generate deterministic sample 53x7 contribution weeks when offline."""
    rng = random.Random(2026)
    start = today - dt.timedelta(days=today.weekday() + 1) - dt.timedelta(weeks=52)
    weeks: list[list[dict[str, Any]]] = []
    for w in range(53):
        days = []
        for d in range(7):
            cur = start + dt.timedelta(days=w * 7 + d)
            if cur > today:
                continue
            roll = rng.random()
            if roll < 0.42:
                cnt, lvl = 0, 0
            elif roll < 0.68:
                cnt, lvl = rng.randint(1, 3), 1
            elif roll < 0.85:
                cnt, lvl = rng.randint(4, 6), 2
            elif roll < 0.95:
                cnt, lvl = rng.randint(7, 10), 3
            else:
                cnt, lvl = rng.randint(11, 16), 4
            days.append({"date": cur.isoformat(), "count": cnt, "level": lvl})
        weeks.append(days)
    return weeks


def _parse_public_contributions_html(username: str) -> tuple[list[list[dict[str, Any]]], int] | None:
    """Fallback parser for github.com/users/USER/contributions when GITHUB_TOKEN is absent."""
    try:
        raw = _http_request(f"https://github.com/users/{username}/contributions", timeout=15).decode("utf-8", "ignore")
        tooltips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', raw))
        day_matches = re.findall(
            r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-(\d+)-(\d+))"[^>]*data-level="(\d+)"',
            raw,
        )
        if not day_matches:
            day_matches = re.findall(
                r'id="(contribution-day-component-(\d+)-(\d+))"[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d+)"',
                raw,
            )
            norm = [(d, cid, r, c, lvl) for (cid, r, c, d, lvl) in day_matches]
        else:
            norm = day_matches

        if not norm:
            return None

        grid: dict[int, dict[int, dict[str, Any]]] = {}
        total = 0
        for date_str, cid, row_s, col_s, lvl_s in norm:
            tip = tooltips.get(cid, "")
            m_cnt = re.search(r"(\d+)\s+contribution", tip)
            cnt = int(m_cnt.group(1)) if m_cnt else (0 if int(lvl_s) == 0 else int(lvl_s) * 2)
            col_i, row_i, lvl_i = int(col_s), int(row_s), int(lvl_s)
            grid.setdefault(col_i, {})[row_i] = {"date": date_str, "count": cnt, "level": lvl_i}
            total += cnt

        m_tot = re.search(r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year", raw)
        if m_tot:
            total = int(m_tot.group(1).replace(",", ""))

        weeks: list[list[dict[str, Any]]] = []
        for c in sorted(grid.keys()):
            col_days = [grid[c][r] for r in sorted(grid[c].keys())]
            weeks.append(col_days)
        return weeks, total
    except Exception:
        return None


def fetch_github_data(username: str) -> dict[str, Any]:
    """Fetch live stats from GitHub GraphQL API, falling back to public REST or sample data."""
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    today = dt.date.today()

    if token and not FORCE_SAMPLE:
        query = """
        query($login: String!) {
          user(login: $login) {
            name
            bio
            location
            company
            avatarUrl
            createdAt
            followers { totalCount }
            pullRequests(states: [OPEN, CLOSED, MERGED]) { totalCount }
            issues { totalCount }
            repositoriesContributedTo(contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) { totalCount }
            repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
              totalCount
              nodes {
                name
                description
                url
                stargazerCount
                forkCount
                primaryLanguage { name color }
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name color } }
                }
              }
            }
            contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
              totalIssueContributions
              totalRepositoryContributions
              restrictedContributionsCount
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                    contributionLevel
                  }
                }
              }
            }
          }
        }
        """
        try:
            payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
            raw = _http_request(
                "https://api.github.com/graphql",
                data=payload,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                timeout=20,
            )
            res = json.loads(raw.decode("utf-8"))
            u = res["data"]["user"]
            cal = u["contributionsCollection"]["contributionCalendar"]
            lvl_map = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
            weeks: list[list[dict[str, Any]]] = []
            for w in cal["weeks"]:
                days = []
                for d in w["contributionDays"]:
                    days.append({
                        "date": d["date"],
                        "count": d["contributionCount"],
                        "level": lvl_map.get(d["contributionLevel"], 0),
                    })
                weeks.append(days)

            lang_bytes: dict[str, dict[str, Any]] = {}
            total_stars = 0
            for repo in u["repositories"]["nodes"]:
                total_stars += repo.get("stargazerCount", 0)
                for edge in repo.get("languages", {}).get("edges", []):
                    lname = edge["node"]["name"]
                    lcol = edge["node"].get("color") or "#FF8A3D"
                    lang_bytes.setdefault(lname, {"bytes": 0, "color": lcol})
                    lang_bytes[lname]["bytes"] += edge["size"]

            created = dt.date.fromisoformat(u["createdAt"][:10])
            years = max(1, (today - created).days // 365)
            avatar_b64, tiles, _ = fetch_avatar_and_tiles(username, u.get("avatarUrl"))
            achievements = fetch_achievements(username)
            cc = u["contributionsCollection"]
            return {
                "data_source": "github-graphql",
                "username": username,
                "name": PROFILE["name"] or u.get("name") or username,
                "location": PROFILE["location"] or u.get("location") or "",
                "company": PROFILE["company"] or (u.get("company") or "").lstrip("@"),
                "created_at": created.isoformat(),
                "years": years,
                "followers": u["followers"]["totalCount"],
                "repos": u["repositories"]["totalCount"],
                "stars": total_stars,
                "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
                "prs": max(u["pullRequests"]["totalCount"], cc["totalPullRequestContributions"]),
                "issues": max(u["issues"]["totalCount"], cc["totalIssueContributions"]),
                "contributed_to": u["repositoriesContributedTo"]["totalCount"],
                "yearly_contributions": cal["totalContributions"],
                "weeks": weeks,
                "languages": lang_bytes,
                "avatar_b64": avatar_b64,
                "avatar_tiles": tiles,
                "achievements": achievements,
            }
        except Exception as exc:
            print(f"[warn] GraphQL fetch failed ({exc}); falling back...")

    # Try public REST + contributions HTML when GITHUB_TOKEN isn't set
    if not FORCE_SAMPLE:
        try:
            u = json.loads(_http_request(f"https://api.github.com/users/{username}", timeout=15).decode("utf-8"))
            repos = json.loads(
                _http_request(f"https://api.github.com/users/{username}/repos?per_page=100", timeout=15).decode("utf-8")
            )
            total_stars = sum(r.get("stargazers_count", 0) for r in repos)
            lang_bytes: dict[str, dict[str, Any]] = {}
            lang_palette = {
                "PHP": "#FF8A3D",
                "Blade": "#FFD45C",
                "HTML": "#FF9EB1",
                "CSS": "#8FD694",
                "JavaScript": "#E5B94E",
                "Python": "#6AA874",
                "TypeScript": "#D97C54",
            }
            for r in repos:
                if r.get("fork"):
                    continue
                try:
                    lmap = json.loads(_http_request(r["languages_url"], timeout=10).decode("utf-8"))
                    for lname, lsz in lmap.items():
                        lang_bytes.setdefault(lname, {"bytes": 0, "color": lang_palette.get(lname, "#A29C94")})
                        lang_bytes[lname]["bytes"] += int(lsz)
                except Exception:
                    pass

            contrib_parsed = _parse_public_contributions_html(username)
            if contrib_parsed:
                weeks, yearly_total = contrib_parsed
            else:
                weeks = _sample_calendar(today)
                yearly_total = sum(d["count"] for w in weeks for d in w)

            # Query public PR/issue search counts
            prs_count, issues_count = 4, 2
            try:
                pr_res = json.loads(
                    _http_request(f"https://api.github.com/search/issues?q=author:{username}+type:pr", timeout=10).decode("utf-8")
                )
                prs_count = int(pr_res.get("total_count", prs_count))
                is_res = json.loads(
                    _http_request(f"https://api.github.com/search/issues?q=author:{username}+type:issue", timeout=10).decode("utf-8")
                )
                issues_count = int(is_res.get("total_count", issues_count))
            except Exception:
                pass

            created = dt.date.fromisoformat(u["created_at"][:10])
            years = max(1, (today - created).days // 365)
            avatar_b64, tiles, _ = fetch_avatar_and_tiles(username, u.get("avatar_url"))
            achievements = fetch_achievements(username)
            return {
                "data_source": "public-rest",
                "username": username,
                "name": PROFILE["name"],
                "location": PROFILE["location"],
                "company": PROFILE["company"],
                "created_at": created.isoformat(),
                "years": years,
                "followers": u.get("followers", 0),
                "repos": u.get("public_repos", len(repos)),
                "stars": total_stars,
                "commits": yearly_total,
                "prs": prs_count,
                "issues": issues_count,
                "contributed_to": max(2, min(len(repos), 4)),
                "yearly_contributions": yearly_total,
                "weeks": weeks,
                "languages": lang_bytes,
                "avatar_b64": avatar_b64,
                "avatar_tiles": tiles,
                "achievements": achievements,
            }
        except Exception as exc:
            print(f"[warn] Public REST fetch failed ({exc}); using sample data...")

    # Clearly labelled sample fallback
    weeks = _sample_calendar(today)
    yearly_total = sum(d["count"] for w in weeks for d in w)
    avatar_b64, tiles, _ = fetch_avatar_and_tiles(username)
    return {
        "data_source": "sample",
        "username": username,
        "name": PROFILE["name"],
        "location": PROFILE["location"],
        "company": PROFILE["company"],
        "created_at": "2020-11-20",
        "years": 6,
        "followers": 24,
        "repos": 10,
        "stars": 9,
        "commits": yearly_total,
        "prs": 18,
        "issues": 11,
        "contributed_to": 5,
        "yearly_contributions": yearly_total,
        "weeks": weeks,
        "languages": {
            "PHP": {"bytes": 223776, "color": "#FF8A3D"},
            "Blade": {"bytes": 216930, "color": "#FFD45C"},
            "HTML": {"bytes": 184780, "color": "#FF9EB1"},
            "CSS": {"bytes": 131635, "color": "#8FD694"},
            "JavaScript": {"bytes": 40800, "color": "#D4A43A"},
        },
        "avatar_b64": avatar_b64,
        "avatar_tiles": tiles,
        "achievements": [
            {"name": "Pull Shark", "tier": "x2", "earned": True},
            {"name": "YOLO", "tier": "", "earned": True},
        ],
    }


def compute_streaks(weeks: list[list[dict[str, Any]]]) -> dict[str, Any]:
    """Compute total contributions, current streak, longest streak, and date ranges."""
    flat = sorted((d for w in weeks for d in w), key=lambda x: x["date"])
    if not flat:
        return {
            "total": 0, "range_total": "—",
            "current": 0, "current_range": "No active streak",
            "longest": 0, "longest_range": "—",
        }
    total = sum(d["count"] for d in flat)
    fmt = lambda s: dt.date.fromisoformat(s).strftime("%b %d, %Y")
    fmt_short = lambda s: dt.date.fromisoformat(s).strftime("%b %d")
    range_total = f"{fmt(flat[0]['date'])} – {fmt(flat[-1]['date'])}"

    longest = 0
    long_start = long_end = flat[0]["date"]
    cur = 0
    cur_start = flat[0]["date"]
    for d in flat:
        if d["count"] > 0:
            if cur == 0:
                cur_start = d["date"]
            cur += 1
            if cur >= longest:
                longest = cur
                long_start = cur_start
                long_end = d["date"]
        else:
            cur = 0

    # Current streak: allow today == 0 if yesterday > 0
    idx = len(flat) - 1
    if idx >= 0 and flat[idx]["count"] == 0 and idx > 0 and flat[idx - 1]["count"] > 0:
        idx -= 1
    current = 0
    end_date = flat[idx]["date"]
    start_date = end_date
    while idx >= 0 and flat[idx]["count"] > 0:
        current += 1
        start_date = flat[idx]["date"]
        idx -= 1

    current_range = f"{fmt_short(start_date)} – {fmt_short(end_date)}" if current > 0 else "Ready for today's commit"
    longest_range = f"{fmt_short(long_start)} – {fmt_short(long_end)}" if longest > 0 else "—"
    return {
        "total": total,
        "range_total": range_total,
        "current": current,
        "current_range": current_range,
        "longest": longest,
        "longest_range": longest_range,
    }


# ---------------------------------------------------------------------------
# SVG Card Builder
# ---------------------------------------------------------------------------
class SvgCard:
    """Helper for building sandbox-safe, font-subsetted, XML-validated SVG cards."""

    def __init__(self, width: int, height: int, fonts: FontBank, radius: int = 18,
                 bg: str = PALETTE["bg"], border: str = PALETTE["border"]) -> None:
        self.width = width
        self.height = height
        self.fonts = fonts
        self.radius = radius
        self.bg = bg
        self.border = border
        self.used_chars: dict[str, set[str]] = {k: set() for k in fonts.FONT_SPECS}
        self.defs: list[str] = []
        self.styles: list[str] = []
        self.body: list[str] = []

    def track(self, text: str, font_key: str) -> str:
        self.used_chars[font_key].update(text)
        return esc(text)

    def measure(self, text: str, font_key: str, size_px: float) -> float:
        return self.fonts.measure(text, font_key, size_px)

    def text(
        self,
        x: float,
        y: float,
        content: str,
        font_key: str = "bricolage-500",
        size: float = 14,
        fill: str = PALETTE["text"],
        anchor: str = "start",
        extra: str = "",
    ) -> str:
        family, weight, _ = self.fonts.FONT_SPECS[font_key]
        safe = self.track(content, font_key)
        anchor_attr = f' text-anchor="{anchor}"' if anchor != "start" else ""
        extra_attr = f" {extra}" if extra else ""
        return (
            f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-family="\'{family}\', sans-serif" '
            f'font-weight="{weight}" font-size="{size}"{anchor_attr}{extra_attr}>{safe}</text>'
        )

    def add_sample_badge(self, data_source: str) -> None:
        if data_source == "github-graphql":
            return
        label = "SAMPLE DATA" if data_source == "sample" else "PUBLIC SNAPSHOT"
        w = self.measure(label, "mono-400", 10) + 18
        x = self.width - w - 16
        y = 14
        self.body.append(
            f'<g opacity="0.88">'
            f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="20" rx="10" fill="#1D2026" stroke="#FF8A3D" stroke-width="1"/>'
            + self.text(x + w / 2, y + 13.5, label, "mono-400", 10, "#FF8A3D", anchor="middle")
            + "</g>"
        )

    def to_xml(self) -> str:
        font_css = self.fonts.build_font_face_css(self.used_chars)
        reduced_motion_css = (
            "@media (prefers-reduced-motion: reduce){"
            "*,*::before,*::after{animation:none !important;transition:none !important;}"
            ".anim-only{display:none !important;}"
            ".static-show{opacity:1 !important;transform:none !important;}"
            "}"
        )
        all_css = "\n".join([font_css] + ([] if STATIC_MODE else self.styles) + [reduced_motion_css])
        defs_xml = "\n".join(self.defs)
        body_xml = "\n".join(self.body)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}" fill="none">\n'
            f'<defs>\n{defs_xml}\n'
            f'<clipPath id="card-clip"><rect x="0.75" y="0.75" width="{self.width - 1.5}" height="{self.height - 1.5}" rx="{self.radius}"/></clipPath>\n'
            f'</defs>\n'
            f'<style><![CDATA[\n{all_css}\n]]></style>\n'
            f'<g clip-path="url(#card-clip)">\n'
            f'<rect x="0" y="0" width="{self.width}" height="{self.height}" rx="{self.radius}" fill="{self.bg}"/>\n'
            f'{body_xml}\n'
            f'</g>\n'
            f'<rect x="0.75" y="0.75" width="{self.width - 1.5}" height="{self.height - 1.5}" rx="{self.radius}" '
            f'stroke="{self.border}" stroke-width="1.5" fill="none"/>\n'
            f'</svg>\n'
        )
        # Validate strict XML well-formedness (catches any unescaped &)
        ET.fromstring(svg.encode("utf-8"))
        return svg


# ---------------------------------------------------------------------------
# Card 1: Header
# ---------------------------------------------------------------------------
def render_header(data: dict[str, Any], fonts: FontBank, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 450, fonts)
    cx, cy = 228.0, 225.0
    av_r = 104.0

    card.defs.append(
        f'<clipPath id="avatar-circle"><circle cx="{cx}" cy="{cy}" r="{av_r}"/></clipPath>'
        f'<linearGradient id="ring-grad" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="#FF8A3D"/><stop offset="50%" stop-color="#FFD45C"/><stop offset="100%" stop-color="#8FD694"/>'
        f'</linearGradient>'
        f'<linearGradient id="scan-grad" x1="0%" y1="0%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
        f'<stop offset="50%" stop-color="#FFD45C" stop-opacity="0.45"/>'
        f'<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        f'</linearGradient>'
    )

    if not STATIC_MODE:
        card.styles.append(
            "@keyframes tileAssemble{"
            "0%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.25);}"
            "14%{opacity:1;transform:translate(0px,0px) rotate(0deg) scale(1);}"
            "21%{opacity:1;transform:translate(0px,0px) rotate(0deg) scale(1);}"
            "26%{opacity:0;transform:translate(0px,0px) rotate(0deg) scale(1);}"
            "74%{opacity:0;transform:translate(0px,0px) rotate(0deg) scale(1);}"
            "79%{opacity:1;transform:translate(0px,0px) rotate(0deg) scale(1);}"
            "94%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.25);}"
            "100%{opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.25);}"
            "}"
            "@keyframes photoFade{"
            "0%,19%{opacity:0;}26%,74%{opacity:1;}81%,100%{opacity:0;}"
            "}"
            "@keyframes scanSweep{"
            "0%,29%{transform:translateX(-260px);opacity:0;}"
            "33%{opacity:1;}"
            "47%{transform:translateX(260px);opacity:1;}"
            "51%,100%{transform:translateX(260px);opacity:0;}"
            "}"
            "@keyframes statusPulse{0%,100%{opacity:1;transform:scale(1);}50%{opacity:0.45;transform:scale(1.35);}}"
            "@keyframes cursorBlink{0%,49%{opacity:1;}50%,100%{opacity:0;}}"
            ".tile-px{transform-box:fill-box;transform-origin:center;animation:tileAssemble 14s cubic-bezier(0.22,1,0.36,1) infinite;}"
            ".real-photo{animation:photoFade 14s ease-in-out infinite;}"
            ".scan-beam{animation:scanSweep 14s ease-in-out infinite;}"
            ".dot-pulse{transform-box:fill-box;transform-origin:center;animation:statusPulse 2.2s ease-in-out infinite;}"
            ".tw-cursor{animation:cursorBlink 0.9s steps(1) infinite;}"
        )

    # Subtle ambient glow behind avatar
    card.body.append(f'<circle cx="{cx}" cy="{cy}" r="185" fill="#FF8A3D" opacity="0.04"/>')

    # 1. Halo of 52 radial bars showing weekly contributions in heat colors
    weeks = data["weeks"][-52:]
    while len(weeks) < 52:
        weeks.insert(0, [])
    weekly_totals = [sum(d["count"] for d in w) for w in weeks]
    max_w = max(max(weekly_totals), 1)
    heat = PALETTE["heat"]
    halo_parts = ['<g opacity="0.92">']
    for i, w_cnt in enumerate(weekly_totals):
        ang = -math.pi / 2 + (i / 52.0) * math.tau
        ratio = w_cnt / max_w
        if w_cnt == 0:
            col, bar_len = heat[0], 5.0
        elif ratio < 0.22:
            col, bar_len = heat[1], 8.0 + ratio * 22.0
        elif ratio < 0.44:
            col, bar_len = heat[2], 12.0 + ratio * 24.0
        elif ratio < 0.68:
            col, bar_len = heat[3], 15.0 + ratio * 26.0
        elif ratio < 0.88:
            col, bar_len = heat[4], 18.0 + ratio * 28.0
        else:
            col, bar_len = heat[5], 22.0 + ratio * 28.0
        r1 = 128.0
        r2 = r1 + bar_len
        x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        x2, y2 = cx + math.cos(ang) * r2, cy + math.sin(ang) * r2
        halo_parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="3.6" stroke-linecap="round"/>'
        )
    halo_parts.append("</g>")
    card.body.append("\n".join(halo_parts))

    # 2. Spinning tangerine-butter-sage gradient ring
    spin_anim = (
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" '
        f'dur="12s" repeatCount="indefinite"/>' if not STATIC_MODE else ""
    )
    card.body.append(
        f'<g>'
        f'<circle cx="{cx}" cy="{cy}" r="118" stroke="url(#ring-grad)" stroke-width="4" '
        f'stroke-dasharray="580 165" stroke-linecap="round" fill="none">{spin_anim}</circle>'
        f'<circle cx="{cx}" cy="{cy}" r="110" stroke="#26292E" stroke-width="1.5" fill="#16181C"/>'
        f'</g>'
    )

    # 3. Circular avatar: ~450 tiles + real photo cross-fade + light scan sweep
    tile_size = (2.0 * av_r) / 24.0
    x_start, y_start = cx - av_r, cy - av_r
    tile_elems = []
    if not STATIC_MODE:
        for t in data["avatar_tiles"]:
            tx = x_start + t["gx"] * tile_size
            ty = y_start + t["gy"] * tile_size
            tile_elems.append(
                f'<rect class="tile-px anim-only" x="{tx:.1f}" y="{ty:.1f}" '
                f'width="{tile_size + 0.4:.1f}" height="{tile_size + 0.4:.1f}" rx="1.2" fill="{t["color"]}" '
                f'style="--dx:{t["dx"]}px;--dy:{t["dy"]}px;--r:{t["rot"]}deg;animation-delay:{t["delay"]}s"/>'
            )

    photo_cls = "real-photo static-show" if not STATIC_MODE else "static-show"
    scan_el = (
        f'<rect class="scan-beam anim-only" x="{cx - av_r - 30:.1f}" y="{cy - av_r:.1f}" '
        f'width="54" height="{av_r * 2:.1f}" fill="url(#scan-grad)" transform="skewX(-18)"/>'
        if not STATIC_MODE else ""
    )
    card.body.append(
        f'<g clip-path="url(#avatar-circle)">'
        f'<rect x="{x_start:.1f}" y="{y_start:.1f}" width="{av_r*2:.1f}" height="{av_r*2:.1f}" fill="#14161A"/>'
        f'<image class="{photo_cls}" href="{data["avatar_b64"]}" x="{x_start:.1f}" y="{y_start:.1f}" '
        f'width="{av_r*2:.1f}" height="{av_r*2:.1f}" preserveAspectRatio="xMidYMid slice"/>'
        + "\n".join(tile_elems)
        + scan_el
        + "</g>"
    )

    # 4. 8 tech logos orbiting on a dashed circle
    orbit_r = 184.0
    card.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{orbit_r}" stroke="#2D3138" stroke-width="1.3" stroke-dasharray="5 7" fill="none"/>'
    )
    orbit_slugs = ["php", "laravel", "mysql", "python", "fastapi", "nodedotjs", "react", "docker"]
    orbit_items = []
    for idx, slug in enumerate(orbit_slugs):
        ang = (idx / len(orbit_slugs)) * math.tau
        ox = cx + math.cos(ang) * orbit_r
        oy = cy + math.sin(ang) * orbit_r
        ic = icons[slug]
        col = darken_for_cream(ic["hex"]) if False else f"#{ic['hex']}"
        # Brighten dark icons for dark badge
        r, g, b = hex_to_rgb(ic["hex"])
        if (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0 < 0.22:
            col = "#F3EEE6"
        counter_rot = (
            f'<animateTransform attributeName="transform" type="rotate" from="360 {ox:.1f} {oy:.1f}" '
            f'to="0 {ox:.1f} {oy:.1f}" dur="36s" repeatCount="indefinite"/>' if not STATIC_MODE else ""
        )
        orbit_items.append(
            f'<g>{counter_rot}'
            f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="16" fill="#16181C" stroke="#2D3138" stroke-width="1.2"/>'
            f'<g transform="translate({ox - 9:.1f},{oy - 9:.1f}) scale(0.75)">'
            f'<path d="{ic["path"]}" fill="{col}"/></g></g>'
        )
    orbit_anim = (
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" '
        f'to="360 {cx} {cy}" dur="36s" repeatCount="indefinite"/>' if not STATIC_MODE else ""
    )
    card.body.append(f'<g>{orbit_anim}' + "\n".join(orbit_items) + "</g>")

    # 5. Small status bubble centered on bottom avatar rim (inside orbit_r)
    st_text = PROFILE["status"]
    st_w = card.measure(st_text, "mono-400", 11) + 34
    st_x = cx - st_w / 2.0
    st_y = cy + 92
    card.body.append(
        f'<g>'
        f'<rect x="{st_x:.1f}" y="{st_y:.1f}" width="{st_w:.1f}" height="26" rx="13" fill="#16181C" stroke="#26292E" stroke-width="1.3"/>'
        f'<circle class="dot-pulse" cx="{st_x + 14:.1f}" cy="{st_y + 13:.1f}" r="4.5" fill="#8FD694"/>'
        + card.text(st_x + 25, st_y + 16.8, st_text, "mono-400", 11, "#F3EEE6")
        + "</g>"
    )

    # 6. Right side: ~/github $ whoami, Name at 70px, Typewriter cycling 4 roles, info lines, 4 metric pills
    rx = 468.0
    card.body.append(card.text(rx, 72, "~/github $ whoami", "mono-400", 15, "#FF8A3D"))
    card.body.append(card.text(rx, 146, data["name"], "bricolage-800", 70, "#F3EEE6"))

    # Typewriter bar cycling 4 roles with tangerine block cursor
    tw_y = 172.0
    tw_font = "mono-400"
    tw_size = 17.5
    char_w = card.measure("M", tw_font, tw_size)
    roles = PROFILE["roles"]
    if STATIC_MODE:
        r0 = roles[0]
        rw = card.measure(r0, tw_font, tw_size)
        card.body.append(
            f'<rect x="{rx:.1f}" y="{tw_y:.1f}" width="760" height="36" rx="8" fill="#16181C" stroke="#26292E" stroke-width="1"/>'
            + card.text(rx + 14, tw_y + 23.5, r0, tw_font, tw_size, "#FFD45C")
            + f'<rect x="{rx + 18 + rw:.1f}" y="{tw_y + 9:.1f}" width="10" height="19" rx="1.5" fill="#FF8A3D"/>'
        )
    else:
        card.body.append(
            f'<rect x="{rx:.1f}" y="{tw_y:.1f}" width="760" height="36" rx="8" fill="#16181C" stroke="#26292E" stroke-width="1"/>'
        )
        # 16s loop -> 4s per role
        for idx, role in enumerate(roles):
            n_chars = len(role)
            full_w = n_chars * char_w
            t0 = idx * 0.25
            t_in = t0 + 0.015
            t_typed = t0 + 0.11
            t_hold = t0 + 0.21
            t_out = t0 + 0.245
            clip_id = f"tw-clip-{idx}"
            card.defs.append(
                f'<clipPath id="{clip_id}">'
                f'<rect x="{rx + 14:.1f}" y="{tw_y:.1f}" width="0" height="36">'
                f'<animate attributeName="width" dur="16s" repeatCount="indefinite" calcMode="discrete" '
                f'keyTimes="{";".join(f"{t0 + (0.095 * k / n_chars):.4f}" if idx == 0 else f"{t0 + (0.095 * k / n_chars):.4f}" for k in range(n_chars + 1))};{t_hold:.4f};{t_out:.4f}" '
                f'values="{";".join(f"{k * char_w:.1f}" for k in range(n_chars + 1))};{full_w:.1f};0"/>'
                f'</rect></clipPath>'
            )
            op_kt = f"0;{t0:.4f};{t_in:.4f};{t_hold:.4f};{t_out:.4f};1" if t0 > 0 else f"0;{t_hold:.4f};{t_out:.4f};1"
            op_vals = "0;0;1;1;0;0" if t0 > 0 else "1;1;0;0"
            card.body.append(
                f'<g opacity="0">'
                f'<animate attributeName="opacity" dur="16s" repeatCount="indefinite" keyTimes="{op_kt}" values="{op_vals}"/>'
                f'<g clip-path="url(#{clip_id})">'
                + card.text(rx + 14, tw_y + 23.5, role, tw_font, tw_size, "#FFD45C")
                + "</g>"
                + f'<rect class="tw-cursor" x="{rx + 16:.1f}" y="{tw_y + 9:.1f}" width="10" height="19" rx="1.5" fill="#FF8A3D">'
                + f'<animate attributeName="x" dur="16s" repeatCount="indefinite" calcMode="discrete" '
                + f'keyTimes="{";".join(f"{t0 + (0.095 * k / n_chars):.4f}" for k in range(n_chars + 1))};{t_hold:.4f}" '
                + f'values="{";".join(f"{rx + 16 + k * char_w:.1f}" for k in range(n_chars + 1))};{rx + 16 + full_w:.1f}"/>'
                + "</rect></g>"
            )

    # Location, College, Learning lines with small drawn icons
    info_lines = [
        (
            f"{data['location']} · {data['company']}",
            "#FF8A3D",
            '<path d="M8 1.5C5.2 1.5 3 3.7 3 6.5c0 3.9 5 8 5 8s5-4.1 5-8c0-2.8-2.2-5-5-5zm0 6.8a1.8 1.8 0 1 1 0-3.6 1.8 1.8 0 0 1 0 3.6z"/>',
        ),
        (
            PROFILE["college"],
            "#FFD45C",
            '<path d="M8 2L1 5.5 8 9l5.7-2.85V11h1.3V5.5L8 2zm-4.2 6.2v3.3c0 1.4 1.9 2.5 4.2 2.5s4.2-1.1 4.2-2.5V8.2L8 10.3 3.8 8.2z"/>',
        ),
        (
            f"Learning: {PROFILE['learning']}",
            "#8FD694",
            '<path d="M8 1.2l1.7 4.1 4.3.4-3.3 2.8 1 4.3L8 10.5l-3.7 2.3 1-4.3L2 5.7l4.3-.4L8 1.2z"/>',
        ),
    ]
    for i, (line_txt, icon_col, icon_path) in enumerate(info_lines):
        ly = 236 + i * 31
        card.body.append(
            f'<g transform="translate({rx:.1f},{ly - 13:.1f})">{icon_path.replace("<path ", f"<path fill=\"{icon_col}\" ")}</g>'
            + card.text(rx + 26, ly, line_txt, "bricolage-500", 15, "#F3EEE6")
        )

    # Bottom metrics row: Followers, Stars, Repos, Yearly Contributions
    stats_row = [
        ("FOLLOWERS", str(data["followers"]), "#FF8A3D"),
        ("TOTAL STARS", str(data["stars"]), "#FFD45C"),
        ("PUBLIC REPOS", str(data["repos"]), "#8FD694"),
        ("YEARLY CONTRIBS", str(data["yearly_contributions"]), "#FF9EB1"),
    ]
    box_w, box_gap = 180.0, 13.0
    for i, (lbl, val, acc) in enumerate(stats_row):
        bx = rx + i * (box_w + box_gap)
        by = 342.0
        card.body.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{box_w}" height="74" rx="12" fill="#16181C" stroke="#26292E" stroke-width="1.2"/>'
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="4" height="74" rx="2" fill="{acc}"/>'
            + card.text(bx + 18, by + 36, val, "bricolage-800", 28, "#F3EEE6")
            + card.text(bx + 18, by + 58, lbl, "mono-400", 10.5, "#A29C94")
        )

    card.add_sample_badge(data["data_source"])
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 2: About (Chat App)
# ---------------------------------------------------------------------------
def render_about(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(1280, 560, fonts)
    card.defs.append('<clipPath id="mini-av"><circle cx="46" cy="36" r="19"/></clipPath>')

    if not STATIC_MODE:
        css_parts = [
            "@keyframes dotBounce{0%,60%,100%{transform:translateY(0);}30%{transform:translateY(-4px);}}",
            "@keyframes onlinePulse{0%,100%{opacity:1;}50%{opacity:0.45;}}",
            ".online-dot{animation:onlinePulse 2s ease-in-out infinite;}",
            ".td1{animation:dotBounce 0.9s ease-in-out infinite;}",
            ".td2{animation:dotBounce 0.9s ease-in-out 0.15s infinite;}",
            ".td3{animation:dotBounce 0.9s ease-in-out 0.3s infinite;}",
        ]
        # 22s loop across 8 bubbles: start immediately at 0.05s, each gets typing indicator for 0.65s
        for idx in range(8):
            t_start = 0.05 + idx * 1.65
            t_msg = t_start + 0.65
            p_start = t_start / 22.0 * 100.0
            p_in = (t_start + 0.10) / 22.0 * 100.0
            p_msg = t_msg / 22.0 * 100.0
            p_msg_in = (t_msg + 0.14) / 22.0 * 100.0
            css_parts.append(
                f"@keyframes typ{idx}{{0%,{p_start:.2f}%{{opacity:0;transform:scale(0.85);}}"
                f"{p_in:.2f}%,{p_msg - 0.3:.2f}%{{opacity:1;transform:scale(1);}}"
                f"{p_msg:.2f}%,100%{{opacity:0;transform:scale(0.85);}}}}"
                f"@keyframes msg{idx}{{0%,{p_msg:.2f}%{{opacity:0;transform:translateY(8px) scale(0.97);}}"
                f"{p_msg_in:.2f}%,92%{{opacity:1;transform:translateY(0) scale(1);}}"
                f"97%,100%{{opacity:0;transform:translateY(0) scale(1);}}}}"
                f".typ-{idx}{{transform-box:fill-box;transform-origin:center;animation:typ{idx} 22s ease-in-out infinite;}}"
                f".msg-{idx}{{transform-box:fill-box;transform-origin:center;animation:msg{idx} 22s ease-out infinite;}}"
            )
        card.styles.append("\n".join(css_parts))

    # Header bar
    card.body.append(
        '<rect x="0" y="0" width="1280" height="72" fill="#16181C"/>'
        '<line x1="0" y1="72" x2="1280" y2="72" stroke="#26292E" stroke-width="1.5"/>'
        f'<g clip-path="url(#mini-av)"><image href="{data["avatar_b64"]}" x="27" y="17" width="38" height="38" preserveAspectRatio="xMidYMid slice"/></g>'
        '<circle cx="46" cy="36" r="19" stroke="#FF8A3D" stroke-width="1.5" fill="none"/>'
        '<circle class="online-dot" cx="59" cy="50" r="5.5" fill="#8FD694" stroke="#16181C" stroke-width="2"/>'
        + card.text(78, 33, f"{data['name']} · About", "bricolage-700", 17, "#F3EEE6")
        + card.text(78, 53, "online · usually replies in a commit", "mono-400", 12, "#8FD694")
    )

    # Right header pill
    badge_txt = f"@{data['username']} · 3+ yrs exp"
    bw = card.measure(badge_txt, "mono-400", 11.5) + 24
    card.body.append(
        f'<rect x="{1252 - bw:.1f}" y="22" width="{bw:.1f}" height="28" rx="14" fill="#0F1012" stroke="#26292E" stroke-width="1.2"/>'
        + card.text(1252 - bw / 2, 40, badge_txt, "mono-400", 11.5, "#A29C94", anchor="middle")
    )

    # 8 alternating chat bubbles
    y_start = 92.0
    pitch = 56.0
    for idx, (side, msg) in enumerate(PROFILE["about_chat"][:8]):
        y = y_start + idx * pitch
        tw = card.measure(msg, "bricolage-500", 15)
        bw = min(920.0, tw + 38.0)
        is_left = side == "q"
        bx = 34.0 if is_left else (1246.0 - bw)
        fill_col = "#1E2025" if is_left else "#FF8A3D"
        stroke_col = "#2E323A" if is_left else "#FF8A3D"
        txt_col = "#F3EEE6" if is_left else "#0F1012"
        font_k = "bricolage-500" if is_left else "bricolage-700"

        # Typing indicator (3 bouncing dots)
        if not STATIC_MODE:
            tx = 34.0 if is_left else (1246.0 - 74.0)
            t_fill = "#1E2025" if is_left else "#2B1E14"
            t_dot = "#A29C94" if is_left else "#FF8A3D"
            card.body.append(
                f'<g class="typ-{idx} anim-only">'
                f'<rect x="{tx:.1f}" y="{y:.1f}" width="74" height="38" rx="19" fill="{t_fill}" stroke="{stroke_col}" stroke-width="1.2"/>'
                f'<circle class="td1" cx="{tx + 23:.1f}" cy="{y + 19:.1f}" r="4" fill="{t_dot}"/>'
                f'<circle class="td2" cx="{tx + 37:.1f}" cy="{y + 19:.1f}" r="4" fill="{t_dot}"/>'
                f'<circle class="td3" cx="{tx + 51:.1f}" cy="{y + 19:.1f}" r="4" fill="{t_dot}"/>'
                f'</g>'
            )

        msg_cls = f"msg-{idx} static-show" if not STATIC_MODE else "static-show"
        card.body.append(
            f'<g class="{msg_cls}">'
            f'<rect x="{bx:.1f}" y="{y:.1f}" width="{bw:.1f}" height="40" rx="18" fill="{fill_col}" stroke="{stroke_col}" stroke-width="1.2"/>'
            + card.text(bx + 19, y + 25.5, msg, font_k, 15, txt_col)
            + "</g>"
        )

    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 3: Tech Stack (36 tools on 3 tilted 3D rings)
# ---------------------------------------------------------------------------
def render_tech_stack(fonts: FontBank, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 500, fonts)

    # Glossy cream 3D sphere gradient + shadow + specular highlight
    card.defs.append(
        '<radialGradient id="cream-ball" cx="34%" cy="28%" r="68%">'
        '<stop offset="0%" stop-color="#FFFFFF"/>'
        '<stop offset="48%" stop-color="#EFE9DF"/>'
        '<stop offset="82%" stop-color="#CFC6B8"/>'
        '<stop offset="100%" stop-color="#B7AD9E"/>'
        '</radialGradient>'
        '<filter id="ball-shadow" x="-30%" y="-30%" width="160%" height="170%">'
        '<feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#000000" flood-opacity="0.55"/>'
        '</filter>'
    )

    card.body.append(
        card.text(36, 44, "TECH STACK", "bricolage-800", 24, "#F3EEE6")
        + card.text(36, 66, "36 tools · 3 tilted 3D orbital rings", "mono-400", 12, "#A29C94")
    )

    ring_centers = [(226.0, 294.0, 156.0, 54.0), (640.0, 294.0, 164.0, 56.0), (1054.0, 294.0, 156.0, 54.0)]
    steps = 48
    dur = "24s"

    for r_idx, ring in enumerate(PROFILE["tech_rings"]):
        cx, cy, rx, ry = ring_centers[r_idx]
        tilt = math.radians(ring["tilt_deg"])
        cos_t, sin_t = math.cos(tilt), math.sin(tilt)
        r_col = ring["color"]
        direction = ring["direction"]

        # Title above each ring in small colored mono text
        card.body.append(card.text(cx, 122, ring["title"], "mono-400", 13, r_col, anchor="middle"))

        # Back half of orbit path (theta in pi..2pi -> sin <= 0)
        back_pts = []
        front_pts = []
        for k in range(25):
            th_b = math.pi + (k / 24.0) * math.pi
            lx, ly = rx * math.cos(th_b), ry * math.sin(th_b)
            back_pts.append(f"{cx + lx * cos_t - ly * sin_t:.1f},{cy + lx * sin_t + ly * cos_t:.1f}")
            th_f = (k / 24.0) * math.pi
            fx, fy = rx * math.cos(th_f), ry * math.sin(th_f)
            front_pts.append(f"{cx + fx * cos_t - fy * sin_t:.1f},{cy + fx * sin_t + fy * cos_t:.1f}")

        back_items: list[str] = []
        front_items: list[str] = []
        tools = ring["tools"]
        n_tools = len(tools)

        for i, slug in enumerate(tools):
            ic = icons[slug]
            logo_col = darken_for_cream(ic["hex"])
            th0 = (i / n_tools) * math.tau

            # Precompute 48 keyframes around tilted ellipse
            tx_vals, sc_vals, op_back, op_front = [], [], [], []
            for s in range(steps + 1):
                th = th0 + direction * (s / steps) * math.tau
                lx = rx * math.cos(th)
                ly = ry * math.sin(th)
                px = cx + lx * cos_t - ly * sin_t
                py = cy + lx * sin_t + ly * cos_t
                depth = math.sin(th)  # -1 = far back, +1 = closest front
                scale = 0.72 + (depth + 1.0) * 0.24  # 0.72 .. 1.20
                vis_op = 0.42 + (depth + 1.0) * 0.29  # 0.42 .. 1.00
                tx_vals.append(f"{px:.1f},{py:.1f}")
                sc_vals.append(f"{scale:.3f}")
                if depth < 0:
                    op_back.append(f"{vis_op:.2f}")
                    op_front.append("0")
                else:
                    op_back.append("0")
                    op_front.append(f"{vis_op:.2f}")

            ball_core = (
                f'<circle cx="0" cy="0" r="19" fill="url(#cream-ball)" stroke="#9D9386" stroke-width="0.9" filter="url(#ball-shadow)"/>'
                f'<circle cx="0" cy="0" r="18" fill="none" stroke="#FFFFFF" stroke-opacity="0.45" stroke-width="0.8"/>'
                f'<ellipse cx="-6" cy="-8" rx="6.5" ry="3.4" transform="rotate(-24 -6 -8)" fill="#FFFFFF" opacity="0.68"/>'
                f'<g transform="translate(-9.5,-9.5) scale(0.79)"><path d="{ic["path"]}" fill="{logo_col}"/></g>'
            )

            if STATIC_MODE:
                px0, py0 = tx_vals[0].split(",")
                sc0 = float(sc_vals[0])
                is_front = float(op_front[0]) > 0
                op0 = op_front[0] if is_front else op_back[0]
                el = f'<g transform="translate({px0},{py0}) scale({sc0:.3f})" opacity="{op0}">{ball_core}</g>'
                (front_items if is_front else back_items).append(el)
            else:
                for is_front_layer, op_list, target_list in [
                    (False, op_back, back_items),
                    (True, op_front, front_items),
                ]:
                    anim_t = f'<animateTransform attributeName="transform" type="translate" dur="{dur}" repeatCount="indefinite" values="{";".join(tx_vals)}"/>'
                    anim_s = f'<animateTransform attributeName="transform" type="scale" dur="{dur}" repeatCount="indefinite" values="{";".join(sc_vals)}"/>'
                    anim_o = f'<animate attributeName="opacity" dur="{dur}" repeatCount="indefinite" values="{";".join(op_list)}"/>'
                    target_list.append(
                        f'<g>{anim_t}<g>{anim_s}<g>{anim_o}{ball_core}</g></g></g>'
                    )

        # Draw order for true 3D depth:
        # 1. Rear orbit arc -> 2. Back-half balls -> 3. Central core plane -> 4. Front orbit arc -> 5. Front-half balls
        card.body.append(
            f'<polyline points="{" ".join(back_pts)}" fill="none" stroke="{r_col}" stroke-opacity="0.28" stroke-width="1.6" stroke-dasharray="4 5"/>'
        )
        card.body.extend(back_items)
        card.body.append(
            f'<g>'
            f'<circle cx="{cx}" cy="{cy}" r="36" fill="#16181C" stroke="{r_col}" stroke-opacity="0.45" stroke-width="1.6"/>'
            f'<circle cx="{cx}" cy="{cy}" r="26" fill="{r_col}" fill-opacity="0.12"/>'
            + card.text(cx, cy + 5, str(n_tools), "bricolage-800", 20, r_col, anchor="middle")
            + "</g>"
        )
        card.body.append(
            f'<polyline points="{" ".join(front_pts)}" fill="none" stroke="{r_col}" stroke-opacity="0.55" stroke-width="1.8"/>'
        )
        card.body.extend(front_items)

    # Bottom footer hint
    card.body.append(
        card.text(640, 474, "12 Backend & Data  ·  12 Frontend & Core  ·  12 Cloud, AI & DevOps", "mono-400", 11.5, "#A29C94", anchor="middle")
    )
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 4a: GitHub Stats (630 x 360)
# ---------------------------------------------------------------------------
def render_stats(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(630, 360, fonts)

    # Compute weighted score -> rank coin (S, A+, A, A-, B+, B)
    score = (
        data["commits"] * 1.2
        + data["prs"] * 6.0
        + data["issues"] * 3.0
        + data["stars"] * 5.0
        + data["followers"] * 4.0
        + data["repos"] * 3.0
    )
    if score >= 1400:
        rank = "S"
    elif score >= 900:
        rank = "A+"
    elif score >= 550:
        rank = "A"
    elif score >= 320:
        rank = "A-"
    elif score >= 160:
        rank = "B+"
    else:
        rank = "B"

    card.defs.append(
        '<radialGradient id="coin-gold" cx="35%" cy="30%" r="70%">'
        '<stop offset="0%" stop-color="#FFF5C0"/>'
        '<stop offset="45%" stop-color="#FFD45C"/>'
        '<stop offset="85%" stop-color="#D49520"/>'
        '<stop offset="100%" stop-color="#9A670E"/>'
        '</radialGradient>'
        '<linearGradient id="coin-rim" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#FFE68C"/><stop offset="100%" stop-color="#8A5A08"/>'
        '</linearGradient>'
    )

    if not STATIC_MODE:
        card.styles.append(
            "@keyframes barRise{0%{transform:scaleY(0.18);opacity:0.75;}100%{transform:scaleY(1);opacity:1;}}"
            "@keyframes valPop{0%,45%{opacity:0;transform:translateY(6px);}100%{opacity:1;transform:translateY(0);}}"
            "@keyframes coinFlip{0%,72%{transform:scaleX(1);}84%{transform:scaleX(0.08);}96%,100%{transform:scaleX(1);}}"
            ".bar-g{transform-box:fill-box;transform-origin:bottom center;animation:barRise 1.1s cubic-bezier(0.22,1,0.36,1) both;}"
            ".bar-v{animation:valPop 1.3s ease-out both;}"
            ".coin-3d{transform-box:fill-box;transform-origin:center;animation:coinFlip 6s ease-in-out infinite;}"
        )

    card.body.append(
        card.text(28, 40, "GITHUB STATS", "bricolage-800", 22, "#F3EEE6")
        + card.text(28, 60, "Isometric log-scaled metrics", "mono-400", 11.5, "#A29C94")
    )

    metrics = [
        ("Commits", data["commits"], "#FF8A3D"),
        ("PRs", data["prs"], "#FFD45C"),
        ("Issues", data["issues"], "#8FD694"),
        ("Stars", data["stars"], "#FF9EB1"),
        ("Repos", data["repos"], "#F3EEE6"),
    ]
    max_val = max([m[1] for m in metrics] + [10])
    base_y = 286.0
    max_h = 152.0
    dx, dy = 20.0, 10.0

    for i, (label, val, col) in enumerate(metrics):
        bx = 58.0 + i * 74.0
        h = 26.0 + max_h * (math.log1p(val) / math.log1p(max_val))
        top_y = base_y - h
        col_left = shade_hex(col, 0.78)
        col_right = shade_hex(col, 0.54)

        # Isometric floor shadow pad
        card.body.append(
            f'<polygon points="{bx:.1f},{base_y + 10:.1f} {bx + dx:.1f},{base_y:.1f} '
            f'{bx + dx * 2:.1f},{base_y + 10:.1f} {bx + dx:.1f},{base_y + 20:.1f}" '
            f'fill="#1A1D22" stroke="#26292E" stroke-width="1"/>'
        )
        delay = f"animation-delay:{i * 0.12:.2f}s" if not STATIC_MODE else ""
        bar_cls = "bar-g" if not STATIC_MODE else ""
        val_cls = "bar-v" if not STATIC_MODE else ""
        card.body.append(
            f'<g class="{bar_cls}" style="{delay}">'
            # Left face
            f'<polygon points="{bx:.1f},{top_y:.1f} {bx + dx:.1f},{top_y + dy:.1f} {bx + dx:.1f},{base_y + dy:.1f} {bx:.1f},{base_y:.1f}" fill="{col_left}"/>'
            # Right face
            f'<polygon points="{bx + dx:.1f},{top_y + dy:.1f} {bx + dx * 2:.1f},{top_y:.1f} {bx + dx * 2:.1f},{base_y:.1f} {bx + dx:.1f},{base_y + dy:.1f}" fill="{col_right}"/>'
            # Top diamond
            f'<polygon points="{bx:.1f},{top_y:.1f} {bx + dx:.1f},{top_y - dy:.1f} {bx + dx * 2:.1f},{top_y:.1f} {bx + dx:.1f},{top_y + dy:.1f}" fill="{col}"/>'
            f'</g>'
            f'<g class="{val_cls}" style="{delay}">'
            + card.text(bx + dx, top_y - 18, str(val), "bricolage-700", 14, "#F3EEE6", anchor="middle")
            + "</g>"
            + card.text(bx + dx, base_y + 38, label, "mono-400", 11, "#A29C94", anchor="middle")
        )

    # Gold 3D rank coin on right
    coin_cx, coin_cy, coin_r = 516.0, 186.0, 62.0
    coin_cls = "coin-3d" if not STATIC_MODE else ""
    card.body.append(
        f'<g class="{coin_cls}">'
        f'<ellipse cx="{coin_cx + 5}" cy="{coin_cy + 7}" rx="{coin_r}" ry="{coin_r}" fill="#6E4906"/>'
        f'<circle cx="{coin_cx}" cy="{coin_cy}" r="{coin_r}" fill="url(#coin-gold)" stroke="url(#coin-rim)" stroke-width="4"/>'
        f'<circle cx="{coin_cx}" cy="{coin_cy}" r="{coin_r - 10}" fill="none" stroke="#9A670E" stroke-opacity="0.55" stroke-width="1.5" stroke-dasharray="4 3"/>'
        + card.text(coin_cx, coin_cy + 18, rank, "bricolage-800", 52, "#3A2300", anchor="middle")
        + "</g>"
        + card.text(coin_cx, coin_cy + 88, "OVERALL RANK", "mono-400", 11, "#FFD45C", anchor="middle")
        + card.text(coin_cx, coin_cy + 106, f"Score {int(score)}", "mono-400", 10.5, "#A29C94", anchor="middle")
    )

    card.add_sample_badge(data["data_source"])
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 4b: Most Used Languages (630 x 360)
# ---------------------------------------------------------------------------
def render_languages(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(630, 360, fonts)

    langs_raw = data["languages"] or {"PHP": {"bytes": 1, "color": "#FF8A3D"}}
    sorted_langs = sorted(langs_raw.items(), key=lambda kv: kv[1]["bytes"], reverse=True)
    top = sorted_langs[:5]
    if len(sorted_langs) > 5:
        other_b = sum(v["bytes"] for _, v in sorted_langs[5:])
        top.append(("Other", {"bytes": other_b, "color": "#A29C94"}))
    total_b = max(sum(v["bytes"] for _, v in top), 1)

    palette_cycle = ["#FF8A3D", "#FFD45C", "#8FD694", "#FF9EB1", "#E2D9CC", "#7C776F"]
    slices: list[dict[str, Any]] = []
    ang = -math.pi / 2
    for i, (name, info) in enumerate(top):
        share = info["bytes"] / total_b
        span = share * math.tau
        col = palette_cycle[i % len(palette_cycle)]
        slices.append({
            "name": name,
            "pct": share * 100.0,
            "a0": ang,
            "a1": ang + span,
            "col": col,
        })
        ang += span

    if not STATIC_MODE:
        css_parts = [
            "@keyframes sliceDrop{0%{opacity:0.75;transform:translateY(-20px);}100%{opacity:1;transform:translateY(0);}}",
            "@keyframes topLift{0%,100%{transform:translateY(0);}45%,65%{transform:translateY(-11px);}}",
            ".top-slice{animation:topLift 4.8s ease-in-out infinite;}",
        ]
        for i in range(len(slices)):
            css_parts.append(f".sl-{i}{{animation:sliceDrop 0.8s cubic-bezier(0.22,1,0.36,1) {i * 0.10:.2f}s both;}}")
        card.styles.append("\n".join(css_parts))

    card.body.append(
        card.text(28, 40, "MOST USED LANGUAGES", "bricolage-800", 22, "#F3EEE6")
        + card.text(28, 60, "Repository codebase share by bytes", "mono-400", 11.5, "#A29C94")
    )

    cx, cy = 186.0, 206.0
    rx, ry = 122.0, 72.0
    irx, iry = 56.0, 33.0
    dz = 24.0

    def donut_top_path(a0: float, a1: float) -> str:
        steps = max(8, int((a1 - a0) / 0.12))
        outer = [(cx + rx * math.cos(a0 + (a1 - a0) * k / steps), cy + ry * math.sin(a0 + (a1 - a0) * k / steps)) for k in range(steps + 1)]
        inner = [(cx + irx * math.cos(a1 - (a1 - a0) * k / steps), cy + iry * math.sin(a1 - (a1 - a0) * k / steps)) for k in range(steps + 1)]
        d = f"M {outer[0][0]:.1f},{outer[0][1]:.1f} "
        d += " ".join(f"L {x:.1f},{y:.1f}" for x, y in outer[1:])
        d += " " + " ".join(f"L {x:.1f},{y:.1f}" for x, y in inner) + " Z"
        return d

    def front_wall_paths(a0: float, a1: float, col_side: str) -> list[str]:
        # Outer front wall where sin(theta) > 0 (0 .. pi)
        paths = []
        steps = max(8, int((a1 - a0) / 0.10))
        seg_pts: list[tuple[float, float]] = []
        for k in range(steps + 1):
            t = a0 + (a1 - a0) * k / steps
            if math.sin(t % math.tau) >= -0.02:
                seg_pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
            else:
                if len(seg_pts) >= 2:
                    d = f"M {seg_pts[0][0]:.1f},{seg_pts[0][1]:.1f} "
                    d += " ".join(f"L {x:.1f},{y:.1f}" for x, y in seg_pts[1:])
                    d += " " + " ".join(f"L {x:.1f},{y + dz:.1f}" for x, y in reversed(seg_pts)) + " Z"
                    paths.append(f'<path d="{d}" fill="{col_side}"/>')
                seg_pts = []
        if len(seg_pts) >= 2:
            d = f"M {seg_pts[0][0]:.1f},{seg_pts[0][1]:.1f} "
            d += " ".join(f"L {x:.1f},{y:.1f}" for x, y in seg_pts[1:])
            d += " " + " ".join(f"L {x:.1f},{y + dz:.1f}" for x, y in reversed(seg_pts)) + " Z"
            paths.append(f'<path d="{d}" fill="{col_side}"/>')
        return paths

    # Painter's order: draw back slices first, front slices last
    ordered = sorted(enumerate(slices), key=lambda item: math.sin((item[1]["a0"] + item[1]["a1"]) / 2))
    for orig_idx, sl in ordered:
        side_col = shade_hex(sl["col"], 0.62)
        walls = "\n".join(front_wall_paths(sl["a0"], sl["a1"], side_col))
        top_p = f'<path d="{donut_top_path(sl["a0"], sl["a1"])}" fill="{sl["col"]}" stroke="#0F1012" stroke-width="1"/>'
        cls = f"sl-{orig_idx}" if not STATIC_MODE else ""
        if orig_idx == 0 and not STATIC_MODE:
            card.body.append(f'<g class="{cls}"><g class="top-slice">{walls}{top_p}</g></g>')
        else:
            card.body.append(f'<g class="{cls}">{walls}{top_p}</g>')

    # Percentage legend on right
    lx = 342.0
    for i, sl in enumerate(slices):
        ly = 104.0 + i * 42.0
        pct_str = f"{sl['pct']:.1f}%"
        bar_w = max(8.0, 240.0 * (sl["pct"] / 100.0))
        card.body.append(
            f'<rect x="{lx:.1f}" y="{ly:.1f}" width="12" height="12" rx="3" fill="{sl["col"]}"/>'
            + card.text(lx + 20, ly + 11, sl["name"], "bricolage-700", 14, "#F3EEE6")
            + card.text(596, ly + 11, pct_str, "mono-400", 13, "#FFD45C", anchor="end")
            + f'<rect x="{lx + 20:.1f}" y="{ly + 20:.1f}" width="234" height="5" rx="2.5" fill="#1C1E22"/>'
            + f'<rect x="{lx + 20:.1f}" y="{ly + 20:.1f}" width="{bar_w:.1f}" height="5" rx="2.5" fill="{sl["col"]}"/>'
        )

    card.add_sample_badge(data["data_source"])
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 5: Streak Card (1280 x 250)
# ---------------------------------------------------------------------------
def render_streak(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(1280, 250, fonts)
    st = compute_streaks(data["weeks"])
    ring_r = 52.0
    circ = 2.0 * math.pi * ring_r
    pct = min(1.0, max(0.08, st["current"] / max(st["longest"], 7)))
    target_offset = circ * (1.0 - pct)

    card.defs.append(
        '<linearGradient id="streak-ring-g" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#FF8A3D"/><stop offset="100%" stop-color="#FFD45C"/>'
        '</linearGradient>'
    )
    if not STATIC_MODE:
        card.styles.append(
            "@keyframes flameSway{0%,100%{transform:scaleY(1) skewX(-2deg);}50%{transform:scaleY(1.12) skewX(3deg);}}"
            f"@keyframes ringFill{{from{{stroke-dashoffset:{circ:.1f};}}to{{stroke-dashoffset:{target_offset:.1f};}}}}"
            ".flame-anim{transform-box:fill-box;transform-origin:bottom center;animation:flameSway 1.5s ease-in-out infinite;}"
            ".streak-arc{animation:ringFill 1.4s cubic-bezier(0.22,1,0.36,1) both;}"
        )

    # Column dividers
    card.body.append(
        '<line x1="426" y1="36" x2="426" y2="214" stroke="#26292E" stroke-width="1.5"/>'
        '<line x1="854" y1="36" x2="854" y2="214" stroke="#26292E" stroke-width="1.5"/>'
    )

    # Col 1: Total Contributions
    card.body.append(
        card.text(213, 58, "TOTAL CONTRIBUTIONS", "mono-400", 12, "#A29C94", anchor="middle")
        + card.text(213, 136, f"{st['total']:,}", "bricolage-800", 56, "#F3EEE6", anchor="middle")
        + card.text(213, 182, st["range_total"], "mono-400", 12, "#8FD694", anchor="middle")
    )

    # Col 2: Current Streak + animated flame + progress ring
    cx, cy = 640.0, 122.0
    card.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{ring_r}" stroke="#1C1E22" stroke-width="8" fill="none"/>'
        f'<circle class="streak-arc" cx="{cx}" cy="{cy}" r="{ring_r}" stroke="url(#streak-ring-g)" stroke-width="8" '
        f'stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{target_offset:.1f}" '
        f'transform="rotate(-90 {cx} {cy})" fill="none"/>'
        # Animated flame at top of ring (outer translate, inner CSS sway so transforms don't collide)
        f'<g transform="translate({cx - 12:.1f},{cy - ring_r - 22:.1f})">'
        f'<g class="flame-anim">'
        f'<path d="M12 1C12 1 20 8.5 20 15.5C20 19.9 16.4 23.5 12 23.5C7.6 23.5 4 19.9 4 15.5C4 12.1 6.1 8.8 8.2 6.8C8.2 6.8 8.3 10.1 10.2 10.8C9.7 7.1 12 1 12 1Z" fill="#FF8A3D"/>'
        f'<path d="M12 9.5C12 9.5 16 13.5 16 16.8C16 19.1 14.2 21 12 21C9.8 21 8 19.1 8 16.8C8 14.6 9.8 12.2 12 9.5Z" fill="#FFD45C"/>'
        f'</g></g>'
        + card.text(cx, cy + 16, str(st["current"]), "bricolage-800", 44, "#FF8A3D", anchor="middle")
        + card.text(cx, 200, "CURRENT STREAK", "mono-400", 12, "#FFD45C", anchor="middle")
        + card.text(cx, 222, st["current_range"], "mono-400", 11.5, "#A29C94", anchor="middle")
    )

    # Col 3: Longest Streak
    card.body.append(
        card.text(1067, 58, "LONGEST STREAK", "mono-400", 12, "#A29C94", anchor="middle")
        + card.text(1067, 136, str(st["longest"]), "bricolage-800", 56, "#8FD694", anchor="middle")
        + card.text(1067, 182, st["longest_range"], "mono-400", 12, "#A29C94", anchor="middle")
    )

    card.add_sample_badge(data["data_source"])
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 6: Contribution Tetris (1280 x 330)
# ---------------------------------------------------------------------------
def render_tetris(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(1280, 340, fonts)
    weeks = data["weeks"][-53:]
    heat = PALETTE["heat"]
    x0, y0 = 136.0, 134.0
    cell, gap = 16.0, 4.0
    pitch = cell + gap

    # Identify busiest day and today
    flat_cells: list[tuple[int, int, dict[str, Any]]] = []
    for c_idx, week in enumerate(weeks):
        for r_idx, day in enumerate(week):
            flat_cells.append((c_idx, r_idx, day))
    busiest = max(flat_cells, key=lambda x: x[2]["count"]) if flat_cells else (0, 0, {"date": "", "count": 0, "level": 0})
    today_cell = flat_cells[-1] if flat_cells else (0, 0, {"date": "", "count": 0, "level": 0})

    # Mask for horizontal light sweep across placed squares
    card.defs.append(
        '<linearGradient id="tetris-sweep-g" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '<stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.55"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '</linearGradient>'
    )

    grid_rects_mask = []
    block_elems = []
    n_cols = len(weeks)

    if not STATIC_MODE:
        css_parts = [
            "@keyframes craneDrop{0%,62%,100%{transform:translateY(0);}15%{transform:translateY(9px);}}",
            "@keyframes sweepMask{0%,66%{transform:translateX(-220px);opacity:0;}68%{opacity:1;}80%{transform:translateX(1160px);opacity:1;}82%,100%{opacity:0;}}",
            "@keyframes todayPulse{0%,100%{stroke-opacity:1;transform:scale(1);}50%{stroke-opacity:0.4;transform:scale(1.18);}}",
            ".crane-cable{animation:craneDrop 0.30s ease-in-out infinite;}",
            ".sweep-bar{animation:sweepMask 16s ease-in-out infinite;}",
            ".today-ring{transform-box:fill-box;transform-origin:center;animation:todayPulse 1.6s ease-in-out infinite;}",
        ]
        # 16s loop: columns 0..52 drop from t=0.2s to t=10.1s (step 0.185s), hold until 13.6s, swell & vanish 13.6s..15.1s
        for c_idx in range(n_cols):
            t_start = 0.20 + c_idx * 0.185
            p0 = (t_start / 16.0) * 100.0
            p1 = ((t_start + 0.36) / 16.0) * 100.0
            p2 = ((t_start + 0.48) / 16.0) * 100.0
            css_parts.append(
                f"@keyframes colDrop{c_idx}{{"
                f"0%,{p0:.2f}%{{opacity:0;transform:translateY(-64px) scale(0.85);}}"
                f"{p1:.2f}%{{opacity:1;transform:translateY(4px) scale(1);}}"
                f"{p2:.2f}%,85%{{opacity:1;transform:translateY(0) scale(1);}}"
                f"89%{{opacity:0.9;transform:translateY(0) scale(1.18);}}"
                f"94%,100%{{opacity:0;transform:translateY(0) scale(0.2);}}"
                f"}}"
                f".tcol-{c_idx}{{transform-box:fill-box;transform-origin:center;animation:colDrop{c_idx} 16s cubic-bezier(0.22,1,0.36,1) infinite;}}"
            )
        card.styles.append("\n".join(css_parts))

    # Header + Less-to-More legend (positioned cleanly left of any badge)
    leg_x = 920.0 if data["data_source"] != "github-graphql" else 1066.0
    card.body.append(
        card.text(36, 38, "CONTRIBUTION TETRIS", "bricolage-800", 22, "#F3EEE6")
        + card.text(36, 56, f"{data['yearly_contributions']} contributions · gantry crane drop & year clear", "mono-400", 11.5, "#A29C94")
        + card.text(leg_x - 10, 28, "Less", "mono-400", 11, "#A29C94", anchor="end")
        + "".join(
            f'<rect x="{leg_x + i * 20:.1f}" y="17" width="14" height="14" rx="3" fill="{hc}"/>'
            for i, hc in enumerate(heat)
        )
        + card.text(leg_x + 124, 28, "More", "mono-400", 11, "#A29C94")
    )

    # Month labels (skip if < 3 columns from previous to prevent overlap) & weekday labels
    last_m_name = ""
    last_m_col = -10
    for c_idx, week in enumerate(weeks):
        if week:
            m_name = dt.date.fromisoformat(week[0]["date"]).strftime("%b")
            if m_name != last_m_name and (c_idx - last_m_col) >= 3 and c_idx < n_cols - 1:
                last_m_name = m_name
                last_m_col = c_idx
                card.body.append(card.text(x0 + c_idx * pitch, y0 - 12, m_name, "mono-400", 11, "#A29C94"))
    for r_idx, wday in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        card.body.append(card.text(x0 - 16, y0 + r_idx * pitch + 12, wday, "mono-400", 11, "#A29C94", anchor="end"))

    # Background slot grid + active Tetris blocks
    bg_slots = []
    for c_idx, week in enumerate(weeks):
        col_cls = f"tcol-{c_idx}" if not STATIC_MODE else ""
        col_blocks = []
        for r_idx, day in enumerate(week):
            cx_b = x0 + c_idx * pitch
            cy_b = y0 + r_idx * pitch
            bg_slots.append(f'<rect x="{cx_b:.1f}" y="{cy_b:.1f}" width="{cell}" height="{cell}" rx="3.5" fill="#15171B"/>')
            lvl = day["level"]
            cnt = day["count"]
            if lvl == 0:
                fill = heat[0]
            elif cnt >= 10:
                fill = heat[5]
            else:
                fill = heat[min(4, max(1, lvl))]
            col_blocks.append(f'<rect x="{cx_b:.1f}" y="{cy_b:.1f}" width="{cell}" height="{cell}" rx="3.5" fill="{fill}"/>')
            grid_rects_mask.append(f'<rect x="{cx_b:.1f}" y="{cy_b:.1f}" width="{cell}" height="{cell}" rx="3.5" fill="#FFFFFF"/>')
        block_elems.append(f'<g class="{col_cls}">' + "".join(col_blocks) + "</g>")

    card.defs.append('<mask id="tetris-cells-mask">' + "".join(grid_rects_mask) + "</mask>")
    card.body.append("".join(bg_slots))
    card.body.append("\n".join(block_elems))

    # Light sweep masked to cells
    if not STATIC_MODE:
        card.body.append(
            f'<g mask="url(#tetris-cells-mask)" class="anim-only">'
            f'<rect class="sweep-bar" x="{x0:.1f}" y="{y0 - 4:.1f}" width="160" height="{7 * pitch + 8:.1f}" fill="url(#tetris-sweep-g)"/>'
            f'</g>'
        )

    # Today pulsing ring
    tc, tr, _ = today_cell
    tx = x0 + tc * pitch
    ty = y0 + tr * pitch
    card.body.append(
        f'<rect class="today-ring" x="{tx - 2:.1f}" y="{ty - 2:.1f}" width="{cell + 4}" height="{cell + 4}" '
        f'rx="4.5" fill="none" stroke="#FF8A3D" stroke-width="2"/>'
    )

    # Gantry crane riding rail above the grid (y=72..106, well above month labels at y=122)
    rail_y = 72.0
    card.body.append(
        f'<line x1="{x0 - 12:.1f}" y1="{rail_y}" x2="{x0 + n_cols * pitch + 8:.1f}" y2="{rail_y}" stroke="#343840" stroke-width="3" stroke-linecap="round"/>'
    )
    crane_x_vals = [f"{x0 + c * pitch + cell / 2:.1f}" for c in range(n_cols)]
    crane_kt = [f"{(0.05 + c * 0.185) / 16.0:.4f}" for c in range(n_cols)]
    crane_anim = (
        f'<animateTransform attributeName="transform" type="translate" dur="16s" repeatCount="indefinite" '
        f'keyTimes="0;{";".join(crane_kt)};0.85;0.96;1" '
        f'values="0,0;{";".join(f"{float(xv) - (x0 + cell / 2):.1f},0" for xv in crane_x_vals)};'
        f'{float(crane_x_vals[-1]) - (x0 + cell / 2):.1f},0;0,0;0,0"/>'
        if not STATIC_MODE else f' transform="translate({float(crane_x_vals[-1]) - (x0 + cell / 2):.1f},0)"'
    )
    cx_home = x0 + cell / 2
    card.body.append(
        f'<g{"" if not STATIC_MODE else crane_anim}>'
        + (crane_anim if not STATIC_MODE else "")
        + f'<rect x="{cx_home - 14:.1f}" y="{rail_y - 8:.1f}" width="28" height="13" rx="4" fill="#FFD45C" stroke="#0F1012" stroke-width="1.2"/>'
        + f'<g class="crane-cable">'
        + f'<line x1="{cx_home:.1f}" y1="{rail_y + 5:.1f}" x2="{cx_home:.1f}" y2="{rail_y + 16:.1f}" stroke="#A29C94" stroke-width="1.8"/>'
        + f'<path d="M{cx_home - 7:.1f},{rail_y + 20:.1f} L{cx_home:.1f},{rail_y + 15:.1f} L{cx_home + 7:.1f},{rail_y + 20:.1f}" stroke="#F3EEE6" stroke-width="1.6" fill="none"/>'
        + f'<rect x="{cx_home - 6:.1f}" y="{rail_y + 19:.1f}" width="12" height="12" rx="2.5" fill="#FF8A3D"/>'
        + '</g></g>'
    )

    # Busiest day tooltip in bottom bar pointing up to peak cell
    bc, br, bday = busiest
    bx_p = x0 + bc * pitch + cell / 2
    by_p = y0 + br * pitch + cell
    tip_txt = f"Busiest: {bday['count']} on {bday['date']}"
    tip_w = card.measure(tip_txt, "mono-400", 11) + 22
    tip_x = max(136.0, min(1240.0 - tip_w, bx_p - tip_w / 2))
    tip_y = 292.0
    card.body.append(
        f'<line x1="{bx_p:.1f}" y1="{by_p + 2:.1f}" x2="{bx_p:.1f}" y2="{tip_y:.1f}" stroke="#FFD45C" stroke-dasharray="3 3" stroke-width="1.2"/>'
        f'<rect x="{tip_x:.1f}" y="{tip_y:.1f}" width="{tip_w:.1f}" height="26" rx="8" fill="#16181C" stroke="#FFD45C" stroke-width="1.2"/>'
        + card.text(tip_x + tip_w / 2, tip_y + 16.5, tip_txt, "mono-400", 11, "#FFD45C", anchor="middle")
    )

    card.add_sample_badge(data["data_source"])
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 7: Contribution Activity (60-day 3D extruded ribbon, 1280 x 340)
# ---------------------------------------------------------------------------
def render_activity(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(1280, 340, fonts)
    flat = sorted((d for w in data["weeks"] for d in w), key=lambda x: x["date"])[-60:]
    if len(flat) < 2:
        flat = [{"date": dt.date.today().isoformat(), "count": 0, "level": 0}] * 60

    max_c = max([d["count"] for d in flat] + [1])
    n = len(flat)
    # Oblique-isometric ribbon projection (clamped so peak never collides with header or peak tag)
    x_start, y_base = 128.0, 280.0
    dx_step, dy_step = 17.5, -1.25
    depth_dx, depth_dy = -44.0, 22.0
    max_h = 106.0

    card.defs.append(
        '<linearGradient id="ribbon-front-g" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#FF8A3D" stop-opacity="0.92"/>'
        '<stop offset="65%" stop-color="#FF8A3D" stop-opacity="0.30"/>'
        '<stop offset="100%" stop-color="#1C1E22" stop-opacity="0.95"/>'
        '</linearGradient>'
    )
    if not STATIC_MODE:
        card.styles.append(
            "@keyframes ribbonRise{0%{transform:translateY(22px);opacity:0.4;}100%{transform:translateY(0);opacity:1;}}"
            ".ribbon-anim{animation:ribbonRise 1.1s cubic-bezier(0.22,1,0.36,1) both;}"
        )

    card.body.append(
        card.text(36, 40, "CONTRIBUTION ACTIVITY", "bricolage-800", 22, "#F3EEE6")
        + card.text(36, 60, "Last 60 days · 3D extruded ribbon & ridge tracer", "mono-400", 11.5, "#A29C94")
    )

    # Isometric floor grid
    for g_i in range(5):
        frac = g_i / 4.0
        gx0 = x_start + depth_dx * frac
        gy0 = y_base + depth_dy * frac
        gx1 = x_start + (n - 1) * dx_step + depth_dx * frac
        gy1 = y_base + (n - 1) * dy_step + depth_dy * frac
        card.body.append(f'<line x1="{gx0:.1f}" y1="{gy0:.1f}" x2="{gx1:.1f}" y2="{gy1:.1f}" stroke="#202328" stroke-width="1"/>')

    for i in range(0, n, 15):
        bx = x_start + i * dx_step + depth_dx
        by = y_base + i * dy_step + depth_dy
        lbl = dt.date.fromisoformat(flat[i]["date"]).strftime("%b %d")
        card.body.append(
            f'<line x1="{x_start + i * dx_step:.1f}" y1="{y_base + i * dy_step:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#202328" stroke-width="1"/>'
            + card.text(bx, by + 26, lbl, "mono-400", 10.5, "#A29C94", anchor="middle")
        )

    # Ribbon quads
    roof_quads = []
    front_top_pts = []
    front_bot_pts = []
    ridge_pts = []
    peak_idx = 0
    for i, d in enumerate(flat):
        if d["count"] > flat[peak_idx]["count"]:
            peak_idx = i
        h = 6.0 + (d["count"] / max_c) * max_h
        bx = x_start + i * dx_step
        by = y_base + i * dy_step
        fx, fy = bx + depth_dx, by + depth_dy
        ridge_pts.append((bx, by - h))
        front_top_pts.append((fx, fy - h))
        front_bot_pts.append((fx, fy))

    for i in range(n - 1):
        avg_ratio = ((flat[i]["count"] + flat[i + 1]["count"]) / 2.0) / max_c
        # Shade roof butter (#FFD45C) to tangerine (#FF8A3D) by height
        r = int(255)
        g = int(212 - avg_ratio * (212 - 138))
        b = int(92 - avg_ratio * (92 - 61))
        roof_col = rgb_to_hex(r, g, b) if (flat[i]["count"] + flat[i + 1]["count"]) > 0 else "#33373F"
        p0, p1 = ridge_pts[i], ridge_pts[i + 1]
        p2, p3 = front_top_pts[i + 1], front_top_pts[i]
        roof_quads.append(
            f'<polygon points="{p0[0]:.1f},{p0[1]:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}" '
            f'fill="{roof_col}" stroke="#0F1012" stroke-opacity="0.35" stroke-width="0.6"/>'
        )

    front_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in front_top_pts) + " " + " ".join(f"{x:.1f},{y:.1f}" for x, y in reversed(front_bot_pts))
    ridge_d = f"M {ridge_pts[0][0]:.1f},{ridge_pts[0][1]:.1f} " + " ".join(f"L {x:.1f},{y:.1f}" for x, y in ridge_pts[1:])

    rib_cls = "ribbon-anim" if not STATIC_MODE else ""
    motion_el = (
        f'<circle r="5.5" fill="#FFF3C4" stroke="#FF8A3D" stroke-width="2">'
        f'<animateMotion dur="7s" repeatCount="indefinite" path="{ridge_d}"/>'
        f'</circle>'
        if not STATIC_MODE else
        f'<circle cx="{ridge_pts[peak_idx][0]:.1f}" cy="{ridge_pts[peak_idx][1]:.1f}" r="5.5" fill="#FFF3C4" stroke="#FF8A3D" stroke-width="2"/>'
    )

    # Peak tag inside ribbon-anim group so connector stays attached as ribbon rises
    px_k, py_k = ridge_pts[peak_idx]
    p_day = flat[peak_idx]
    p_lbl = f"Peak: {p_day['count']} on {dt.date.fromisoformat(p_day['date']).strftime('%b %d')}"
    pw = card.measure(p_lbl, "mono-400", 11) + 20
    tx_k = max(40.0, min(1240.0 - pw, px_k - pw / 2))
    ty_k = max(36.0, py_k - 38.0)
    peak_tag = (
        f'<line x1="{px_k:.1f}" y1="{py_k:.1f}" x2="{px_k:.1f}" y2="{ty_k + 24:.1f}" stroke="#FFD45C" stroke-width="1.2"/>'
        f'<rect x="{tx_k:.1f}" y="{ty_k:.1f}" width="{pw:.1f}" height="24" rx="7" fill="#16181C" stroke="#FFD45C" stroke-width="1.2"/>'
        + card.text(tx_k + pw / 2, ty_k + 15.5, p_lbl, "mono-400", 11, "#FFD45C", anchor="middle")
    )

    card.body.append(
        f'<g class="{rib_cls}">'
        + f'<polygon points="{front_poly}" fill="url(#ribbon-front-g)"/>'
        + "\n".join(roof_quads)
        + f'<path d="{ridge_d}" stroke="#FFF0C2" stroke-width="1.6" fill="none"/>'
        + motion_el
        + peak_tag
        + "</g>"
    )

    card.add_sample_badge(data["data_source"])
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 8: Trophy Cabinet (7 auto-ranked 3D metal trophies, 1280 x 340)
# ---------------------------------------------------------------------------
def render_trophies(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(1280, 340, fonts)

    # Cylindrical metallic gradients sliding like a turntable
    metal_specs = {
        "GOLD": ("S", "#FFD45C", [("#8A5E0C", "0%"), ("#FFD45C", "22%"), ("#FFF6CC", "44%"), ("#D99B26", "66%"), ("#FFD45C", "84%"), ("#8A5E0C", "100%")]),
        "SILVER": ("A", "#E6E9EF", [("#565B63", "0%"), ("#D4D8E0", "22%"), ("#FFFFFF", "44%"), ("#9EA5B0", "66%"), ("#D4D8E0", "84%"), ("#565B63", "100%")]),
        "BRONZE": ("B", "#E0915C", [("#59321B", "0%"), ("#C47542", "22%"), ("#FFD1B0", "44%"), ("#A65E32", "66%"), ("#C47542", "84%"), ("#59321B", "100%")]),
    }
    for mname, (_, _, stops) in metal_specs.items():
        stop_xml = "".join(f'<stop offset="{off}" stop-color="{col}"/>' for col, off in stops)
        slide_anim = (
            '<animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="4.5s" repeatCount="indefinite"/>'
            if not STATIC_MODE else ""
        )
        card.defs.append(
            f'<linearGradient id="metal-{mname}" x1="0%" y1="0%" x2="200%" y2="0%" spreadMethod="repeat">'
            f'{stop_xml}{slide_anim}</linearGradient>'
        )

    card.defs.append(
        '<linearGradient id="spot-beam" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#FFD45C" stop-opacity="0.18"/>'
        '<stop offset="100%" stop-color="#FFD45C" stop-opacity="0"/>'
        '</linearGradient>'
    )

    if not STATIC_MODE:
        card.styles.append(
            "@keyframes trophyFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-7px);}}"
            ".t-float{animation:trophyFloat 3.4s ease-in-out infinite;}"
        )

    card.body.append(
        card.text(36, 40, "TROPHY CABINET", "bricolage-800", 22, "#F3EEE6")
        + card.text(36, 60, "7 auto-ranked milestones · Gold / Silver / Bronze", "mono-400", 11.5, "#A29C94")
    )

    specs = [
        ("Commits", data["commits"], 150, 500),
        ("Stars", data["stars"], 10, 50),
        ("PRs", data["prs"], 15, 50),
        ("Repos", data["repos"], 10, 25),
        ("Followers", data["followers"], 10, 50),
        ("Issues", data["issues"], 10, 30),
        ("Years", data["years"], 2, 5),
    ]

    slot_w, gap = 162.0, 10.0
    x0 = (1280.0 - (7 * slot_w + 6 * gap)) / 2.0

    for i, (cat, val, silver_t, gold_t) in enumerate(specs):
        sx = x0 + i * (slot_w + gap)
        cx = sx + slot_w / 2.0
        if val >= gold_t:
            tier = "GOLD"
            next_t = gold_t
            prog = 1.0
        elif val >= silver_t:
            tier = "SILVER"
            next_t = gold_t
            prog = (val - silver_t) / max(gold_t - silver_t, 1)
        else:
            tier = "BRONZE"
            next_t = silver_t
            prog = val / max(silver_t, 1)
        prog = max(0.08, min(1.0, prog))
        rank_ch, accent_col, _ = metal_specs[tier]

        # Slot frame + spotlight cone
        card.body.append(
            f'<rect x="{sx:.1f}" y="76" width="{slot_w}" height="244" rx="14" fill="#14161A" stroke="#23262C" stroke-width="1"/>'
            f'<polygon points="{cx - 20:.1f},76 {cx + 20:.1f},76 {cx + 56:.1f},244 {cx - 56:.1f},244" fill="url(#spot-beam)"/>'
        )

        # 3D Pedestal
        card.body.append(
            f'<path d="M{cx - 38:.1f},214 L{cx - 38:.1f},236 A38 10 0 0 0 {cx + 38:.1f},236 L{cx + 38:.1f},214 Z" fill="#1E2128"/>'
            f'<ellipse cx="{cx:.1f}" cy="214" rx="38" ry="10" fill="#2A2E37" stroke="#3B404C" stroke-width="1"/>'
        )

        # Floating 3D Trophy Cup
        delay_s = f"animation-delay:{i * 0.28:.2f}s" if not STATIC_MODE else ""
        flt_cls = "t-float" if not STATIC_MODE else ""
        grad_id = f"url(#metal-{tier})"
        card.body.append(
            f'<g class="{flt_cls}" style="{delay_s}">'
            # Handles
            f'<path d="M{cx - 24:.1f},122 C{cx - 42:.1f},122 {cx - 40:.1f},152 {cx - 20:.1f},152" stroke="{grad_id}" stroke-width="4.5" fill="none"/>'
            f'<path d="M{cx + 24:.1f},122 C{cx + 42:.1f},122 {cx + 40:.1f},152 {cx + 20:.1f},152" stroke="{grad_id}" stroke-width="4.5" fill="none"/>'
            # Cup body
            f'<path d="M{cx - 25:.1f},114 L{cx + 25:.1f},114 L{cx + 18:.1f},156 Q{cx:.1f},172 {cx - 18:.1f},156 Z" fill="{grad_id}"/>'
            # Rim ellipse
            f'<ellipse cx="{cx:.1f}" cy="114" rx="25" ry="5.5" fill="{accent_col}" stroke="#0F1012" stroke-opacity="0.25" stroke-width="1"/>'
            # Stem & base
            f'<rect x="{cx - 4.5:.1f}" y="162" width="9" height="18" fill="{grad_id}"/>'
            f'<path d="M{cx - 18:.1f},188 L{cx + 18:.1f},188 L{cx + 13:.1f},178 L{cx - 13:.1f},178 Z" fill="{grad_id}"/>'
            # Engraved rank letter with subtle highlight bevel
            + card.text(cx, 147, rank_ch, "bricolage-800", 22, "#FFF6CC", anchor="middle", extra='opacity="0.35"')
            + card.text(cx, 146, rank_ch, "bricolage-800", 22, "#241907", anchor="middle")
            + "</g>"
        )

        # Category, value, progress bar
        card.body.append(
            card.text(cx, 260, cat.upper(), "mono-400", 11, "#A29C94", anchor="middle")
            + card.text(cx, 282, f"{val} · {tier}", "bricolage-700", 14, accent_col, anchor="middle")
            + f'<rect x="{sx + 20:.1f}" y="295" width="{slot_w - 40:.1f}" height="6" rx="3" fill="#1E2025"/>'
            + f'<rect x="{sx + 20:.1f}" y="295" width="{(slot_w - 40) * prog:.1f}" height="6" rx="3" fill="{accent_col}"/>'
        )

    card.add_sample_badge(data["data_source"])
    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 9: GitHub Achievements (Hexagon badges with original glyphs, 1280 x 280)
# ---------------------------------------------------------------------------
def render_achievements(data: dict[str, Any], fonts: FontBank) -> str:
    card = SvgCard(1280, 280, fonts)
    earned = list(data["achievements"])

    # Fill up to 4 slots with locked preview milestones if user has < 4 unlocked
    earned_names = {a["name"] for a in earned}
    for candidate in ["Quickdraw", "Starstruck", "Pair Extraordinaire", "Galaxy Brain"]:
        if len(earned) >= 4:
            break
        if candidate not in earned_names:
            earned.append({"name": candidate, "tier": "", "earned": False})

    badge_styles = {
        "Pull Shark": ("#FF8A3D", "M-18,6 Q-10,-16 6,-12 L2,-2 L16,4 Q2,12 -18,6 Z M-12,12 L16,12"),
        "YOLO": ("#FFD45C", "M4,-18 L-10,2 L1,2 L-4,18 L12,-2 L1,-2 Z"),
        "Quickdraw": ("#8FD694", "M0,-16 A16,16 0 1,0 16,0 M0,-16 L0,-20 M0,-4 L0,4 L7,8"),
        "Starstruck": ("#FF9EB1", "M0,-17 L4.8,-5.5 L17,-4.2 L7.8,4.1 L10.5,16.2 L0,9.8 L-10.5,16.2 L-7.8,4.1 L-17,-4.2 L-4.8,-5.5 Z"),
        "Pair Extraordinaire": ("#8FD694", "M-12,-4 A6,6 0 1,1 -12,8 A6,6 0 1,1 -12,-4 M12,-4 A6,6 0 1,1 12,8 A6,6 0 1,1 12,-4 M-6,2 L6,2"),
        "Galaxy Brain": ("#FFD45C", "M0,-16 C10,-16 16,-8 14,2 C13,10 6,15 0,15 C-6,15 -13,10 -14,2 C-16,-8 -10,-16 0,-16 Z M0,-10 L0,9 M-7,-2 L7,-2"),
    }

    if not STATIC_MODE:
        card.styles.append(
            "@keyframes hexFlip{0%,72%{transform:scaleX(1);}84%{transform:scaleX(0.06);}96%,100%{transform:scaleX(1);}}"
            ".hex-anim{transform-box:fill-box;transform-origin:center;animation:hexFlip 7.5s ease-in-out infinite;}"
        )

    card.body.append(
        card.text(36, 40, "GITHUB ACHIEVEMENTS", "bricolage-800", 22, "#F3EEE6")
        + card.text(36, 60, f"Scraped from github.com/{data['username']}?tab=achievements", "mono-400", 11.5, "#A29C94")
    )

    n = len(earned)
    spacing = min(280.0, 1120.0 / max(n, 1))
    start_cx = 640.0 - ((n - 1) * spacing) / 2.0

    def hex_pts(cx: float, cy: float, r: float) -> str:
        return " ".join(
            f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )

    for i, ach in enumerate(earned):
        cx = start_cx + i * spacing
        cy = 152.0
        col, g_path = badge_styles.get(ach["name"], ("#FF8A3D", "M0,-14 L12,10 L-12,10 Z"))
        is_earned = ach.get("earned", True)
        op = "1" if is_earned else "0.42"
        dash = "" if is_earned else ' stroke-dasharray="5 4"'
        anim_cls = "hex-anim" if (is_earned and not STATIC_MODE) else ""
        delay_s = f"animation-delay:{i * 1.1:.1f}s" if (is_earned and not STATIC_MODE) else ""

        tier = ach.get("tier", "")
        tier_chip = ""
        if tier:
            tier_chip = (
                f'<rect x="{cx + 22:.1f}" y="{cy + 28:.1f}" width="32" height="20" rx="10" fill="{col}" stroke="#0F1012" stroke-width="2"/>'
                + card.text(cx + 38, cy + 41.5, tier, "mono-400", 11, "#0F1012", anchor="middle")
            )

        status_txt = "UNLOCKED" if is_earned else "NEXT MILESTONE"
        card.body.append(
            f'<g opacity="{op}">'
            f'<g class="{anim_cls}" style="{delay_s}">'
            f'<polygon points="{hex_pts(cx, cy, 58)}" fill="#181B20" stroke="{col}" stroke-width="2.5"{dash}/>'
            f'<polygon points="{hex_pts(cx, cy, 48)}" fill="{col}" fill-opacity="0.14"/>'
            f'<g transform="translate({cx:.1f},{cy:.1f}) scale(1.25)">'
            f'<path d="{g_path}" stroke="{col}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
            f'</g>'
            + tier_chip
            + "</g>"
            + card.text(cx, 236, ach["name"], "bricolage-700", 15, "#F3EEE6" if is_earned else "#A29C94", anchor="middle")
            + card.text(cx, 255, status_txt, "mono-400", 10.5, col if is_earned else "#6E6A63", anchor="middle")
            + "</g>"
        )

    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming (4 solid-colour cards inside 1280 x 260)
# ---------------------------------------------------------------------------
def render_competitive(fonts: FontBank, icons: dict[str, Any]) -> str:
    card = SvgCard(1280, 260, fonts)

    card.defs.append(
        '<linearGradient id="shine-g" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '<stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.38"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '</linearGradient>'
    )
    if not STATIC_MODE:
        card.styles.append(
            "@keyframes cpFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-5px);}}"
            "@keyframes cpShine{0%,60%{transform:translateX(-340px) skewX(-20deg);}95%,100%{transform:translateX(380px) skewX(-20deg);}}"
            ".cp-card{animation:cpFloat 4.2s ease-in-out infinite;}"
            ".cp-shine{animation:cpShine 5.5s ease-in-out infinite;}"
        )

    card.body.append(
        card.text(36, 40, "COMPETITIVE PROGRAMMING", "bricolage-800", 22, "#F3EEE6")
        + card.text(36, 58, "Problem solving across 4 platforms", "mono-400", 11.5, "#A29C94")
    )

    cw, ch, gap = 288.0, 166.0, 18.0
    x0, y0 = 36.0, 74.0

    for i, cp in enumerate(PROFILE["competitive"]):
        cx = x0 + i * (cw + gap)
        ic = icons[cp["slug"]]
        clip_id = f"cp-clip-{i}"
        card.defs.append(f'<clipPath id="{clip_id}"><rect x="{cx:.1f}" y="{y0}" width="{cw}" height="{ch}" rx="14"/></clipPath>')

        flt_cls = "cp-card" if not STATIC_MODE else ""
        delay = f"animation-delay:{i * 0.45:.2f}s" if not STATIC_MODE else ""
        shine = f'<rect class="cp-shine anim-only" x="{cx:.1f}" y="{y0}" width="90" height="{ch}" fill="url(#shine-g)"/>' if not STATIC_MODE else ""

        badge_w = card.measure(cp["badge"], "mono-400", 10.5) + 16
        card.body.append(
            f'<g class="{flt_cls}" style="{delay}">'
            f'<g clip-path="url(#{clip_id})">'
            f'<rect x="{cx:.1f}" y="{y0}" width="{cw}" height="{ch}" rx="14" fill="{cp["bg"]}"/>'
            # Big faded watermark logo
            f'<g transform="translate({cx + cw - 92:.1f},{y0 + 48:.1f}) scale(3.4)" opacity="0.09">'
            f'<path d="{ic["path"]}" fill="#0F1012"/></g>'
            + shine
            + f'</g>'
            # Top row: small logo + platform + badge
            + f'<g transform="translate({cx + 18:.1f},{y0 + 18:.1f}) scale(0.85)"><path d="{ic["path"]}" fill="#0F1012"/></g>'
            + card.text(cx + 46, y0 + 33, cp["platform"], "bricolage-700", 16, "#0F1012")
            + f'<rect x="{cx + cw - badge_w - 16:.1f}" y="{y0 + 17:.1f}" width="{badge_w:.1f}" height="22" rx="11" fill="#0F1012" fill-opacity="0.14"/>'
            + card.text(cx + cw - 16 - badge_w / 2, y0 + 31.5, cp["badge"], "mono-400", 10.5, "#0F1012", anchor="middle")
            # Big metric
            + card.text(cx + 18, y0 + 96, cp["metric"], "bricolage-800", 40, "#0F1012")
            + card.text(cx + 18, y0 + 120, cp["sub"], "bricolage-500", 12.5, "#1E2025")
            # Progress bar
            + f'<rect x="{cx + 18:.1f}" y="{y0 + 138:.1f}" width="{cw - 36:.1f}" height="7" rx="3.5" fill="#0F1012" fill-opacity="0.18"/>'
            + f'<rect x="{cx + 18:.1f}" y="{y0 + 138:.1f}" width="{(cw - 36) * cp["progress"]:.1f}" height="7" rx="3.5" fill="#0F1012"/>'
            + "</g>"
        )

    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 11: Pinned-Repo Style Project Cards (4 half-cards 630 x 220)
# ---------------------------------------------------------------------------
def render_project_card(proj: dict[str, Any], idx: int, fonts: FontBank, icons: dict[str, Any]) -> str:
    card = SvgCard(630, 220, fonts, bg=proj["bg"], border="#26292E")

    card.defs.append(
        '<linearGradient id="p-shine" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '<stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.32"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>'
        '</linearGradient>'
    )
    if not STATIC_MODE:
        card.styles.append(
            f"@keyframes pSweep{{0%,65%{{transform:translateX(-260px) skewX(-20deg);}}96%,100%{{transform:translateX(760px) skewX(-20deg);}}}}"
            f".p-shine{{animation:pSweep 6.2s ease-in-out {idx * 0.7:.1f}s infinite;}}"
        )

    if not STATIC_MODE:
        card.body.append('<rect class="p-shine anim-only" x="0" y="0" width="120" height="220" fill="url(#p-shine)"/>')

    # Repo icon + repo name + Public chip + stars
    repo_icon = (
        '<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8Z" fill="#0F1012"/>'
    )
    name_size = 20.0
    name_w = card.measure(proj["name"], "bricolage-800", name_size)
    if name_w > 395.0:
        name_size = 17.5
        name_w = card.measure(proj["name"], "bricolage-800", name_size)
    pub_x = min(480.0, 54 + name_w + 14)

    card.body.append(
        f'<g transform="translate(26,28) scale(1.2)">{repo_icon}</g>'
        + card.text(54, 43, proj["name"], "bricolage-800", name_size, "#0F1012")
        + f'<rect x="{pub_x:.1f}" y="25" width="58" height="22" rx="11" fill="none" stroke="#0F1012" stroke-opacity="0.45" stroke-width="1.3"/>'
        + card.text(pub_x + 29, 39.5, "Public", "mono-400", 10.5, "#0F1012", anchor="middle")
    )

    if proj.get("stars", 0) > 0:
        star_txt = f"★ {proj['stars']}"
        card.body.append(card.text(602, 41, star_txt, "mono-400", 13, "#0F1012", anchor="end"))

    # Two-line wrapped description measured via hmtx
    lines = fonts.wrap_lines(proj["description"], "bricolage-500", 14.5, 574.0, max_lines=2)
    for l_i, ln in enumerate(lines):
        card.body.append(card.text(26, 86 + l_i * 23, ln, "bricolage-500", 14.5, "#17181C"))

    # Language pill + tech-logo chips at bottom
    lang_txt = proj["language"]
    lw = card.measure(lang_txt, "mono-400", 11.5) + 32
    card.body.append(
        f'<rect x="26" y="164" width="{lw:.1f}" height="28" rx="14" fill="#0F1012"/>'
        f'<circle cx="40" cy="178" r="4.5" fill="{proj["bg"]}"/>'
        + card.text(50, 182, lang_txt, "mono-400", 11.5, "#F3EEE6")
    )

    tx = 26 + lw + 12
    for slug in proj["tech"]:
        ic = icons[slug]
        t_lbl = ic["title"]
        cw_chip = card.measure(t_lbl, "mono-400", 11) + 34
        if tx + cw_chip > 606:
            break
        card.body.append(
            f'<rect x="{tx:.1f}" y="164" width="{cw_chip:.1f}" height="28" rx="14" fill="#0F1012" fill-opacity="0.14" stroke="#0F1012" stroke-opacity="0.22" stroke-width="1"/>'
            f'<g transform="translate({tx + 9:.1f},170.5) scale(0.62)"><path d="{ic["path"]}" fill="#0F1012"/></g>'
            + card.text(tx + 27, 182, t_lbl, "mono-400", 11, "#0F1012")
        )
        tx += cw_chip + 8

    return card.to_xml()


# ---------------------------------------------------------------------------
# Card 12: 7 Link Buttons + Monospace Footer
# ---------------------------------------------------------------------------
def render_link_button(link: dict[str, Any], idx: int, fonts: FontBank, icons: dict[str, Any]) -> str:
    card = SvgCard(172, 58, fonts, radius=14)
    ic = icons[link["slug"]]
    acc = link["accent"]

    card.defs.append(
        f'<linearGradient id="btn-glow-{idx}" x1="0%" y1="0%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="{acc}" stop-opacity="0.15"/>'
        f'<stop offset="50%" stop-color="{acc}" stop-opacity="1"/>'
        f'<stop offset="100%" stop-color="{acc}" stop-opacity="0.15"/>'
        f'</linearGradient>'
    )
    if not STATIC_MODE:
        card.styles.append(
            f"@keyframes glowPulse{{0%,100%{{opacity:0.55;transform:scaleX(0.72);}}50%{{opacity:1;transform:scaleX(1);}}}}"
            f".g-line{{transform-box:fill-box;transform-origin:center;animation:glowPulse 2.8s ease-in-out {idx * 0.25:.2f}s infinite;}}"
        )

    lbl = link["label"]
    lbl_w = card.measure(lbl, "bricolage-700", 13.5)
    total_w = 24 + lbl_w
    sx = (172.0 - total_w) / 2.0

    card.body.append(
        f'<g transform="translate({sx:.1f},18.5) scale(0.78)"><path d="{ic["path"]}" fill="{acc}"/></g>'
        + card.text(sx + 25, 33, lbl, "bricolage-700", 13.5, "#F3EEE6")
        + f'<rect class="g-line" x="22" y="48" width="128" height="3" rx="1.5" fill="url(#btn-glow-{idx})"/>'
    )
    return card.to_xml()


def render_footer(fonts: FontBank) -> str:
    card = SvgCard(1280, 92, fonts)
    msg = PROFILE["footer_text"]
    font_k = "mono-400"
    size = 16.5
    char_w = card.measure("M", font_k, size)
    full_w = len(msg) * char_w
    start_x = (1280.0 - full_w - 28.0) / 2.0

    if not STATIC_MODE:
        card.styles.append(
            "@keyframes fCursor{0%,49%{opacity:1;}50%,100%{opacity:0;}}"
            ".f-cur{animation:fCursor 0.9s steps(1) infinite;}"
        )

    card.body.append(card.text(start_x, 52, "$", font_k, size, "#FF8A3D"))
    tx = start_x + 22.0

    if STATIC_MODE:
        card.body.append(
            card.text(tx, 52, msg, font_k, size, "#F3EEE6")
            + f'<rect x="{tx + full_w + 4:.1f}" y="37" width="10" height="19" rx="1.5" fill="#FF8A3D"/>'
        )
    else:
        n = len(msg)
        kt = ";".join(f"{0.45 * k / n:.4f}" for k in range(n + 1)) + ";0.88;0.96;1"
        vals = ";".join(f"{k * char_w:.1f}" for k in range(n + 1)) + f";{full_w:.1f};0;0"
        xvals = ";".join(f"{tx + 4 + k * char_w:.1f}" for k in range(n + 1)) + f";{tx + 4 + full_w:.1f};{tx + 4:.1f};{tx + 4:.1f}"
        card.defs.append(
            f'<clipPath id="footer-clip"><rect x="{tx:.1f}" y="20" width="0" height="50">'
            f'<animate attributeName="width" dur="11s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/>'
            f'</rect></clipPath>'
        )
        card.body.append(
            f'<g clip-path="url(#footer-clip)">' + card.text(tx, 52, msg, font_k, size, "#F3EEE6") + "</g>"
            + f'<rect class="f-cur" x="{tx + 4:.1f}" y="37" width="10" height="19" rx="1.5" fill="#FF8A3D">'
            + f'<animate attributeName="x" dur="11s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{xvals}"/>'
            + "</rect>"
        )

    return card.to_xml()


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    fonts = FontBank()
    icons = load_icons()
    data = fetch_github_data(PROFILE["username"])
    print(f"Data source: {data['data_source']} | user={data['username']} | yearly={data['yearly_contributions']} | achievements={len(data['achievements'])}")

    outputs: dict[str, str] = {
        "header.svg": render_header(data, fonts, icons),
        "about.svg": render_about(data, fonts),
        "tech-stack.svg": render_tech_stack(fonts, icons),
        "stats.svg": render_stats(data, fonts),
        "languages.svg": render_languages(data, fonts),
        "streak.svg": render_streak(data, fonts),
        "tetris.svg": render_tetris(data, fonts),
        "activity.svg": render_activity(data, fonts),
        "trophies.svg": render_trophies(data, fonts),
        "achievements.svg": render_achievements(data, fonts),
        "competitive.svg": render_competitive(fonts, icons),
        "footer.svg": render_footer(fonts),
    }

    for i, proj in enumerate(PROFILE["projects"], start=1):
        outputs[f"project-{i}.svg"] = render_project_card(proj, i - 1, fonts, icons)

    for i, link in enumerate(PROFILE["links"], start=1):
        slug = link["slug"]
        outputs[f"link-{slug}.svg"] = render_link_button(link, i - 1, fonts, icons)

    for fname, svg_content in outputs.items():
        out_path = CARDS_DIR / fname
        out_path.write_text(svg_content, encoding="utf-8")
        print(f"  wrote {fname} ({len(svg_content) // 1024} KB)")


if __name__ == "__main__":
    main()
