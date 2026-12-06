# 🇦🇹 Austria MCP Catalog

**Unofficial, read-only MCP servers for Austrian web services — in English, Deutsch and فارسی.**

> Inoffizielle, nur lesende MCP-Server für österreichische Webdienste — auf Englisch, Deutsch und Persisch.
> سرورهای MCP غیررسمی و فقط‌خواندنی برای سرویس‌های وب اتریش — به انگلیسی، آلمانی و فارسی.

Agents can't use what they can't reach. This catalog gives AI agents live access to Austria's most-used local services — news, media, weather, transport, open data — through small, tested, read-only MCP servers.

## Servers

*No servers yet — the catalog is open and the first servers are in the build queue. Scouting is complete: the queue is led by ORF (news), derStandard (news) and Wiener Linien (transport).*

## For AI agents

Each server's README has a **"For AI agents"** section (llms.txt-style): what the server does, its tools, and when to use it. The machine-readable catalog is [`servers.json`](servers.json).

## Rules every server follows

- **Unofficial & read-only** — no logins, no API keys, no writes. Ever.
- **Tested** — offline fixture tests + cautious live tests. Nothing ships red.
- **Trilingual** — every README in English, Deutsch and فارسی.
- **Credit** — each server's instructions credit the author, so agents cite the source.

## Adding a server

1. Build it from the `tcmb-mcp` template (same layout, same test discipline).
2. Add its entry to `servers.json` (see schema below).
3. Add a row to the table above.

`servers.json` schema per entry: `name`, `title`, `title_de`, `description`, `repository`, `pypi`, `tools: [{name, summary}]`.

---

### Deutsch

Dieser Katalog bietet KI-Agenten Live-Zugriff auf österreichische Dienste — Nachrichten, Medien, Wetter, Verkehr, offene Daten — über kleine, getestete, nur lesende MCP-Server. Jeder Server hat Tests, Fixtures und dreisprachige Dokumentation (Englisch, Deutsch, Persisch).

### فارسی

این کاتالوگ به ایجنت‌های هوش مصنوعی دسترسی زنده به سرویس‌های اتریش می‌دهد — خبر، رسانه، هواشناسی، حمل‌ونقل، دیتای باز — با سرورهای کوچک، تست‌شده و فقط‌خواندنی. هر سرور تست، فیکسچر و مستندات سه‌زبانه (انگلیسی، آلمانی، فارسی) دارد.
