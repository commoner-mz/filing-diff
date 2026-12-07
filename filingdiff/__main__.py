import argparse
import json
import os
from pathlib import Path
from .core import compare
from .report import render
from .sec import company_facts


def main():
    parser = argparse.ArgumentParser(description="Compare annual SEC financial facts with filing provenance.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", type=Path, help="Saved SEC Company Facts JSON")
    source.add_argument("--ticker", help="Ticker or numeric CIK")
    parser.add_argument("--before", required=True, help="Exact fiscal period end YYYY-MM-DD")
    parser.add_argument("--after", required=True, help="Exact fiscal period end YYYY-MM-DD")
    parser.add_argument("--as-of", help="Only use disclosures filed by this date")
    parser.add_argument("--out", type=Path, default=Path("out/report.html"))
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_text(encoding="utf-8")) if args.file else company_facts(args.ticker, os.environ.get("SEC_USER_AGENT"))
        report = compare(data, args.before, args.after, args.as_of)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(render(report), encoding="utf-8")
        args.out.with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Saved {args.out} and {args.out.with_suffix('.json')}")
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(1, f"filingdiff: {exc}\n")


if __name__ == "__main__":
    main()
