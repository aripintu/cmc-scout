"""Client error-mapping tests — transport errors become CMCAPIError, no network."""

import io
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cmc_scout.client import CMCAPIError, CMCClient


def _http_error(code):
    body = b'{"status": {"error_code": 1002, "error_message": "API key not found."}}'
    return urllib.error.HTTPError(
        "https://pro-api.coinmarketcap.com/v1/x", code, "Forbidden", {}, io.BytesIO(body)
    )


class TestClientErrors(unittest.TestCase):
    def test_http_error_becomes_cmc_api_error(self):
        def fetch(url, headers):
            raise _http_error(403)

        client = CMCClient(api_key="dummy", fetch=fetch)
        with self.assertRaises(CMCAPIError) as ctx:
            client.quotes_latest("SOL")
        self.assertIn("403", str(ctx.exception))

    def test_network_error_becomes_cmc_api_error(self):
        def fetch(url, headers):
            raise urllib.error.URLError("connection reset")

        client = CMCClient(api_key="dummy", fetch=fetch)
        with self.assertRaises(CMCAPIError):
            client.quotes_latest("SOL")


if __name__ == "__main__":
    unittest.main()
