import json
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError


def fetch(url, user_agent):
    if not user_agent or "@" not in user_agent:
        raise ValueError("Set SEC_USER_AGENT to 'Your Name contact@example.com'.")
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"}), timeout=30) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code not in (429, 503) or attempt == 2:
                raise
            time.sleep(2 ** attempt)


def company_facts(symbol, user_agent):
    if symbol.isdigit():
        cik = int(symbol)
    else:
        tickers = fetch("https://www.sec.gov/files/company_tickers.json", user_agent)
        matches = [x for x in tickers.values() if x["ticker"].upper() == symbol.upper()]
        if not matches:
            raise ValueError(f"Unknown ticker: {symbol}")
        cik = matches[0]["cik_str"]
        time.sleep(0.2)
    return fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", user_agent)
