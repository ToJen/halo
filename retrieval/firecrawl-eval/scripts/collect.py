"""Collect the real-web corpus with the Firecrawl API (v2) only. Standard library only; run with python -I.

usage:
  python -I collect.py credits  <workspace>            # GET /team/credit-usage -> logs/credits.jsonl
  python -I collect.py discover <workspace>            # (abandoned) category pages: Firecrawl returns no member list
  python -I collect.py discover_lists <workspace>      # scrape the two list articles (markdown) -> raw/lists,
                                                       #   raw/candidates.json, raw/ski_category_state.json
  python -I collect.py scrape   <workspace> [--limit N] # scrape candidate articles -> raw/articles/<source>/<id>.json

The API key is read from the environment variable FIRECRAWL_API_KEY and is never printed, logged or written.
Every request (endpoint, target URL, HTTP status, seconds, success flag) is appended to logs/requests.jsonl.
Downloaded content is untrusted data: it is only stored and later parsed by build.py; nothing in it is executed.
Polite: 2 workers, >= 1 s between requests per worker, Wikipedia robots.txt allows /wiki/ pages (checked, see
DATA_RIGHTS.md); category pagination links point to /w/index.php, which robots.txt disallows, so they are not followed.
"""
import hashlib
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LOCK = threading.Lock()


def cfg(ws):
    return json.loads((ws / "config" / "collect_config.json").read_text())


def key():
    k = os.environ.get("FIRECRAWL_API_KEY", "").strip()
    if not k:
        sys.exit("FIRECRAWL_API_KEY not set")
    return k


def log_req(ws, rec):
    with LOCK, open(ws / "logs" / "requests.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def call(ws, c, method, path, payload=None, target=None):
    url = c["api_base"] + path
    data = json.dumps(payload).encode() if payload is not None else None
    last = None
    waits429 = 0
    attempt = -1
    while attempt < c["polite"]["retries"]:
        attempt += 1
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json"})
        t0 = time.time()
        status, body, err = None, None, None
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                status, body = r.status, r.read()
        except urllib.error.HTTPError as e:
            status, body, err = e.code, e.read(), f"HTTPError {e.code}"
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:200]}"
        dt = time.time() - t0
        js = None
        if body:
            try:
                js = json.loads(body)
            except Exception:  # noqa: BLE001
                err = (err or "") + " (non-JSON body)"
        ok = bool(js and js.get("success"))
        log_req(ws, {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), "endpoint": f"{method} {path}",
                     "target": target, "status": status, "seconds": round(dt, 2), "success": ok,
                     "attempt": attempt, "error": err if not ok else None,
                     "api_error": (js or {}).get("error") if not ok else None})
        if ok:
            return js
        last = (status, err, (js or {}).get("error"))
        if status == 429 and waits429 < 8:  # Firecrawl plan rate limit: wait as told, do not count as a retry
            m = re.search(r"retry after (\d+)s", str((js or {}).get("error")))
            time.sleep((int(m.group(1)) if m else 30) + 2)
            waits429 += 1
            attempt -= 1
            continue
        if status in (400, 401, 402, 403, 404):
            break
        time.sleep(3 * (attempt + 1))
    return {"success": False, "status": last[0] if last else None, "error": str(last)}


def credits(ws):
    c = cfg(ws)
    js = call(ws, c, "GET", "/team/credit-usage", target="credit-usage")
    rec = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "response": js.get("data") if js.get("success") else js}
    with open(ws / "logs" / "credits.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec))


def uid(url):
    return hashlib.sha1(url.encode()).hexdigest()[:16]


def members(raw_html):
    """Article links listed in the category's 'Pages in category' block (div#mw-pages)."""
    i = raw_html.find('id="mw-pages"')
    if i < 0:
        return []
    j = len(raw_html)
    for marker in ('id="mw-category-media"', 'class="printfooter"', 'id="catlinks"'):
        k = raw_html.find(marker, i)
        if 0 <= k < j:
            j = k
    seg = raw_html[i:j]
    out = []
    for href in re.findall(r'href="/wiki/([^"#?]+)"', seg):
        if href not in out:
            out.append(href)
    return out


def discover(ws):
    c = cfg(ws)
    cands, cat_state = {}, {}
    for src, s in c["sources"].items():
        d = ws / "raw" / "categories" / src
        d.mkdir(parents=True, exist_ok=True)
        titles = []
        for cu in s["categories"]:
            p = d / f"{uid(cu)}.json"
            if not p.exists():
                js = call(ws, c, "POST", "/scrape", dict(url=cu, **c["category_scrape"], timeout=c["polite"]["timeout_ms"]),
                          target=cu)
                p.write_text(json.dumps({"request_url": cu, "response": js}))
                time.sleep(c["polite"]["min_seconds_between_requests_per_worker"])
            js = json.loads(p.read_text())["response"]
            raw = ((js.get("data") or {}).get("rawHtml")) or ""
            mem = members(raw)
            print(src, cu.rsplit(":", 1)[-1], "members", len(mem), flush=True)
            for m in mem:
                t = urllib.request.unquote(m).replace("_", " ")
                if ":" in m or any(t.startswith(x) for x in c["title_exclude_prefixes"]) or \
                        any(x in t for x in c["title_exclude_contains"]):
                    continue
                if m not in titles:
                    titles.append(m)
                if src == "ski":  # state named by the category (verified against the text in build.py)
                    st = urllib.request.unquote(cu.rsplit("Ski_areas_and_resorts_in_", 1)[-1]).replace("_(state)", "")
                    cat_state.setdefault(f"https://en.wikipedia.org/wiki/{m}", st.replace("_", " "))
        titles.sort()
        rng = random.Random(c["seed"])
        order = titles[:]
        rng.shuffle(order)
        pick = order[: s["max_articles"]]
        cands[src] = {"n_discovered": len(titles), "selected": [f"https://en.wikipedia.org/wiki/{m}" for m in pick]}
        print(src, "discovered", len(titles), "selected", len(pick), flush=True)
    (ws / "raw" / "candidates.json").write_text(json.dumps(cands, indent=1))
    (ws / "raw" / "ski_category_state.json").write_text(json.dumps(cat_state, indent=1))


LINK = r"\[([^\]]+)\]\((https://en\.wikipedia\.org/wiki/(?:[^ ()]|\([^ ()]*\))+)(?: \"[^\"]*\")?\)"


def article_url(u):
    u = u.split("#", 1)[0]
    if "?" in u or "redlink" in u:
        return None
    t = urllib.request.unquote(u.rsplit("/wiki/", 1)[-1]).replace("_", " ")
    if ":" in t:
        return None
    return u, t


def list_members(src, s, md):
    """(url, title, state|None) from a list article's Firecrawl markdown."""
    out = []
    if src == "phones":
        lo, hi = s["years"]
        for line in md.split("\n"):
            m = re.match(r"^\| " + LINK + r" \|(.*)$", line)
            if not m:
                continue
            cells = [x.strip() for x in m.group(3).split("|")]
            y = re.search(r"\b(19|20)\d\d\b", cells[1] if len(cells) > 1 else "")
            a = article_url(m.group(2))
            if a and y and lo <= int(y.group(0)) <= hi:
                out.append((a[0], a[1], None))
    else:
        state = None
        for line in md.split("\n"):
            h = re.match(r"^#{2,4}\s+(.+?)\s*$", line)
            if h:
                state = h.group(1).strip() if h.group(1).strip() in s["states"] else None
                continue
            m = re.match(r"^\s*[-*] " + LINK, line)
            if state and m:
                a = article_url(m.group(2))
                if a:
                    out.append((a[0], a[1], state))
    return out


def discover_lists(ws):
    c = cfg(ws)
    cands, cat_state = {}, {}
    d = ws / "raw" / "lists"
    d.mkdir(parents=True, exist_ok=True)
    for src, s in c["sources"].items():
        u = s["list_page"]
        p = d / f"{uid(u)}.json"
        if not p.exists():
            js = call(ws, c, "POST", "/scrape", dict(url=u, **c["list_scrape"], timeout=c["polite"]["timeout_ms"]), target=u)
            p.write_text(json.dumps({"request_url": u, "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                     "response": js}))
            time.sleep(c["polite"]["min_seconds_between_requests_per_worker"])
        md = ((json.loads(p.read_text())["response"].get("data") or {}).get("markdown")) or ""
        seen, items = set(), []
        for url, title, state in list_members(src, s, md):
            if url in seen or any(title.startswith(x) for x in c["title_exclude_prefixes"]) or \
                    any(x in title for x in c["title_exclude_contains"]):
                continue
            seen.add(url)
            items.append(url)
            if state:
                cat_state[url] = state
        items.sort()
        rng = random.Random(c["seed"])
        order = items[:]
        rng.shuffle(order)
        pick = order[: s["max_articles"]]
        cands[src] = {"n_discovered": len(items), "selected": pick}
        print(src, "discovered", len(items), "selected", len(pick), flush=True)
    (ws / "raw" / "candidates.json").write_text(json.dumps(cands, indent=1))
    (ws / "raw" / "ski_category_state.json").write_text(json.dumps(cat_state, indent=1))


def scrape(ws, limit=None):
    c = cfg(ws)
    cands = json.loads((ws / "raw" / "candidates.json").read_text())
    jobs = []
    for src, v in cands.items():
        d = ws / "raw" / "articles" / src
        d.mkdir(parents=True, exist_ok=True)
        for u in v["selected"]:
            p = d / f"{uid(u)}.json"
            if not p.exists():
                jobs.append((src, u, p))
    if limit:
        jobs = jobs[:limit]
    print("to scrape:", len(jobs), flush=True)
    gap = c["polite"]["min_seconds_between_requests_per_worker"]
    done = [0]

    def work(job):
        src, u, p = job
        t0 = time.time()
        js = call(ws, c, "POST", "/scrape", dict(url=u, **c["article_scrape"], timeout=c["polite"]["timeout_ms"]), target=u)
        rec = json.dumps({"source": src, "request_url": u, "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                          "response": js})
        if js.get("success"):
            p.write_text(rec)
        else:
            (ws / "logs" / "failed_scrapes.jsonl").open("a").write(json.dumps({"url": u, "response": js}) + "\n")
        with LOCK:
            done[0] += 1
            if done[0] % 25 == 0:
                print(time.strftime("%H:%M:%S"), "scraped", done[0], "/", len(jobs), flush=True)
        time.sleep(max(0.0, gap - (time.time() - t0)))

    with ThreadPoolExecutor(max_workers=c["polite"]["workers"]) as ex:
        list(ex.map(work, jobs))


def probe(ws, urls):
    """design-phase probe of candidate discovery pages (links only); saved under raw/probe/."""
    c = cfg(ws)
    d = ws / "raw" / "probe"
    d.mkdir(parents=True, exist_ok=True)
    for u in urls:
        js = call(ws, c, "POST", "/scrape", dict(url=u, formats=["links"], onlyMainContent=True,
                                                 timeout=c["polite"]["timeout_ms"]), target=u)
        (d / f"{uid(u)}.json").write_text(json.dumps({"request_url": u, "response": js}))
        links = (js.get("data") or {}).get("links") or []
        wiki = [x for x in links if x.startswith("https://en.wikipedia.org/wiki/") and ":" not in x[30:]]
        print(js.get("success"), len(links), len(wiki), u, flush=True)
        time.sleep(c["polite"]["min_seconds_between_requests_per_worker"])


if __name__ == "__main__":
    cmd, ws = sys.argv[1], Path(sys.argv[2]).resolve()
    (ws / "logs").mkdir(exist_ok=True)
    if cmd == "credits":
        credits(ws)
    elif cmd == "discover":
        discover(ws)
    elif cmd == "discover_lists":
        discover_lists(ws)
    elif cmd == "probe":
        probe(ws, sys.argv[3:])
    elif cmd == "scrape":
        lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
        scrape(ws, lim)
