import time

import requests


class FootballAPIError(Exception):
    """Error talking to the football API (shown to the user as a friendly message)."""

    def __init__(self, message, status=503):
        super().__init__(message)
        self.message = message
        self.status = status


class FootballDataClient:
    """Thin client for https://www.football-data.org (v4)."""

    def __init__(self, api_key, base_url, timeout=15):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def _get(self, path, params=None):
        if not self.api_key:
            raise FootballAPIError(
                "The API key is missing. Create a free key at football-data.org and put it "
                "in your .env file as FOOTBALL_DATA_API_KEY.",
                status=503,
            )
        url = f"{self.base_url}{path}"
        headers = {"X-Auth-Token": self.api_key}
        resp = None
        for attempt in (1, 2):
            try:
                resp = self.session.get(url, headers=headers, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                raise FootballAPIError(f"Could not connect to the football API: {exc}") from exc
            if resp.status_code == 429 and attempt == 1:
                # The free plan allows ~10 requests/minute: wait and retry once.
                try:
                    wait = int(resp.headers.get("X-RequestCounter-Reset", 10))
                except ValueError:
                    wait = 10
                time.sleep(min(wait + 1, 15))
                continue
            break

        if resp.status_code == 429:
            raise FootballAPIError(
                "API request limit reached. Wait a minute and try again.", status=429
            )
        if resp.status_code in (401, 403):
            raise FootballAPIError(
                "The API rejected the request: check your key, or whether your plan covers this competition.",
                status=resp.status_code,
            )
        if resp.status_code == 404:
            raise FootballAPIError("No data was found for this request in the API.", status=404)
        if not resp.ok:
            raise FootballAPIError(f"The football API returned an error ({resp.status_code}).")
        return resp.json()

    def standings(self, code):
        return self._get(f"/competitions/{code}/standings")

    def finished_matches(self, code):
        return self._get(f"/competitions/{code}/matches", params={"status": "FINISHED"})
