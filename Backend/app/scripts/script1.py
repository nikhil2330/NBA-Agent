from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


PAGE_URL = "https://www.nba.com/stats/help/glossary"


@dataclass
class Entry:
    term: str
    definition: str
    formula: Optional[str] = None


# ----------------------------
# HTTP helpers
# ----------------------------
def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
        }
    )
    return s


def fetch_text(sess: requests.Session, url: str) -> str:
    r = sess.get(url, timeout=35)
    r.raise_for_status()
    return r.text


def fetch_json(sess: requests.Session, url: str) -> Any:
    r = sess.get(url, timeout=35)
    r.raise_for_status()
    return r.json()


# ----------------------------
# JSON extraction
# ----------------------------
def normalize(s: Optional[str]) -> Optional[str]:
    if s is None:
        return None
    s = str(s).replace("\u00a0", " ")
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s or None


def walk(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk(v)
    elif isinstance(obj, list):
        for it in obj:
            yield from walk(it)


def extract_entries_from_json(obj: Any) -> List[Entry]:
    """
    Very flexible extractor: finds dicts that have a term-like field and a definition field.
    """
    found: Dict[str, Entry] = {}
    junk = {"player", "team", "glossary", "stats", "help"}

    term_keys = ["term", "abbreviation", "abbr", "shortName", "short_name", "title", "name", "key"]
    def_keys = ["definition", "def", "description", "desc"]
    formula_keys = ["formula"]

    for node in walk(obj):
        if not isinstance(node, dict):
            continue

        keys_lower = {k.lower() for k in node.keys()}
        has_def = any(k in keys_lower for k in [k.lower() for k in def_keys])
        if not has_def:
            continue

        term = None
        for tk in term_keys:
            for k, v in node.items():
                if k.lower() == tk.lower():
                    term = v
                    break
            if term:
                break

        definition = None
        for dk in def_keys:
            for k, v in node.items():
                if k.lower() == dk.lower():
                    definition = v
                    break
            if definition:
                break

        formula = None
        for fk in formula_keys:
            for k, v in node.items():
                if k.lower() == fk.lower():
                    formula = v
                    break

        term = normalize(term)
        definition = normalize(definition)
        formula = normalize(formula)

        if not term or not definition:
            continue
        if term.lower() in junk:
            continue

        # Keep the best definition if duplicates
        key = term.lower()
        cur = found.get(key)
        if cur is None or len(definition) > len(cur.definition):
            found[key] = Entry(term=term, definition=definition, formula=formula)

    out = list(found.values())
    out.sort(key=lambda e: e.term.lower())
    return out


# ----------------------------
# HTML parsing helpers
# ----------------------------
def extract_next_data_json(html: str) -> Optional[Dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    tag = soup.find("script", id="__NEXT_DATA__", type="application/json")
    if not tag or not tag.string:
        return None
    try:
        return json.loads(tag.string)
    except Exception:
        return None


def discover_candidate_json_urls(html: str, base_url: str) -> List[str]:
    """
    Find any JSON endpoints referenced in the HTML.
    NBA pages sometimes embed prefetch JSON like /_next/data/... or call stats endpoints.
    """
    urls: Set[str] = set()

    # 1) _next/data json
    for m in re.findall(r'"/_next/data/[^"]+?\.json"', html):
        u = m.strip('"')
        urls.add(urljoin(base_url, u))

    # 2) any absolute/relative *.json
    for m in re.findall(r'https?://[^"\s]+?\.json', html):
        urls.add(m)
    for m in re.findall(r'"/[^"]+?\.json"', html):
        u = m.strip('"')
        urls.add(urljoin(base_url, u))

    # 3) NBA stats endpoints often have "stats2" or "cdn.nba"
    for m in re.findall(r'https?://[^"\s]+?(stats2|cdn\.nba)[^"\s]+', html):
        urls.add(m)

    return list(urls)


# ----------------------------
# Markdown
# ----------------------------
def to_markdown(entries: List[Entry]) -> str:
    out = []
    out.append("# NBA Stats Glossary\n")
    out.append(f"Source: {PAGE_URL}\n")

    for e in entries:
        out.append(f"## {e.term}")
        out.append(f"**Definition:** {e.definition}")
        if e.formula:
            out.append(f"**Formula:** {e.formula}")
        out.append("")
    return "\n".join(out).strip() + "\n"


# ----------------------------
# Main
# ----------------------------
def main():
    sess = _session()
    html = fetch_text(sess, PAGE_URL)

    # Try 1: __NEXT_DATA__
    entries: List[Entry] = []
    nd = extract_next_data_json(html)
    if nd:
        entries = extract_entries_from_json(nd)

    # Try 2: discover and scan candidate JSON URLs
    if len(entries) < 50:
        candidates = discover_candidate_json_urls(html, PAGE_URL)
        scanned = 0
        for url in candidates:
            try:
                j = fetch_json(sess, url)
            except Exception:
                continue
            scanned += 1
            extracted = extract_entries_from_json(j)
            if len(extracted) > len(entries):
                entries = extracted
            if len(entries) >= 150:
                break  # good enough

        # (optional) print debug if you want
        # print("Scanned json candidates:", scanned, "best entries:", len(entries))

    if len(entries) < 50:
        raise RuntimeError(
            f"Too few entries extracted ({len(entries)}). NBA may be blocking or hiding glossary payload."
        )

    md = to_markdown(entries)

    out_path = Path("app/kb/nba_glossary.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    print(f"✅ Extracted {len(entries)} entries")
    print(f"✅ Wrote: {out_path}")


if __name__ == "__main__":
    main()