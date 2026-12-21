"""Amendment 2 screen rule (AMENDMENT-2.md): 0 call errors, parse rate at least 90%, every prompt under 8,192 Qwen tokens.

Usage: screen_check_a2.py results/dev/a2-screen   Exit 0 when the screen passes, 1 otherwise; prints the counts.
"""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(x) for x in open(os.path.join(PKG, sys.argv[1], "progress.jsonl"))]
errors = sum(r["error"] is not None for r in rows)
parsed = sum(r["parsed"] is not None for r in rows if r["error"] is None)
ok = len(rows) - errors
longest = max((r["prompt_eval_count"] or 0) for r in rows)
passed = len(rows) > 0 and errors == 0 and ok and parsed / ok >= 0.90 and longest < 8192
print(json.dumps({"calls": len(rows), "errors": errors, "parsed": parsed, "max_prompt_eval_count": longest, "passed": bool(passed)}))
sys.exit(0 if passed else 1)
