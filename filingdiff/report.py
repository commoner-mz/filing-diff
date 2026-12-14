"""HTML 报告：单文件、无外链，深色卡片布局。"""
import html

_CSS = """
body{background:#101820;color:#e6edf3;font:16px/1.6 system-ui;margin:0;padding:clamp(18px,5vw,70px)}
main{max-width:1100px;margin:auto}
h1{font-size:clamp(30px,5vw,52px)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:20px}
article{background:#1b2935;padding:24px;border-radius:16px;overflow-wrap:anywhere}
strong{font-size:38px;color:#75e2bb}
a{color:#9bcaff}
li{font-size:13px}
code{font-size:12px}
.demo{background:#60470a;padding:12px}
footer{color:#b2c0ce;margin-top:28px}
"""

_DEMO_BANNER = '<p class="demo">SYNTHETIC DEMO — invented company and figures; filing links are illustrative.</p>'


def _esc(value):
    return html.escape(str(value), quote=True)


def _unavailable_card(row):
    return (
        f'<article><h2>{_esc(row["metric"])}</h2>'
        f'<p>Unavailable</p><p>{_esc(row["reason"])}</p></article>'
    )


def _source_items(row):
    return "".join(
        f'<li>{label}: <a href="{_esc(row[key]["url"])}">{_esc(row[key]["accn"])}</a>'
        f' · filed {_esc(row[key]["filed"])}'
        f' · period {_esc(row[key].get("start", "instant"))} → {_esc(row[key]["end"])}</li>'
        for label, key in (("Before", "before"), ("After", "after"))
    )


def _compared_card(row):
    pct = "N/A" if row["change_pct"] is None else f'{row["change_pct"]:+.2f}%'
    return (
        f'<article><h2>{_esc(row["metric"])}</h2><strong>{pct}</strong>'
        f'<p>${row["before"]["val"]:,.0f} → ${row["after"]["val"]:,.0f}</p>'
        f'<p>Δ ${row["delta"]:,.0f}</p>'
        f'<code>{_esc(row["tag"])}</code>'
        f'<ul>{_source_items(row)}</ul>'
        f'<p>{_esc(" ".join(row["notes"]))}</p></article>'
    )


def render(report):
    cards = [
        _unavailable_card(row) if row["status"] != "compared" else _compared_card(row)
        for row in report["metrics"]
    ]
    banner = _DEMO_BANNER if report["demo"] else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>FilingDiff · {_esc(report['entity'])}</title>
<style>{_CSS}</style>
</head>
<body>
<main>
<p>FILINGDIFF / EVIDENCE FIRST</p>
<h1>{_esc(report['entity'])}</h1>
{banner}
<p>{_esc(report['before'])} → {_esc(report['after'])} · USD</p>
<div class="grid">{''.join(cards)}</div>
<footer>{_esc(report['policy'])}
<p>Matching tags do not establish unchanged accounting scope. Review the underlying disclosures before interpreting changes.</p>
</footer>
</main>
</body>
</html>
"""
