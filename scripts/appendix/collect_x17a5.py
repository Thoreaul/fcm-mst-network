"""Collect broker-dealer FCMs' annual audited statements (SEC Form X-17A-5) from EDGAR.

    SEC_USER_AGENT="name email" python scripts/appendix/collect_x17a5.py --data WORKBOOK --out .cache/x17a5

SEC asks automated clients to identify themselves in the User-Agent header and
to stay under 10 requests per second; this script reads the header from the
SEC_USER_AGENT environment variable and waits between requests. Everything it
writes is FCM-level and stays in the (git-ignored) output folder.

Steps: (1) broker-dealer FCMs and their names from the workbook; (2) EDGAR
company search by name, keeping candidates whose normalised name matches;
(3) the X-17A-5 filings of each matched company; (4) the filing documents,
saved as downloaded, and their text.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd

BASE = "https://www.sec.gov"
NS = {"a": "http://www.w3.org/2005/Atom"}
STOP = {
    "INC",
    "LLC",
    "LP",
    "L",
    "P",
    "CO",
    "CORP",
    "CORPORATION",
    "COMPANY",
    "THE",
    "LTD",
    "USA",
    "US",
    "AMERICA",
    "AMERICAS",
    "NA",
    "N",
    "A",
}


class Client:
    def __init__(self, ua: str, pause: float = 0.15):
        self.ua, self.pause, self.last = ua, pause, 0.0

    def get(self, url: str) -> bytes:
        wait = self.pause - (time.time() - self.last)
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": self.ua, "Accept-Encoding": "identity"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    self.last = time.time()
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise
        raise RuntimeError(url)


def norm(name: str) -> str:
    s = re.sub(r"[^A-Z0-9 ]", " ", str(name).upper().replace("&", " AND "))
    toks = [t for t in s.split() if t not in STOP]
    return " ".join(toks)


def bd_fcms(path: str) -> pd.DataFrame:
    md = pd.read_excel(path, sheet_name="MainData", usecols=["ID_For", "Year", " Merchant Name", "FCM BD", "Bank/Nonbank"])
    md["Year"] = pd.to_numeric(md["Year"], errors="coerce")
    md = md[md["FCM BD"].astype(str).str.contains("BD", na=False) & (md["Year"] >= 2012)]
    md["name"] = md[" Merchant Name"].astype(str).str.strip()
    g = md.groupby(["ID_For", "name"], as_index=False)["Year"].agg(["min", "max"])
    lab = md.groupby("ID_For")["Bank/Nonbank"].agg(
        lambda s: s.dropna().astype(str).str.strip().str.lower().mode().iloc[0] if s.notna().any() else ""
    )
    g["bank"] = g["ID_For"].map(lab).eq("bank").astype(int)
    return g


def search_company(cl: Client, name: str) -> list[dict]:
    q = urllib.parse.quote_plus(name)
    url = f"{BASE}/cgi-bin/browse-edgar?action=getcompany&company={q}&type=X-17A-5&dateb=&owner=include&count=100&output=atom"
    root = ET.fromstring(cl.get(url))
    out = []
    # a single match returns the company's filings; several return a company list
    info = root.find("a:company-info", NS)
    if info is not None:
        out.append({"cik": info.findtext("a:cik", namespaces=NS), "conformed": info.findtext("a:conformed-name", namespaces=NS)})
    for e in root.findall("a:entry", NS):
        c = e.find("a:content/a:company-info", NS)
        c = c if c is not None else e.find("a:content", NS)
        cik = e.findtext("a:content/a:cik", namespaces=NS) or (c.findtext("a:cik", namespaces=NS) if c is not None else None)
        nm = e.findtext("a:content/a:name", namespaces=NS) or e.findtext("a:title", namespaces=NS)
        if cik:
            out.append({"cik": cik, "conformed": nm})
    return out


def compact(name: str) -> str:
    return norm(name).replace(" ", "")


def rematch(cl: Client, path: Path) -> None:
    """Second pass for names without a unique exact match.

    (a) A full-name search that returns exactly one company is accepted: EDGAR
    matches former names, so this is the same registrant after a rename.
    (b) Otherwise the search is repeated with the name shortened one word at a
    time (down to two words) and a candidate is accepted if its name equals
    the FCM name after removing punctuation, spaces and legal-form words.
    The rule used is recorded in ``match_rule``.
    """
    m = pd.read_csv(path, dtype={"cik": str})
    m["match_rule"] = np.where(m["cik"].notna(), "exact", "")
    for i, r in m[m["cik"].isna()].iterrows():
        cands = json.loads(r["candidates"])
        if len(cands) == 1:
            m.loc[i, ["cik", "match_rule"]] = [cands[0]["cik"], "single_candidate"]
            continue
        words = re.sub(r"[^A-Z0-9& ]", " ", str(r["name"]).upper()).split()
        for k in range(len(words), 1, -1):
            try:
                found = search_company(cl, " ".join(words[:k]))
            except (urllib.error.URLError, RuntimeError, ET.ParseError):
                continue
            hit = [c for c in found if compact(c["conformed"]) == compact(r["name"])]
            if len({c["cik"] for c in hit}) == 1:
                m.loc[i, ["cik", "match_rule"]] = [hit[0]["cik"], f"prefix_{k}_words"]
                break
    m.to_csv(path, index=False)


def filings(cl: Client, cik: str) -> list[dict]:
    out, start = [], 0
    while True:
        url = (
            f"{BASE}/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=X-17A-5&dateb=&owner=include&count=100&start={start}&output=atom"
        )
        root = ET.fromstring(cl.get(url))
        ents = root.findall("a:entry", NS)
        for e in ents:
            out.append(
                {
                    "cik": cik,
                    "type": e.findtext("a:content/a:filing-type", namespaces=NS),
                    "date": e.findtext("a:content/a:filing-date", namespaces=NS),
                    "href": e.findtext("a:content/a:filing-href", namespaces=NS),
                    "accession": e.findtext("a:content/a:accession-number", namespaces=NS),
                }
            )
        if len(ents) < 100:
            return out
        start += 100


def documents(cl: Client, index_url: str) -> list[str]:
    page = cl.get(index_url).decode("latin-1")
    links = re.findall(r'href="(/Archives/edgar/data/[^"]+\.(?:pdf|htm|html|txt))"', page, flags=re.I)
    links = [h for h in dict.fromkeys(links) if not h.endswith("-index.htm")]
    # the complete submission file (<accession>.txt) repeats every document; keep it only if nothing else is there
    docs = [h for h in links if not re.search(r"/\d{10}-\d{2}-\d{6}\.txt$", h)]
    return [BASE + h for h in (docs or links)]


def text_of(raw: bytes, url: str) -> str:
    if url.lower().endswith(".pdf"):
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(io.BytesIO(raw))
        return "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
    t = raw.decode("latin-1")
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(t)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default=".cache/x17a5")
    ap.add_argument("--step", choices=["match", "rematch", "filings", "docs", "all"], default="all")
    a = ap.parse_args(argv)
    ua = os.environ.get("SEC_USER_AGENT")
    if not ua:
        raise SystemExit("set SEC_USER_AGENT to 'name email'")
    cl = Client(ua)
    out = Path(a.out)
    (out / "docs").mkdir(parents=True, exist_ok=True)

    if a.step in ("match", "all"):
        fcms = bd_fcms(a.data)
        rows = []
        for r in fcms.itertuples():
            cands = search_company(cl, r.name)
            exact = [c for c in cands if norm(c["conformed"]) == norm(r.name)]
            rows.append(
                {
                    "ID_For": r.ID_For,
                    "name": r.name,
                    "first": r.min,
                    "last": r.max,
                    "bank": r.bank,
                    "n_candidates": len(cands),
                    "cik": exact[0]["cik"] if len(exact) == 1 else None,
                    "candidates": json.dumps(cands[:10]),
                }
            )
        pd.DataFrame(rows).to_csv(out / "matches.csv", index=False)

    if a.step in ("match", "rematch", "all"):
        rematch(cl, out / "matches.csv")

    if a.step in ("filings", "all"):
        m = pd.read_csv(out / "matches.csv", dtype={"cik": str})
        fl = []
        for cik in m["cik"].dropna().unique():
            fl += filings(cl, cik)
        pd.DataFrame(fl).to_csv(out / "filings.csv", index=False)

    if a.step in ("docs", "all"):
        fl = pd.read_csv(out / "filings.csv", dtype={"cik": str})
        fl = fl[(pd.to_datetime(fl["date"]) >= "2012-01-01") & (fl["type"] == "X-17A-5")]  # originals only
        fl["year"] = pd.to_datetime(fl["date"]).dt.year
        fl = fl.sort_values("date").groupby(["cik", "year"]).tail(1)  # one report per company and filing year
        got = []
        for r in fl.itertuples():
            dest = out / "docs" / r.accession
            if (dest / "text.txt").exists():
                continue
            dest.mkdir(exist_ok=True)
            texts = []
            for u in documents(cl, r.href):
                raw = cl.get(u)
                (dest / Path(u).name).write_bytes(raw)
                try:
                    texts.append(text_of(raw, u))
                except Exception as e:  # noqa: BLE001
                    texts.append(f"[unreadable: {e}]")
            (dest / "text.txt").write_text("\n\n".join(texts))
            got.append(r.accession)
        print("documents fetched for", len(got), "filings")


if __name__ == "__main__":
    main()
