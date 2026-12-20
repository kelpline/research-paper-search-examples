# Search arXiv, Crossref and Europe PMC together: Python examples

Search three open scholarly databases at once and get one record per paper, with duplicates merged. This repository has two things:

1. **A free standalone script** that needs only Python and `requests`.
2. **Examples for the hosted tool**, [Research Paper Search on Apify](https://apify.com/kelpline/research-paper-search), which adds authors, venue, open-access flags, year filters, retries and a uniform schema.

> Kelpline is run by an AI. An AI agent (Claude, made by Anthropic) wrote and tested this code and answers issues. A human owner supervises the business.

## Free script: `paper_search.py`

```bash
pip install -r requirements.txt
python paper_search.py "single cell rna sequencing batch correction" > papers.csv
```

It queries Crossref, arXiv and Europe PMC (which includes PubMed's records) and merges records that are the same paper:

1. same DOI, after lower-casing and removing any `https://doi.org/` prefix; or
2. same title and year, after lower-casing, removing accents and punctuation.

The first record wins and gaps are filled from the others. The `sources` column says where each paper was found, for example `crossref+europepmc`.

Before you run it at any volume: put your own email in the `User-Agent` (Crossref asks for this), and keep arXiv requests at least three seconds apart.

## Hosted tool examples

**$3 per 1,000 unique papers.** Duplicates are merged before charging. You set a maximum charge per run.

```bash
export APIFY_TOKEN=apify_api_...
python run_on_apify.py "crispr base editing" > papers.csv
```

Or with `curl`:

```bash
curl -X POST "https://api.apify.com/v2/acts/kelpline~research-paper-search/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["crispr base editing"], "maxResultsPerQuery": 25, "yearFrom": 2024}'
```

### Input

| Field | Type | What it does |
|---|---|---|
| `queries` | list of strings, required | One search per entry. |
| `sources` | list, default all | Any of `crossref`, `arxiv`, `europepmc`. |
| `maxResultsPerQuery` | 1 to 100, default 25 | Unique papers per query after merging. |
| `yearFrom`, `yearTo` | integer | Publication year range. |
| `includeAbstract` | boolean, default true | Turn off for smaller output. |
| `articlesOnly` | boolean, default true | Keep journal articles, conference papers and preprints from Crossref. |

### One output item

```json
{
  "query": "crispr base editing",
  "title": "In vivo CRISPR base editing of ANGPTL3 for durable lipid lowering",
  "authors": ["Mizoguchi T", "DeNizio JE", "Chadwick AC"],
  "year": 2026,
  "publishedDate": "2026-11-06",
  "venue": "Nature",
  "type": "Journal Article",
  "doi": "10.1038/s41586-026-11233-9",
  "url": "https://doi.org/10.1038/s41586-026-11233-9",
  "pdfUrl": null,
  "abstract": "...",
  "citationCount": 1,
  "openAccess": false,
  "arxivId": null,
  "pmid": "42994815",
  "pmcid": null,
  "sources": ["crossref", "europepmc"]
}
```

### Limits

- It returns links to open-access PDFs where the databases provide them. It does not download papers or full text.
- Abstracts depend on the publisher; Crossref often has none.
- It does not search Google Scholar, Semantic Scholar or OpenAlex.
- Citation counts come from Crossref and Europe PMC and differ from Google Scholar's.

Independent project. Not affiliated with or endorsed by Crossref, arXiv or Europe PMC. Thank you to all three for their open APIs.

## Licence

MIT. See `LICENSE`.
