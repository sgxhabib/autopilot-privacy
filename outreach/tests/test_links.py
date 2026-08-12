import unittest
from urllib.parse import parse_qs, urlparse

from stillecho.links import demo_url
from stillecho.model import Prospect

P = Prospect(company="Acme Widgets", contact_email="dana@acme.example")


class TestDemoUrl(unittest.TestCase):
    def test_builds_demo_path_with_utm(self):
        url = demo_url(P, base_url="https://site.example", campaign="q3-outbound")
        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        self.assertEqual(parsed.path, "/demo")
        self.assertEqual(params["utm_campaign"], ["q3-outbound"])
        self.assertEqual(params["utm_source"], ["email"])
        self.assertEqual(params["utm_content"], ["acme-widgets"])

    def test_preserves_existing_query_but_utm_wins(self):
        url = demo_url(
            P, base_url="https://site.example/?ref=partner&utm_source=stale", campaign="c1"
        )
        params = parse_qs(urlparse(url).query)
        self.assertEqual(params["ref"], ["partner"])
        self.assertEqual(params["utm_source"], ["email"])

    def test_adds_scheme_when_missing(self):
        url = demo_url(P, base_url="site.example", campaign="c1")
        self.assertTrue(url.startswith("https://site.example/demo"))

    def test_rejects_empty_base_url(self):
        with self.assertRaises(ValueError):
            demo_url(P, base_url="", campaign="c1")


if __name__ == "__main__":
    unittest.main()
