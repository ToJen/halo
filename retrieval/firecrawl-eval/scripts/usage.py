"""Summarise Firecrawl usage from logs/requests.jsonl and logs/credits.jsonl (no key is ever logged).
usage: python -I usage.py <workspace>  -> prints JSON"""
import json
import sys
from collections import Counter
from pathlib import Path

ws = Path(sys.argv[1]).resolve()
reqs = [json.loads(x) for x in open(ws / "logs" / "requests.jsonl")] if (ws / "logs" / "requests.jsonl").exists() else []
cr = [json.loads(x) for x in open(ws / "logs" / "credits.jsonl")] if (ws / "logs" / "credits.jsonl").exists() else []
by = Counter((r["endpoint"], r["success"]) for r in reqs)
rem = [c["response"].get("remainingCredits") for c in cr if isinstance(c.get("response"), dict)]
out = {"requests_total": len(reqs), "by_endpoint_success": {f"{k[0]} ok={k[1]}": v for k, v in sorted(by.items())},
       "retries": sum(1 for r in reqs if r["attempt"] > 0), "http_status": dict(Counter(str(r["status"]) for r in reqs)),
       "seconds_total": round(sum(r["seconds"] for r in reqs), 1),
       "first_utc": reqs[0]["utc"] if reqs else None, "last_utc": reqs[-1]["utc"] if reqs else None,
       "credit_snapshots": [{"utc": c["utc"], "remainingCredits": c["response"].get("remainingCredits")}
                            for c in cr if isinstance(c.get("response"), dict)],
       "credits_used_by_balance": (rem[0] - rem[-1]) if len(rem) >= 2 and None not in (rem[0], rem[-1]) else None,
       "errors": [{k: r[k] for k in ("utc", "endpoint", "target", "status", "error", "api_error")}
                  for r in reqs if not r["success"]][:50]}
print(json.dumps(out, indent=1))
