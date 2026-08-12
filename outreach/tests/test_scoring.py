import unittest

from stillecho.model import Prospect, SourceError
from stillecho.scoring import score_prospect
from stillecho.templates import TemplateError, render

RUBRIC = {
    "signals": {
        "industry_match": {"points": 30, "values": ["logistics"]},
        "size_band": {"points": 25, "min_employees": 10, "max_employees": 500},
        "tech_match": {"points": 20, "values": ["shopify"]},
        "named_contact": {"points": 15},
        "decision_maker": {"points": 10, "titles": ["head", "ceo"]},
    },
    "tiers": {"hot": 70, "warm": 45, "cool": 0},
}


def row(**over):
    base = {
        "company": "Acme",
        "contact_name": "Dana Ruiz",
        "contact_email": "dana@acme.example",
        "role": "Head of Ops",
        "industry": "logistics",
        "employee_count": "120",
        "tech_stack": "shopify;klaviyo",
    }
    base.update(over)
    return Prospect.from_row(base, row_number=2)


class TestImport(unittest.TestCase):
    def test_rejects_row_without_company(self):
        with self.assertRaises(SourceError):
            Prospect.from_row({"contact_email": "a@b.example"}, row_number=2)

    def test_rejects_malformed_email(self):
        with self.assertRaises(SourceError):
            Prospect.from_row({"company": "Acme", "contact_email": "not-an-email"}, row_number=2)

    def test_does_not_invent_a_first_name(self):
        p = row(contact_name="")
        self.assertEqual(p.first_name, "")


class TestScoring(unittest.TestCase):
    def test_all_signals_fire(self):
        s = score_prospect(row(), RUBRIC)
        self.assertEqual(s.score, 100)
        self.assertEqual(s.tier, "hot")

    def test_role_inbox_loses_named_contact_points(self):
        s = score_prospect(row(contact_email="info@acme.example"), RUBRIC)
        self.assertNotIn("named_contact", [h.name for h in s.hits])

    def test_out_of_band_headcount_scores_lower(self):
        s = score_prospect(row(employee_count="9000"), RUBRIC)
        self.assertEqual(s.score, 75)

    def test_rationale_explains_every_hit(self):
        s = score_prospect(row(), RUBRIC)
        self.assertIn("industry_match", s.rationale)
        self.assertIn("120 employees", s.rationale)


class TestTemplates(unittest.TestCase):
    def test_blank_field_raises_instead_of_half_merging(self):
        s = score_prospect(row(contact_name=""), RUBRIC)
        with self.assertRaises(TemplateError):
            render(
                s,
                subject_template="Hi {first_name}",
                body_template="x",
                demo_link="https://x.example/demo",
                sender_name="Habib",
            )

    def test_unknown_placeholder_raises(self):
        s = score_prospect(row(), RUBRIC)
        with self.assertRaises(TemplateError):
            render(
                s,
                subject_template="{revenue}",
                body_template="x",
                demo_link="https://x.example/demo",
                sender_name="Habib",
            )


class TestNoTransport(unittest.TestCase):
    def test_package_imports_no_mail_library(self):
        import pathlib

        src = pathlib.Path(__file__).resolve().parent.parent / "stillecho"
        for py in src.glob("*.py"):
            text = py.read_text()
            for banned in ("smtplib", "import requests", "urllib.request", "httpx"):
                self.assertNotIn(banned, text, f"{py.name} must not carry a send path ({banned})")


if __name__ == "__main__":
    unittest.main()
