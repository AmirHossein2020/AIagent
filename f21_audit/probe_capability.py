"""Throwaway capability probe for the F21 audit (not the crawler).

The Phase 1 report must separate "this capability exists" from "this capability
is proposed". This probe answers only one question with evidence:

    can the primitives already in the repository reach a *public external*
    site, extract its observable structure, obey robots.txt, and take
    screenshots -- or is any of that unavailable in this environment?

It reuses `f19_browser.browser.browser_context` exactly as F19 does, so a
success here is evidence that the *existing* browser layer is reusable for
inspection. It deliberately does not crawl, does not persist a spec, and is
not imported by anything. Two pages, one host, one second apart.

    venv/Scripts/python.exe f21_audit/probe_capability.py [url]
"""

import json
import sys
import time
import urllib.parse
import urllib.robotparser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import requests  # noqa: E402

from f19_browser.browser import browser_context  # noqa: E402

OUT = Path(__file__).resolve().parent / "probe"
SHOTS = OUT / "shots"
UA = "AIDeveloper-Reconstruction-Probe/0.1 (+audit; 2 requests; obeys robots.txt)"
MAX_PAGES = 2
POLITE_DELAY = 1.0

# One JS expression, so the probe measures the same DOM twice with no drift.
PAGE_FACTS = """() => {
  const seen = el => {
    const s = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return {
      font_family: s.fontFamily, font_size: s.fontSize, font_weight: s.fontWeight,
      color: s.color, background: s.backgroundColor,
      width: Math.round(r.width), height: Math.round(r.height),
      radius: s.borderRadius, display: s.display,
    };
  };
  const text = el => (el.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 80);
  const pick = sel => { const el = document.querySelector(sel); return el ? {tag: el.tagName.toLowerCase(), text: text(el), style: seen(el)} : null; };
  const counts = {};
  for (const el of document.querySelectorAll("body *")) {
    const tag = el.tagName.toLowerCase();
    counts[tag] = (counts[tag] || 0) + 1;
  }
  const colours = {};
  for (const el of document.querySelectorAll("body, header, nav, main, section, footer, a, button, h1, h2, p, table")) {
    const s = getComputedStyle(el);
    for (const value of [s.color, s.backgroundColor]) {
      if (value && value !== "rgba(0, 0, 0, 0)") colours[value] = (colours[value] || 0) + 1;
    }
  }
  const fonts = {};
  for (const el of document.querySelectorAll("body, h1, h2, p, a, button, input")) {
    const family = getComputedStyle(el).fontFamily;
    if (family) fonts[family] = (fonts[family] || 0) + 1;
  }
  return {
    url: location.href,
    title: document.title,
    lang: document.documentElement.lang || "",
    meta_description: (document.querySelector('meta[name="description"]') || {}).content || "",
    landmarks: {
      header: document.querySelectorAll("header").length,
      nav: document.querySelectorAll("nav").length,
      main: document.querySelectorAll("main").length,
      footer: document.querySelectorAll("footer").length,
      section: document.querySelectorAll("section").length,
      aside: document.querySelectorAll("aside").length,
    },
    samples: {
      header: pick("header"), nav: pick("nav"), main: pick("main"),
      h1: pick("h1"), h2: pick("h2"), p: pick("main p, p"),
      a: pick("main a, a"), button: pick("button"),
      card: pick("article, .card, li"),
    },
    headings: [...document.querySelectorAll("h1, h2, h3")]
      .slice(0, 12).map(el => el.tagName.toLowerCase() + ": " + text(el)),
    nav_links: [...document.querySelectorAll("nav a[href]")]
      .slice(0, 25).map(el => ({text: text(el), href: el.href})),
    links: {
      total: document.querySelectorAll("a[href]").length,
      internal: [...document.querySelectorAll("a[href]")].filter(el => el.host === location.host).length,
      external_hosts: [...new Set([...document.querySelectorAll("a[href]")]
        .filter(el => el.host && el.host !== location.host).map(el => el.host))].slice(0, 10),
    },
    forms: [...document.querySelectorAll("form")].slice(0, 5).map(form => ({
      action: form.getAttribute("action"), method: (form.getAttribute("method") || "get").toUpperCase(),
      controls: [...form.elements].slice(0, 12).map(el => ({
        tag: el.tagName.toLowerCase(), type: el.type || "", name: el.name || "",
        label: (el.labels && el.labels[0] ? text(el.labels[0]) : (el.getAttribute("aria-label") || el.placeholder || "")),
        required: !!el.required,
      })),
    })),
    interactive: {
      buttons: document.querySelectorAll("button, [role=button], input[type=submit]").length,
      inputs: document.querySelectorAll("input, textarea, select").length,
      details_or_summary: document.querySelectorAll("details, summary").length,
      aria_expanded: document.querySelectorAll("[aria-expanded]").length,
      anchors_with_hash: [...document.querySelectorAll('a[href^="#"]')].length,
    },
    tables: {
      count: document.querySelectorAll("table").length,
      rows: document.querySelectorAll("table tr").length,
      headers: [...document.querySelectorAll("table th")].slice(0, 8).map(text),
    },
    lists: { ul: document.querySelectorAll("ul").length, ol: document.querySelectorAll("ol").length, li: document.querySelectorAll("li").length },
    images: {
      count: document.querySelectorAll("img").length,
      with_alt: [...document.querySelectorAll("img")].filter(el => el.alt).length,
      sources: [...document.querySelectorAll("img[src]")].slice(0, 8).map(el => ({src: el.src, alt: el.alt || "", w: el.naturalWidth, h: el.naturalHeight})),
    },
    stylesheets: [...document.styleSheets].map(sheet => sheet.href).filter(Boolean).slice(0, 8),
    element_counts: Object.fromEntries(Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 15)),
    palette: Object.entries(colours).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([value, n]) => ({value, uses: n})),
    typography: Object.entries(fonts).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([family, n]) => ({family, uses: n})),
    overflow: {
      scroll: document.documentElement.scrollWidth,
      client: document.documentElement.clientWidth,
    },
  };
}"""


def robots(url):
    """What robots.txt says about *our* user agent and this path.

    The first version of this probe read every ``Disallow:`` line regardless of
    its ``User-agent:`` group, and therefore reported python.org's root as
    forbidden: ``/`` is disallowed for HTTrack, puf and MSIECrawler, not for
    ``*``. Group-aware parsing is not a detail that can be hand-rolled in a
    crawl loop, so the probe uses the stdlib parser instead.
    """
    parsed = urllib.parse.urlparse(url)
    target = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        response = requests.get(target, timeout=15, headers={"User-Agent": UA})
    except Exception as error:  # noqa: BLE001 - evidence, not a gate
        return {"url": target, "status": 0, "error": f"{type(error).__name__}: {error}"[:200]}
    text = response.text or ""
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(text.splitlines())
    crawl_delay = parser.crawl_delay(UA)
    return {
        "url": target,
        "status": response.status_code,
        "crawl_delay": "" if crawl_delay is None else str(crawl_delay),
        "can_fetch_root": parser.can_fetch(UA, url),
        "can_fetch_paths": {
            path: parser.can_fetch(UA, f"{parsed.scheme}://{parsed.netloc}{path}")
            for path in ("/", "/webstats/", "/~guido/orlijn/", "/docs/")
        },
        "rules": [
            line.strip() for line in text.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ][:10],
    }


def related_internal_links(facts, limit=8):
    host = urllib.parse.urlparse(facts["url"]).netloc
    seen, links = set(), []
    for link in facts["nav_links"]:
        parsed = urllib.parse.urlparse(link["href"])
        if parsed.netloc != host or not parsed.path or parsed.path in seen:
            continue
        if parsed.path.endswith((".png", ".jpg", ".svg", ".pdf", ".zip", ".css", ".js")):
            continue
        seen.add(parsed.path)
        links.append({"text": link["text"], "url": link["href"]})
    return links[:limit]


def main(argv):
    url = (argv[1] if len(argv) > 1 else "https://www.python.org/").strip()
    SHOTS.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    report = {"probe_url": url, "user_agent": UA, "max_pages": MAX_PAGES}

    report["robots"] = robots(url)
    print("robots:", json.dumps(report["robots"])[:300])

    pages = []
    with browser_context(headless=True) as context:
        context.set_extra_http_headers({"User-Agent": UA})
        page = context.new_page()
        pending = [url]
        while pending and len(pages) < MAX_PAGES:
            target = pending.pop(0)
            page_started = time.monotonic()
            try:
                response = page.goto(target, wait_until="domcontentloaded", timeout=30_000)
            except Exception as error:  # noqa: BLE001
                pages.append({"url": target, "error": f"{type(error).__name__}: {error}"[:300]})
                print("goto failed:", target, str(error)[:160])
                continue
            facts = page.evaluate(PAGE_FACTS)
            facts["status"] = response.status if response else 0
            facts["seconds"] = round(time.monotonic() - page_started, 2)
            shot = SHOTS / f"page{len(pages) + 1}.png"
            page.screenshot(path=str(shot), full_page=False)
            facts["screenshot"] = shot.as_posix()
            pages.append(facts)
            if len(pages) == 1:
                # Mobile-only measurement: layout at a phone width, same page.
                # (`BrowserContext` has no set_viewport_size in playwright
                # 1.65; the per-page method is the one that exists.)
                page.set_viewport_size({"width": 390, "height": 844})
                page.wait_for_timeout(400)
                facts["mobile"] = page.evaluate(PAGE_FACTS)["overflow"]
                page.set_viewport_size({"width": 1280, "height": 900})
                page.wait_for_timeout(300)
                pending = [link["url"] for link in related_internal_links(facts, limit=2)]
                print("internal links discovered:", [link["url"] for link in related_internal_links(facts)])
            time.sleep(POLITE_DELAY)

    report["pages"] = pages
    report["seconds"] = round(time.monotonic() - started, 2)
    report["extracted"] = {
        "pages": len(pages),
        "headings": sum(len(item.get("headings", [])) for item in pages),
        "forms": sum(len(item.get("forms", [])) for item in pages),
        "internal_links": sum(item.get("links", {}).get("internal", 0) for item in pages),
        "images": sum(item.get("images", {}).get("count", 0) for item in pages),
        "palette_entries": sum(len(item.get("palette", [])) for item in pages),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "spec_probe.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nwrote", path)
    print("seconds:", report["seconds"], "| extracted:", json.dumps(report["extracted"]))
    for item in pages:
        if "error" in item:
            continue
        print(f"\n[{item['url']}] {item['status']} {item['seconds']}s | {item['title']!r}")
        print("  landmarks:", item["landmarks"])
        print("  headings:", item["headings"][:4])
        print("  forms:", json.dumps(item["forms"])[:200])
        print("  interactive:", item["interactive"], "| tables:", item["tables"]["count"], "| images:", item["images"]["count"])
        print("  palette:", item["palette"][:4])
        print("  typography:", item["typography"][:3])
        print("  overflow:", item["overflow"], "| mobile:", item.get("mobile"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
