import csv
import json
import tempfile
import unittest
from pathlib import Path

from stillecho import sources
from stillecho.sources import ImportReport, RawRecord, build_mapping, parse_us_address


class TestAddressParsing(unittest.TestCase):
    def test_full_us_address(self):
        self.assertEqual(parse_us_address("1234 W Main St, Mesa, AZ 85201, USA"), ("Mesa", "AZ"))

    def test_address_without_zip(self):
        self.assertEqual(parse_us_address("1234 W Main St, Tempe, AZ"), ("Tempe", "AZ"))

    def test_zip_plus_four(self):
        self.assertEqual(parse_us_address("1 A St, Boise, ID 83702-1234"), ("Boise", "ID"))

    def test_unparseable_yields_blanks_not_a_guess(self):
        # Blanks score zero; a wrong city would score 40 on the heaviest signal.
        self.assertEqual(parse_us_address("somewhere out west"), ("", ""))
        self.assertEqual(parse_us_address(""), ("", ""))


class TestColumnMapping(unittest.TestCase):
    def test_maps_varied_header_spellings(self):
        mapping = build_mapping(["Business Name", "Primary Phone", "Web", "Owner Name"])
        self.assertEqual(mapping["Business Name"], "company")
        self.assertEqual(mapping["Primary Phone"], "phone")
        self.assertEqual(mapping["Web"], "website")
        self.assertEqual(mapping["Owner Name"], "contact_name")

    def test_unknown_headers_are_left_out(self):
        self.assertNotIn("Licence Bond Amount", build_mapping(["Licence Bond Amount"]))


class TestNormalise(unittest.TestCase):
    def test_splits_on_whether_an_email_is_present(self):
        records = [
            RawRecord(company="A Air", contact_email="dana@a.test", website="a.test"),
            RawRecord(company="B Air", website="b.test"),
        ]
        report = ImportReport()
        ready, pending = sources.normalise(records, set(), report)

        self.assertEqual([r["company"] for r in ready], ["A Air"])
        self.assertEqual([r["company"] for r in pending], ["B Air"])
        self.assertEqual(report.needs_email, 1)

    def test_never_invents_an_address_for_a_missing_email(self):
        report = ImportReport()
        _, pending = sources.normalise([RawRecord(company="B Air", website="b.test")], set(), report)
        self.assertEqual(pending[0]["contact_email"], "")

    def test_dedupes_on_domain(self):
        records = [
            RawRecord(company="A Air", website="https://www.a.test"),
            RawRecord(company="A Air LLC", website="http://a.test/contact"),
        ]
        report = ImportReport()
        _, pending = sources.normalise(records, set(), report)
        self.assertEqual(len(pending), 1)
        self.assertEqual(report.duplicates, 1)

    def test_suppression_removes_already_contacted(self):
        records = [RawRecord(company="A Air", website="a.test")]
        report = ImportReport()
        ready, pending = sources.normalise(records, {"d:a.test"}, report)
        self.assertEqual((ready, pending), ([], []))
        self.assertEqual(report.suppressed, 1)


class TestConstants(unittest.TestCase):
    def test_fills_only_blank_fields(self):
        records = [RawRecord(company="A", industry=""), RawRecord(company="B", industry="plumbing")]
        sources.apply_constants(records, {"industry": "hvac"})
        self.assertEqual([r.industry for r in records], ["hvac", "plumbing"])

    def test_refuses_to_stamp_identity_fields(self):
        # Stamping one address across every row is inventing a contact in bulk.
        for pair in ("contact_email=info@x.test", "company=Acme", "phone=555", "website=x.test"):
            with self.assertRaises(ValueError):
                sources.parse_constants([pair])

    def test_rejects_malformed_pairs(self):
        for pair in ("industry", "industry=", "=hvac"):
            with self.assertRaises(ValueError):
                sources.parse_constants([pair])

    def test_parses_valid_pair(self):
        self.assertEqual(sources.parse_constants(["industry=hvac"]), {"industry": "hvac"})


class TestPlacesImport(unittest.TestCase):
    def test_reads_places_payload(self):
        payload = {
            "places": [
                {
                    "displayName": {"text": "Example Air"},
                    "formattedAddress": "1 W Main St, Mesa, AZ 85201, USA",
                    "nationalPhoneNumber": "(480) 555-0100",
                    "websiteUri": "https://example-air.test",
                }
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "places.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            records = sources.from_places_json(path, "places")

        self.assertEqual(records[0].company, "Example Air")
        self.assertEqual((records[0].city, records[0].state), ("Mesa", "AZ"))
        self.assertEqual(records[0].contact_email, "")


class TestCsvImport(unittest.TestCase):
    def test_maps_and_parses_a_registry_style_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.csv"
            with path.open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["Business Name", "Full Address", "Primary Phone", "Bond Amount"])
                w.writerow(["Example Air", "1 W Main St, Mesa, AZ 85201", "480-555-0100", "9000"])

            report = ImportReport()
            records = sources.from_csv(path, "registry", report)

        self.assertEqual(records[0].company, "Example Air")
        self.assertEqual((records[0].city, records[0].state), ("Mesa", "AZ"))
        self.assertIn("Bond Amount", report.unmapped_columns)


if __name__ == "__main__":
    unittest.main()
