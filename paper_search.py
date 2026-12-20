"""Search Crossref, arXiv and Europe PMC and merge duplicate papers.

Usage:  python paper_search.py "retrieval augmented generation evaluation"
Needs:  pip install requests
"""
import csv
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

import requests

ROWS = 20
# Put your own email here. Crossref asks for one so it can contact you about problems.
HEADERS = {"User-Agent": "paper-search-script/1.0 (mailto:you@example.com)"}
ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def clean_doi(doi):
    if not doi:
        return None
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", doi.strip(), flags=re.I).lower() or None


def crossref(query):
    resp = requests.get("https://api.crossref.org/works", headers=HEADERS, timeout=30,
                        params={"query.bibliographic": query, "rows": ROWS})
    resp.raise_for_status()
    for it in resp.json()["message"]["items"]:
        parts = (it.get("issued") or {}).get("date-parts") or [[None]]
        yield {"title": " ".join(it.get("title") or []) or None, "year": parts[0][0],
               "doi": clean_doi(it.get("DOI")), "citations": it.get("is-referenced-by-count"),
               "abstract": None, "pdf": None, "sources": ["crossref"]}


def arxiv(query):
    # arXiv asks for no more than one request every three seconds.
    terms = " AND ".join(f"all:{word}" for word in query.split())
    resp = requests.get("https://export.arxiv.org/api/query", headers=HEADERS, timeout=30,
                        params={"search_query": terms, "max_results": ROWS})
    resp.raise_for_status()
    for e in ET.fromstring(resp.text).findall("a:entry", ATOM):
        pdf = [l.get("href") for l in e.findall("a:link", ATOM) if l.get("title") == "pdf"]
        yield {"title": " ".join(e.findtext("a:title", "", ATOM).split()),
               "year": int(e.findtext("a:published", "0000", ATOM)[:4]),
               "doi": clean_doi(e.findtext("arxiv:doi", None, ATOM)), "citations": None,
               "abstract": " ".join(e.findtext("a:summary", "", ATOM).split()),
               "pdf": pdf[0] if pdf else None, "sources": ["arxiv"]}


def europe_pmc(query):
    resp = requests.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search", headers=HEADERS,
                        timeout=30, params={"query": query, "format": "json",
                                            "resultType": "core", "pageSize": ROWS})
    resp.raise_for_status()
    for r in resp.json()["resultList"]["result"]:
        yield {"title": (r.get("title") or "").rstrip("."), "year": int(r["pubYear"]) if r.get("pubYear") else None,
               "doi": clean_doi(r.get("doi")), "citations": r.get("citedByCount"),
               "abstract": r.get("abstractText"), "pdf": None, "sources": ["europepmc"]}


def title_key(paper):
    text = unicodedata.normalize("NFKD", (paper["title"] or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", text).strip() + "|" + str(paper["year"] or "")


def merge(lists):
    by_doi, by_title, merged = {}, {}, []
    for papers in lists:
        for paper in papers:
            hit = by_doi.get(paper["doi"]) if paper["doi"] else None
            hit = hit or by_title.get(title_key(paper))
            if hit is None:
                merged.append(paper)
                hit = paper
            else:
                for field, value in paper.items():  # fill gaps, first source wins
                    if field == "sources":
                        hit["sources"] += [s for s in value if s not in hit["sources"]]
                    elif hit[field] in (None, ""):
                        hit[field] = value
            if hit["doi"]:
                by_doi[hit["doi"]] = hit
            by_title[title_key(hit)] = hit
    return merged


def main(query):
    lists = []
    for search in (crossref, arxiv, europe_pmc):
        try:
            lists.append(list(search(query)))
        except (requests.RequestException, ET.ParseError, KeyError) as exc:
            print(f"{search.__name__} failed: {exc}", file=sys.stderr)
    papers = merge(lists)
    print(f"{sum(map(len, lists))} records in, {len(papers)} unique papers out", file=sys.stderr)
    out = csv.writer(sys.stdout)
    out.writerow(["title", "year", "doi", "citations", "pdf", "sources"])
    for p in papers:
        out.writerow([p["title"], p["year"], p["doi"], p["citations"], p["pdf"], "+".join(p["sources"])])


if __name__ == "__main__":
    main(sys.argv[1])
