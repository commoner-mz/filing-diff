import html


def render(report):
    esc = lambda value: html.escape(str(value), quote=True)
    cards = []
    for row in report["metrics"]:
        if row["status"] != "compared":
            cards.append(f'<article><h2>{esc(row["metric"])}</h2><p>Unavailable</p><p>{esc(row["reason"])}</p></article>')
            continue
        pct = "N/A" if row["change_pct"] is None else f'{row["change_pct"]:+.2f}%'
        sources = "".join(f'<li>{label}: <a href="{esc(row[key]["url"])}">{esc(row[key]["accn"])}</a> · filed {esc(row[key]["filed"])} · period {esc(row[key].get("start", "instant"))} → {esc(row[key]["end"])}</li>' for label, key in (("Before", "before"), ("After", "after")))
        cards.append(f'<article><h2>{esc(row["metric"])}</h2><strong>{pct}</strong><p>${row["before"]["val"]:,.0f} → ${row["after"]["val"]:,.0f}</p><p>Δ ${row["delta"]:,.0f}</p><code>{esc(row["tag"])}</code><ul>{sources}</ul><p>{esc(" ".join(row["notes"]))}</p></article>')
    banner = '<p class="demo">SYNTHETIC DEMO — invented company and figures; filing links are illustrative.</p>' if report["demo"] else ""
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FilingDiff · {esc(report['entity'])}</title><style>body{{background:#101820;color:#e6edf3;font:16px/1.6 system-ui;margin:0;padding:clamp(18px,5vw,70px)}}main{{max-width:1100px;margin:auto}}h1{{font-size:clamp(30px,5vw,52px)}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:20px}}article{{background:#1b2935;padding:24px;border-radius:16px;overflow-wrap:anywhere}}strong{{font-size:38px;color:#75e2bb}}a{{color:#9bcaff}}li{{font-size:13px}}code{{font-size:12px}}.demo{{background:#60470a;padding:12px}}footer{{color:#b2c0ce;margin-top:28px}}</style><main><p>FILINGDIFF / EVIDENCE FIRST</p><h1>{esc(report['entity'])}</h1>{banner}<p>{esc(report['before'])} → {esc(report['after'])} · USD</p><div class="grid">{''.join(cards)}</div><footer>{esc(report['policy'])}<p>Matching tags do not establish unchanged accounting scope. Review the underlying disclosures before interpreting changes.</p></footer></main></html>'''
