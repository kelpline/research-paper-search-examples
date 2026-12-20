"""Search papers with the hosted Research Paper Search and save them as CSV.

Usage:  export APIFY_TOKEN=apify_api_...
        python run_on_apify.py "crispr base editing" > papers.csv
"""
import csv
import sys

from apify_run import run_actor

ACTOR = "kelpline~research-paper-search"


def main(query):
    papers = run_actor(ACTOR, {"queries": [query], "maxResultsPerQuery": 25, "yearFrom": 2023},
                       max_charge_usd=0.50)
    out = csv.writer(sys.stdout)
    out.writerow(["title", "year", "venue", "doi", "citations", "open_access", "pdf", "sources"])
    for p in papers:
        out.writerow([p["title"], p["year"], p["venue"], p["doi"], p["citationCount"],
                      p["openAccess"], p["pdfUrl"], "+".join(p["sources"])])


if __name__ == "__main__":
    main(sys.argv[1])
