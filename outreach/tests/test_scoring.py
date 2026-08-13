import unittest

from stillecho.model import Prospect, SourceError
from stillecho.scoring import score_prospect
from stillecho.templates import TemplateError, render

RUBRIC = {
    "signals": {
        "geo_match": {"points": 40, "values": ["phoenix", "mesa"], "states": ["az"]},
        "industry_match": {"points": 30, "values": ["hvac"]},
        "size_band": {"points": 15, "min_employees": 2, "max_employees": 25},
        "decision_maker": {"points": 15, "titles": ["owner"]},
        "named_contact": {"points": 10},
        "tech_match": {"points": 10, "values": ["housecall pro"]},
    },
    "tiers": {"hot": 90, "warm": 50, "cool": 0},
}


def row(**over):
    base = {
        "company": "Acme Air",
        "contact_name": "Dana Ruiz",
        "contact_email": "dana@acme.example",
        "role": "Owner",
        "industry": "hvac",
        "city": "Mesa",
        "state": "AZ",
        "employee_count": "6",
        "tech_stack": "housecall pro",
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
        self.assertEqual(s.score, 120)
        self.assertEqual(s.tier, "hot")

    def test_role_inbox_loses_named_contact_points(self):
        s = score_prospect(row(contact_email="info@acme.example"), RUBRIC)
        self.assertNotIn("named_contact", [h.name for h in s.hits])

    def test_out_of_band_headcount_scores_lower(self):
        s = score_prospect(row(employee_count="900"), RUBRIC)
        self.assertEqual(s.score, 105)

    def test_rationale_explains_every_hit(self):
        s = score_prospect(row(), RUBRIC)
        self.assertIn("industry_match", s.rationale)
        self.assertIn("6 employees", s.rationale)


class TestGeography(unittest.TestCase):
    def test_out_of_area_cannot_reach_hot(self):
        """Onboarding is local, so distance has to cap the tier on its own."""
        s = score_prospect(row(city="Boise", state="ID"), RUBRIC)
        self.assertNotIn("geo_match", [h.name for h in s.hits])
        self.assertEqual(s.tier, "warm")

    def test_state_matches_exactly_not_as_substring(self):
        # "az" must not fire on Azusa, CA.
        s = score_prospect(row(city="Azusa", state="CA"), RUBRIC)
        self.assertNotIn("geo_match", [h.name for h in s.hits])

    def test_city_matches_loosely(self):
        s = score_prospect(row(city="North Phoenix", state=""), RUBRIC)
        self.assertIn("geo_match", [h.name for h in s.hits])

    def test_state_alone_is_enough(self):
        s = score_prospect(row(city="Sedona", state="AZ"), RUBRIC)
        self.assertIn("geo_match", [h.name for h in s.hits])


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


class TestNoNameFallback(unittest.TestCase):
    def _cfg(self, **over):
        cfg = {
            "polsia_site_url": "https://x.test",
            "demo_path": "/demo",
            "campaign": "c1",
            "sender_name": "Habib",
            "postal_address": "1 A St",
            "optout_line": "Reply STOP.",
            "subject_template": "Hi {first_name}",
            "body_template": "Hi {first_name}, body",
            "min_tier": "cool",
            "rubric": RUBRIC,
        }
        cfg.update(over)
        return cfg

    def _drafts(self, cfg, contact_name):
        from stillecho.pipeline import RunReport, build_drafts
        from stillecho.scoring import score_all

        scored = score_all([row(contact_name=contact_name)], RUBRIC)
        report = RunReport()
        return build_drafts(scored, cfg, report), report

    def test_nameless_row_uses_the_fallback_copy(self):
        cfg = self._cfg(
            subject_template_no_name="About {company}",
            body_template_no_name="Hi — about {company}",
        )
        drafts, report = self._drafts(cfg, "")

        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].subject, "About Acme Air")
        self.assertEqual(report.needs_manual, [])

    def test_named_row_still_uses_the_personal_copy(self):
        cfg = self._cfg(body_template_no_name="Hi — about {company}")
        drafts, _ = self._drafts(cfg, "Dana Ruiz")
        self.assertIn("Hi Dana", drafts[0].body)

    def test_without_a_fallback_the_row_is_flagged_not_mailed(self):
        drafts, report = self._drafts(self._cfg(), "")
        self.assertEqual(drafts, [])
        self.assertEqual(len(report.needs_manual), 1)


class TestTransportIsContained(unittest.TestCase):
    """Sending now exists, so the guard becomes *where* it may live, not whether.

    Everything upstream of sender.py — importing, scoring, drafting — must stay
    incapable of delivery, so a bug in the pipeline can never put mail on the
    wire without going through the gated path in sender.py.
    """

    def test_only_the_sender_module_can_reach_the_network(self):
        import pathlib

        src = pathlib.Path(__file__).resolve().parent.parent / "stillecho"
        for py in src.glob("*.py"):
            if py.name in ("sender.py", "cli.py"):
                continue
            text = py.read_text()
            for banned in ("smtplib", "import requests", "urllib.request", "httpx"):
                self.assertNotIn(banned, text, f"{py.name} must not carry a send path ({banned})")


if __name__ == "__main__":
    unittest.main()
