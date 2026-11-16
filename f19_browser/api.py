"""HTTP helper for *fixtures and cross-checks*, never for proving UI behaviour.

Browser cases assert what the DOM shows. Two things still need direct HTTP:

* seeding a large collection (55 records) that no sane user would type in;
* cross-checking that what the DOM shows is what the server stored.

Both are labelled as fixtures/evidence in the report.
"""

import json
import urllib.error
import urllib.parse
import urllib.request


class Api:
    def __init__(self, base_url, timeout=20):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def collection(self, resource):
        return f"{self.base_url}/api/{resource.api_path}/"

    def detail(self, resource, record_id):
        return f"{self.collection(resource)}{record_id}/"

    def _request(self, method, url, payload=None, timeout=None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout or self.timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
                return response.status, (json.loads(body) if body else None)
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode("utf-8", errors="replace")[:800]
        except (urllib.error.URLError, OSError) as error:
            return 0, str(error)

    def list(self, resource):
        status, body = self._request("GET", self.collection(resource))
        if status != 200:
            return None, f"GET {resource.api_path} -> {status}: {body}"
        if isinstance(body, list):
            return body, ""
        if isinstance(body, dict) and isinstance(body.get("results"), list):
            return body["results"], ""
        return None, f"GET {resource.api_path} returned {type(body).__name__}"

    def create(self, resource, payload):
        return self._request("POST", self.collection(resource), payload)

    def get(self, resource, record_id):
        return self._request("GET", self.detail(resource, record_id))

    def update(self, resource, record_id, payload):
        return self._request("PATCH", self.detail(resource, record_id), payload)

    def delete(self, resource, record_id):
        return self._request("DELETE", self.detail(resource, record_id))

    def first_id(self, resource):
        records, _ = self.list(resource)
        if records:
            return records[0].get("id")
        return None

    def seed(self, resource, count, payload_for):
        """Create ``count`` records, returning the created ids (fixtures only)."""
        created = []
        errors = []
        for index in range(count):
            status, body = self.create(resource, payload_for(index))
            if status == 201 and isinstance(body, dict):
                created.append(body.get("id"))
            else:
                errors.append(f"{status}: {body}")
        return created, errors

    @staticmethod
    def quoted(value):
        return urllib.parse.quote(str(value))
