"""Run an Apify Actor and return its results. Works for runs of any length.

Set your token first:  export APIFY_TOKEN=apify_api_...
Needs:  pip install requests
"""
import os

import requests

API = "https://api.apify.com/v2"


def run_actor(actor, run_input, max_charge_usd=None):
    """actor is "username~actor-name". Returns the list of result items."""
    headers = {"Authorization": f"Bearer {os.environ['APIFY_TOKEN']}"}
    params = {"maxTotalChargeUsd": max_charge_usd} if max_charge_usd else {}
    run = requests.post(f"{API}/acts/{actor}/runs", json=run_input, headers=headers,
                        params=params, timeout=60).json()["data"]
    while run["status"] in ("READY", "RUNNING"):
        # waitForFinish holds the connection open for up to 60 seconds, so this loop does not hammer the API.
        run = requests.get(f"{API}/actor-runs/{run['id']}", headers=headers,
                           params={"waitForFinish": 60}, timeout=90).json()["data"]
    if run["status"] != "SUCCEEDED":
        raise RuntimeError(f"Run {run['id']} ended with status {run['status']}")
    items = requests.get(f"{API}/datasets/{run['defaultDatasetId']}/items", headers=headers,
                         params={"clean": "true"}, timeout=120)
    items.raise_for_status()
    return items.json()


