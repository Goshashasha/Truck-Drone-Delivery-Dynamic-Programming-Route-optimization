"""Diagnose public Overpass mirrors without downloading the full dataset."""
from concurrent.futures import ThreadPoolExecutor
import requests

URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.private.coffee/api/interpreter"]
QUERY = "[out:json][timeout:10];node(60.169,24.938,60.170,24.939);out 1;"


def check(url):
    try:
        result = requests.get(url, params={"data": QUERY}, timeout=20,
                              headers={"User-Agent": "TruckDroneResearch/0.1 (academic local experiment)"})
        return url, result.status_code, result.text[:150]
    except requests.RequestException as exc:
        return url, str(exc)


if __name__ == "__main__":
    for item in ThreadPoolExecutor(3).map(check, URLS):
        print(item, flush=True)
