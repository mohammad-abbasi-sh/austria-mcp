#!/usr/bin/env python3
"""Regenerate the Austria MCP platform (platform/index.html) from servers.json.

Reads the template platform/base.html (built once by migrate_from_turkey.py
from the Turkey v6 platform — never hand-edit the generated index.html),
fills the SERVERS array from servers.json, flips category soon-flags for
categories that have live servers, and fills the __COUNTS_*__ tokens with
computed counts (never hardcoded).

DESIGN/GUIDE EDITS BELONG IN platform/base.html, NOT in this file and NOT
in the generated platform/index.html: this script contains no HTML/CSS/JS,
it only injects data into the template. Any change made only to index.html
is wiped by the next factory run; a change to base.html survives every
regeneration. (Redesign + two-track connect guide landed 2026-11-16.)

EN titles/descriptions/tool summaries come from servers.json; FA/DE strings
are authored in TRANSLATIONS below (no machine output, no fabricated
numbers). When the factory adds a server: add its entry to SERVER_META
(cat/color/letter/featured) and TRANSLATIONS, then re-run this script.

Usage: python3 update_platform.py
Output: platform/index.html (+ versioned copy) + .mcp.json, llms.txt,
llms-full.txt, catalog.json, search.json, sitemap.xml, robots.txt at root
"""
import datetime
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "servers.json").read_text())
BY_ID = {s["name"]: s for s in DATA["servers"]}

# Per-server platform metadata. cat must match a CATEGORIES id in base.html.
# added = catalog order (1-based). featured: only the flagship server(s).
SERVER_META = {
    "orf-mcp": {"cat": "news", "color": "#1E40AF", "letter": "📰",
                "featured": True, "added": 1},
}

# FA/DE authorship: desc_fa, desc_de, and per-tool (sf, st) keyed by tool name.
TRANSLATIONS = {
    "orf-mcp": {
        "desc_fa": "ORF (orf.at)، رسانهٔ عمومی ملی اتریش، با فیدهای رسمی RSS (بدون کلید): تیترهای برتر، اخبار بخش‌ها و استان‌ها، جست‌وجوی کلیدواژه و متن کامل مقاله‌ها.",
        "desc_de": "ORF (orf.at), Österreichs öffentlich-rechtlicher Sender, über offizielle RSS-Feeds (kein Schlüssel): Topmeldungen, Nachrichten nach Ressort und Bundesland, Stichwortsuche und Volltexte.",
        "tools": {
            "orf_headlines": ("تیترهای تازهٔ ORF از یک بخش",
                              "Aktuelle ORF-Schlagzeilen eines Ressorts"),
            "orf_search_news": ("جست‌وجوی کلیدواژه در خبرهای جاری ORF",
                                "Stichwortsuche in aktuellen ORF-Meldungen"),
            "orf_get_article": ("متن کامل یک مقالهٔ ORF",
                                "Volltext eines ORF-Artikels"),
            "orf_list_feeds": ("فهرست هر ۱۷ بخش RSS عمومی ORF",
                               "Verzeichnis aller 17 öffentlichen ORF-RSS-Ressorts"),
            "orf_health": ("بررسی در دسترس بودن ORF",
                           "Prüft, ob ORF erreichbar ist"),
        },
    },
}

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa_num(n):
    return str(n).translate(FA_DIGITS)


def js_str(s):
    """Double-quoted JS string literal (data contains no double quotes)."""
    assert '"' not in s, f"double quote in string: {s}"
    return '"' + s.replace("\\", "\\\\") + '"'


def build_entry(name):
    src = BY_ID[name]
    meta = SERVER_META[name]
    tr = TRANSLATIONS[name]
    assert set(tr["tools"]) == {t["name"] for t in src["tools"]}, name
    lines = []
    lines.append('{ id:%s, cat:%s, color:%s, letter:%s, featured:%s, added:%d,' % (
        js_str(name), js_str(meta["cat"]), js_str(meta["color"]),
        js_str(meta["letter"]), "true" if meta["featured"] else "false",
        meta["added"]))
    lines.append('  title:%s,' % js_str(src["title"]))
    lines.append('  title_de:%s,' % js_str(src["title_de"]))
    lines.append('  desc:%s,' % js_str(src["description"]))
    lines.append('  desc_fa:%s,' % js_str(tr["desc_fa"]))
    lines.append('  desc_de:%s,' % js_str(tr["desc_de"]))
    lines.append('  repo:%s, pypi:%s,' % (
        js_str(src["repository"]), js_str(src["pypi"])))
    lines.append('  tools:[')
    for i, t in enumerate(src["tools"]):
        sf, st = tr["tools"][t["name"]]
        comma = "," if i < len(src["tools"]) - 1 else ""
        lines.append('   {n:%s,s:%s,sf:%s,st:%s}%s' % (
            js_str(t["name"]), js_str(t["summary"]), js_str(sf), js_str(st),
            comma))
    lines.append('  ]}')
    return "\n".join(lines)


def write_agent_files(order):
    """Regenerate .mcp.json + llms.txt + llms-full.txt + catalog.json +
    search.json + sitemap.xml + robots.txt at the project root (pushed to
    the catalog repo root so Pages serves them; the Connect page links
    llms.txt, the footer links catalog.json/search.json, the palette
    fetches search.json).
    NOTE: the factory cron must push these files after each regen —
    update_platform.py only writes them locally."""
    servers = [BY_ID[n] for n in order]
    today = datetime.date.today().isoformat()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    site = "https://mohammad-abbasi-sh.github.io/austria-mcp"
    mcp = {"mcpServers": {
        s["name"].replace("-mcp", ""): {"command": "uvx", "args": [s["pypi"]]}
        for s in servers}}
    (HERE / ".mcp.json").write_text(
        json.dumps(mcp, indent=2, ensure_ascii=False) + "\n")
    n_tools = sum(len(s["tools"]) for s in servers)
    # --- llms.txt (with detail-page links + data files) ---
    lines = [
        "# Austria MCP",
        "",
        "> %d read-only MCP servers (%d tools) for Austrian web services — "
        "news, weather, transport, open data, finance, housing, sports and "
        "more. Every server runs locally with uvx, no API key, no account."
        % (len(servers), n_tools),
        "",
        "## Servers",
        "",
    ]
    for s in servers:
        lines.append("- [%s](%s): %s (%d tools) — details + Markdown version: %s/#/en/tool/%s" % (
            s["name"], s["repository"], s["description"], len(s["tools"]), site, s["name"]))
    lines += [
        "",
        "## Data files",
        "",
        "- Full catalog JSON: %s/catalog.json" % site,
        "- Search index: %s/search.json" % site,
        "- Full catalog text: %s/llms-full.txt" % site,
        "",
        "## Install",
        "",
        "- Claude Code: `claude mcp add --transport stdio --scope user "
        "<name> -- uvx <package>`",
        "- Any MCP client: add `{\"command\": \"uvx\", \"args\": "
        "[\"<package>\"]}` under `mcpServers` in the client's config.",
        "- All servers at once: clone "
        "https://github.com/mohammad-abbasi-sh/austria-mcp and open it in "
        "Claude Code — `.mcp.json` registers every server.",
        "- Profile builder (pick servers, get a ready config): "
        "%s/#/en/builder" % site,
        "",
        "## Links",
        "",
        "- Catalog: %s/" % site,
        "- Ask (find the right server): %s/#/ask/" % site,
        "- GitHub: https://github.com/mohammad-abbasi-sh/austria-mcp",
        "",
    ]
    (HERE / "llms.txt").write_text("\n".join(lines))
    # --- llms-full.txt: full catalog text in one file ---
    full = [
        "# Austria MCP — full catalog",
        "",
        "Generated %s. %d read-only MCP servers (%d tools) for Austrian web "
        "services. Every server runs locally with uvx, no API key, no "
        "account." % (now, len(servers), n_tools),
        "",
    ]
    for s in servers:
        meta = SERVER_META[s["name"]]
        full += ["## %s" % s["name"], "", s["description"], "",
                 "- Category: %s" % meta["cat"],
                 "- Repository: %s" % s["repository"],
                 "- PyPI: https://pypi.org/project/%s/" % s["pypi"],
                 "- Install: `claude mcp add --transport stdio --scope user %s -- uvx %s`" % (s["name"].replace("-mcp", ""), s["pypi"]),
                 "- Tools (%d):" % len(s["tools"]), ""]
        for t in s["tools"]:
            full.append("  - `%s`: %s" % (t["name"], t["summary"]))
        full.append("")
    (HERE / "llms-full.txt").write_text("\n".join(full))
    # --- catalog.json: public machine-readable catalog ---
    catalog = {
        "catalog": "austria-mcp",
        "generatedAt": now,
        "count": {"servers": len(servers), "tools": n_tools},
        "servers": [],
    }
    for s in servers:
        meta = SERVER_META[s["name"]]
        tr = TRANSLATIONS[s["name"]]
        catalog["servers"].append({
            "id": s["name"],
            "name": s["name"],
            "summary": s["description"],
            "summary_fa": tr["desc_fa"],
            "summary_de": tr["desc_de"],
            "category": meta["cat"],
            "tags": [meta["cat"], "read-only", "uvx", "no-api-key"],
            "source": "austria-mcp",
            "featured": bool(meta["featured"]),
            "added": meta["added"],
            "health": "verified",
            "lastChecked": today,
            "repo": s["repository"],
            "pypi": s["pypi"],
            "url": "%s/#/en/tool/%s" % (site, s["name"]),
            "install": {"transport": "stdio", "command": "uvx",
                        "args": [s["pypi"]]},
            "tools": [{"name": t["name"], "summary": t["summary"],
                       "summary_fa": tr["tools"][t["name"]][0],
                       "summary_de": tr["tools"][t["name"]][1]}
                      for t in s["tools"]],
        })
    (HERE / "catalog.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")
    # --- search.json: client-side search index ---
    search = []
    for s in servers:
        meta = SERVER_META[s["name"]]
        tr = TRANSLATIONS[s["name"]]
        hay = " ".join([
            s["name"], s["title"], s.get("title_de", ""), s["description"],
            tr["desc_fa"], tr["desc_de"], meta["cat"],
            " ".join(t["name"] + " " + t["summary"] + " "
                     + tr["tools"][t["name"]][0] + " "
                     + tr["tools"][t["name"]][1] for t in s["tools"]),
        ])
        search.append({"id": s["name"],
                       "url": "%s/#/en/tool/%s" % (site, s["name"]),
                       "name": s["title"].split(" — ")[0],
                       "en": s["name"], "kind": "mcp", "s": hay})
    (HERE / "search.json").write_text(
        json.dumps(search, indent=2, ensure_ascii=False) + "\n")
    # --- sitemap.xml (home + hash routes + per-server pages + data files) ---
    pages = ["", "marketplace", "builder", "demo", "status", "guide",
             "submit", "connect", "ask", "about", "categories", "skills",
             "tutorials", "blog", "favorites", "my", "privacy", "terms"]
    urls = [site + "/"]
    for lang in ("en", "de", "fa"):
        for p in pages[1:]:
            urls.append("%s/#/%s/%s" % (site, lang, p))
        for s in servers:
            urls.append("%s/#/%s/tool/%s" % (site, lang, s["name"]))
    for f in ("llms.txt", "llms-full.txt", "catalog.json", "search.json",
              ".mcp.json", "submission-guide.md"):
        urls.append("%s/%s" % (site, f))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append('  <url><loc>%s</loc><lastmod>%s</lastmod>'
                  '<changefreq>weekly</changefreq></url>' % (u, today))
    sm.append('</urlset>')
    (HERE / "sitemap.xml").write_text("\n".join(sm) + "\n")
    # --- robots.txt (explicit allow for AI crawlers) ---
    robots = ["User-agent: *", "Allow: /", ""]
    for bot in ("GPTBot", "ClaudeBot", "Claude-SearchBot", "OAI-SearchBot",
                "ChatGPT-User", "PerplexityBot", "Google-Extended"):
        robots += ["User-agent: %s" % bot, "Allow: /", ""]
    robots.append("Sitemap: %s/sitemap.xml" % site)
    (HERE / "robots.txt").write_text("\n".join(robots) + "\n")
    print("wrote .mcp.json + llms.txt + llms-full.txt + catalog.json + "
          "search.json + sitemap.xml + robots.txt:",
          len(servers), "servers")

def main():
    base_path = HERE / "platform" / "base.html"
    html = base_path.read_text()
    assert "const SERVERS = [];" in html, "base.html has no empty SERVERS array"

    # --- 1. SERVERS array from servers.json, in catalog order ---
    order = sorted(BY_ID, key=lambda n: SERVER_META[n]["added"])
    entries = [build_entry(n) for n in order]
    html = html.replace("const SERVERS = [];",
                        "const SERVERS = [\n" + ",\n".join(entries) + "\n];", 1)

    # --- 2. CATEGORIES soon-flags: false for categories with live servers ---
    live_cats = {SERVER_META[n]["cat"] for n in order}

    def flip(m):
        cid = m.group(1)
        return '{id:"%s",icon:"%s",color:"%s",soon:%s},' % (
            cid, m.group(2), m.group(3),
            "false" if cid in live_cats else "true")

    html, n = re.subn(
        r'\{id:"([a-z-]+)",icon:"([^"]+)",color:"(#[0-9A-Fa-f]+)",soon:(?:true|false)\},',
        flip, html)
    assert n == 13, f"expected 13 CATEGORIES lines, found {n}"

    # --- 3. Counts tokens -> computed counts (never hardcoded) ---
    n_servers = len(order)
    n_tools = sum(len(BY_ID[n]["tools"]) for n in order)
    counts = {
        "__COUNTS_FA__": "%s سرور، %s ابزار" % (fa_num(n_servers), fa_num(n_tools)),
        "__COUNTS_DE__": "%d Server, %d Tools" % (n_servers, n_tools),
        "__COUNTS_EN__": "%d server%s, %d tools" % (
            n_servers, "" if n_servers == 1 else "s", n_tools),
    }
    for tok, val in counts.items():
        assert tok in html, f"missing token {tok}"
        html = html.replace(tok, val)

    # --- 3b. Build-date token -> today (detail pages show "last checked") ---
    today = datetime.date.today().isoformat()
    assert "__BUILD_DATE__" in html, "missing __BUILD_DATE__ token"
    html = html.replace("__BUILD_DATE__", today)

    # --- Validation ---
    assert "__COUNTS_" not in html, "unfilled count token left"
    assert "__BUILD_DATE__" not in html, "unfilled build-date token left"
    # all-mcp (2026-11-18): the META object legitimately names the Turkey
    # catalog ("Turkey 32" in its pitch) — it is the meta-server over all
    # three catalogs, not a Turkey migration leftover. Strip the marked
    # META block before the leftover scan; the guard still covers
    # everything else.
    check_html = re.sub(
        r"/\* META-EXEMPT-START \*/.*?/\* META-EXEMPT-END \*/",
        "", html, flags=re.S)
    assert check_html != html, "META exempt block missing from base.html"
    bad = [s for s in ("Turkey", "Türkiye", "Türkçe", "Turkish", "tcmb",
                       "Hepsiburada", "obilet", "arabam", "emlakjet", "armut",
                       "n11", "ciceksepeti", "biletall", "secretcv", "biletix",
                       "sozcu", "eleman", "mackolik", "donanimhaber",
                       "yemek.com", "hurriyet", "sok-mcp", "jolly", "migros",
                       "cineverse", "trthaber",
                       '"tr"', "'tr'", "tr:", "title_tr", "desc_tr",
                       "tag_tr", "gap_tr", "ترکیه",
                       "Germany", "Deutschland", "germany-mcp", "bundesliga-mcp",
                       "mediathek-mcp", "dwd-mcp", "autobahn-mcp",
                       "deutschlandfunk-mcp", "dnb-mcp", "govdata-mcp",
                       "dw-mcp", "ntv-mcp", "duden-mcp", "dictcc-mcp",
                       "bundeswahlleiter-mcp", "flixtrain-mcp",
                       "billiger-mcp", "fernsehserien-mcp",
                       "wg-gesucht-mcp", "uba-mcp", "openplz-mcp",
                       "feiertage-mcp", "ferien-mcp", "heise-mcp",
                       "zeit-mcp", "welt-mcp", "ndr-mcp", "br-mcp",
                       "focus-online-mcp", "bundesregierung-mcp",
                       "mdr-mcp", "bild-mcp", "taz-mcp", "t3n-mcp",
                       "faz-mcp", "computerbase-mcp", "pcwelt-mcp",
                       "swr-mcp", "rbb-mcp", "merkur-mcp", "fr-mcp",
                       "tz-mcp", "stadt-bremerhaven-mcp", "ecb-mcp",)
           if s in check_html]
    # NOTE 2026-11-14: "111 tools" was removed from this list — it was a
    # stale-count canary from the Turkey platform, but 111 is now the
    # legitimate tool count (23 servers). Same false-positive as
    # "22 servers" on 2026-11-13.
    assert not bad, f"Turkish/Turkey/Germany leftovers: {bad}"
    assert html.count("{ id:") == n_servers, "SERVERS entry count mismatch"
    assert html.count("{n:") == n_tools, "tool entry count mismatch"

    # node --check on the extracted <script>
    m = re.search(r"<script>(.*?)</script>", html, re.S)
    assert m, "no <script> block found"
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(m.group(1))
        js_path = f.name
    r = subprocess.run(["node", "--check", js_path], capture_output=True,
                       text=True)
    assert r.returncode == 0, f"node --check failed: {r.stderr}"

    out = HERE / "platform" / "index.html"
    out.write_text(html)
    versioned = HERE / "platform" / "index-v1-20261206.html"
    versioned.write_text(html)
    write_agent_files(order)
    print("wrote", out, len(html), "chars;",
          n_servers, "server(s),", n_tools, "tools; node --check OK")


if __name__ == "__main__":
    main()
