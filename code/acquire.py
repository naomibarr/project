"""Step 1 of the pipeline: ACQUIRE food data from the USDA FoodData Central API.

Course concepts: requests GET with params and an API-key header, raise_for_status,
error handling, timeouts, and caching responses to a file (unit 4-1).
"""

import json
import os

import requests
from dotenv import load_dotenv

API_URL = "https://api.nal.usda.gov/fdc/v1/foods"
DEFAULT_CACHE = "cache/usda_foods_raw.json"
MAX_IDS_PER_REQUEST = 20  # the /foods endpoint accepts at most 20 fdcIds per call


class AcquireError(Exception):
    """Raised when food data cannot be acquired, with a message a person can act on."""


def get_api_key() -> str:
    """Read USDA_API_KEY from the environment (or the .env file). The key never lives in code."""
    load_dotenv()
    key = os.getenv("USDA_API_KEY")
    if not key:
        raise AcquireError(
            "USDA_API_KEY is not set. Copy .env.example to .env and paste your key "
            "(free at https://fdc.nal.usda.gov/api-key-signup)."
        )
    return key


def chunk(items: list, size: int) -> list[list]:
    """Split a list into smaller lists of at most `size` items."""
    return [items[i : i + size] for i in range(0, len(items), size)]


def fetch_foods(fdc_ids: list[int], api_key: str, timeout: int = 30) -> list[dict]:
    """Download the given foods from the API, in batches of 20, and return the JSON list."""
    foods = []
    for batch in chunk(fdc_ids, MAX_IDS_PER_REQUEST):
        params = {"fdcIds": ",".join(str(i) for i in batch), "format": "abridged"}
        try:
            response = requests.get(
                API_URL, params=params, headers={"X-Api-Key": api_key}, timeout=timeout
            )
            response.raise_for_status()
        except requests.exceptions.HTTPError as err:
            status = err.response.status_code
            if status == 403:
                hint = "the API key was rejected. Check the key in your .env file."
            elif status == 429:
                hint = "too many requests (rate limit). Wait a while and try again."
            else:
                hint = f"the server answered with status {status}."
            raise AcquireError(f"USDA API request failed: {hint}") from err
        except requests.exceptions.RequestException as err:
            # Covers no internet, DNS problems and timeouts
            raise AcquireError(f"Could not reach the USDA API: {err}") from err
        foods.extend(response.json())

    missing = set(fdc_ids) - {food["fdcId"] for food in foods}
    if missing:
        raise AcquireError(f"USDA returned no data for fdc_id(s): {sorted(missing)}")
    return foods


def load_foods(fdc_ids: list[int], cache_path: str = DEFAULT_CACHE, refresh: bool = False) -> list[dict]:
    """Return food JSON for fdc_ids, using the cache file when it already has every food.

    Caching means re-running the pipeline does not call the API again, which is
    faster, works offline, and stays well under the API's rate limit.
    Pass refresh=True to ignore the cache and download fresh data.
    """
    wanted = set(fdc_ids)

    if not refresh and os.path.exists(cache_path):
        with open(cache_path) as f:
            cached = json.load(f)
        if wanted <= {food["fdcId"] for food in cached}:
            print(f"Using cached data from {cache_path}")
            return [food for food in cached if food["fdcId"] in wanted]
        print("Cache is missing some foods; downloading fresh data.")

    print(f"Downloading {len(fdc_ids)} foods from the USDA API...")
    foods = fetch_foods(fdc_ids, get_api_key())

    os.makedirs(os.path.dirname(cache_path) or ".", exist_ok=True)
    with open(cache_path, "w") as f:
        json.dump(foods, f, indent=2)
    print(f"Saved raw data to {cache_path}")
    return foods
