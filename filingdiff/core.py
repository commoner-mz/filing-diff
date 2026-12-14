"""Compare annual XBRL facts without silently combining incompatible contexts."""
from datetime import date

METRICS = {
    "Revenue": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"),
    "Net income": ("NetIncomeLoss",),
    "Operating cash flow": ("NetCashProvidedByUsedInOperatingActivities",),
    "Assets": ("Assets",),
    "Liabilities": ("Liabilities",),
}


def _eligible(values, tag, end, as_of):
    """单期可用事实：10-K、USD、披露不早于期末、可选截止日、年度期间。"""
    eligible = []
    for item in values:
        if item.get("end") != end or item.get("form") != "10-K":
            continue
        if not item.get("filed") or not item.get("accn"):
            continue
        if item["filed"] < end:
            continue  # 披露日期早于报告期末：数据本身不自洽，直接丢弃。
        if as_of and item["filed"] > as_of:
            continue
        if tag not in ("Assets", "Liabilities"):
            if not item.get("start"):
                continue
            days = (date.fromisoformat(end) - date.fromisoformat(item["start"])).days
            if not 330 <= days <= 380:
                continue
        eligible.append(item)
    return sorted(eligible, key=lambda x: (x["filed"], x["accn"]))


def compare(data, before, after, as_of=None):
    """Require exact period ends and a shared US-GAAP tag and USD unit.

    Choose the earliest filed eligible fact for each period. A historical cutoff
    excludes filings unavailable then. Duration facts must cover 330–380 days.
    """
    if date.fromisoformat(before) >= date.fromisoformat(after):
        raise ValueError("before must precede after")
    if as_of:
        date.fromisoformat(as_of)
    facts = data.get("facts", {}).get("us-gaap", {})
    rows = []
    for label, tags in METRICS.items():
        selected = None
        for tag in tags:
            values = facts.get(tag, {}).get("units", {}).get("USD", [])
            pair = []
            for end in (before, after):
                eligible = _eligible(values, tag, end, as_of)
                if not eligible:
                    break
                first = eligible[0]
                same_filing = [x for x in eligible if x["accn"] == first["accn"]]
                if len({(x.get("start"), x["val"]) for x in same_filing}) != 1:
                    break  # Ambiguous contexts: do not silently choose a number.
                pair.append(first)
            if len(pair) == 2:
                selected = (tag, pair)
                break
        if not selected:
            rows.append({"metric": label, "status": "unavailable", "reason": "No unambiguous matching annual USD facts under one tag."})
            continue
        tag, (old, new) = selected
        delta = new["val"] - old["val"]
        # Negative bases and zero make a conventional growth rate misleading.
        pct = delta / old["val"] * 100 if old["val"] > 0 else None
        notes = []
        if pct is None:
            notes.append("Growth rate omitted: baseline is zero or negative.")
        if old.get("start") and new.get("start"):
            durations = [(date.fromisoformat(x["end"]) - date.fromisoformat(x["start"])).days for x in (old, new)]
            if durations[0] != durations[1]:
                notes.append("Annual periods have different lengths; growth is not normalized.")
        def source(item):
            return {**item, "url": f"https://www.sec.gov/Archives/edgar/data/{int(data['cik'])}/{item['accn'].replace('-', '')}/{item['accn']}-index.html"}
        rows.append({"metric": label, "status": "compared", "tag": tag, "unit": "USD", "before": source(old), "after": source(new), "delta": delta, "change_pct": pct, "notes": notes})
    return {"entity": data.get("entityName", "Unknown"), "cik": data["cik"], "before": before, "after": after, "as_of": as_of, "policy": "Earliest eligible 10-K disclosure per period; same US-GAAP tag and USD unit. Sources link to filing indexes, not page locations.", "demo": bool(data.get("synthetic_demo")), "metrics": rows}
