import tempfile
import unittest
from pathlib import Path

from stillecho import sender
from stillecho.sender import ParsedDraft, SendError, send_batch

ADDRESS = "123 Example St, Somewhere"
OPTOUT = "Reply STOP and I'll take you off the list."
BODY = f"Hi Dana,\n\nBody text.\n\n--\nHabib · {ADDRESS}\n{OPTOUT}"


def draft(to="dana@a.test", body=BODY, name="001-hot-dana.txt"):
    return ParsedDraft(to=to, subject="s", body=body, tier="hot", score="120", path=Path(name))


class Recorder:
    def __init__(self):
        self.sent = []

    def __call__(self, msg):
        self.sent.append(msg)


def batch(drafts, log, **over):
    kwargs = dict(
        from_addr="me@test",
        from_name="Habib",
        campaign="c1",
        postal_address=ADDRESS,
        optout_marker=OPTOUT,
        sent_log=log,
        delay_seconds=0,
        sleep=lambda _: None,
    )
    kwargs.update(over)
    return send_batch(drafts, **kwargs)


class TestDryRunDefault(unittest.TestCase):
    def test_without_confirm_nothing_is_transmitted(self):
        recorder = Recorder()
        with tempfile.TemporaryDirectory() as tmp:
            report = batch([draft()], Path(tmp) / "sent.csv", transport=recorder)

        self.assertTrue(report.dry_run)
        self.assertEqual(report.sent, 1)  # "would send"
        self.assertEqual(recorder.sent, [])

    def test_dry_run_does_not_write_the_sent_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "sent.csv"
            batch([draft()], log)
            self.assertFalse(log.exists())

    def test_confirm_without_transport_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SendError):
                batch([draft()], Path(tmp) / "sent.csv", confirm=True, transport=None)


class TestCompliance(unittest.TestCase):
    def test_refuses_a_draft_with_no_optout(self):
        body = f"Hi Dana,\n\nBody.\n\n--\nHabib · {ADDRESS}"
        recorder = Recorder()
        with tempfile.TemporaryDirectory() as tmp:
            report = batch(
                [draft(body=body)], Path(tmp) / "sent.csv", transport=recorder, confirm=True
            )

        self.assertEqual(report.sent, 0)
        self.assertEqual(recorder.sent, [])
        self.assertIn("no opt-out line", report.refused[0])

    def test_refuses_a_draft_with_no_postal_address(self):
        body = f"Hi Dana,\n\nBody.\n\n--\nHabib\n{OPTOUT}"
        with tempfile.TemporaryDirectory() as tmp:
            report = batch([draft(body=body)], Path(tmp) / "sent.csv", transport=Recorder(), confirm=True)
        self.assertIn("no postal address", report.refused[0])


class TestSuppression(unittest.TestCase):
    def test_never_mails_the_same_address_twice(self):
        recorder = Recorder()
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "sent.csv"
            batch([draft()], log, transport=recorder, confirm=True)
            second = batch([draft()], log, transport=recorder, confirm=True)

        self.assertEqual(len(recorder.sent), 1)
        self.assertEqual(second.skipped_already_sent, 1)

    def test_optouts_are_honoured(self):
        recorder = Recorder()
        with tempfile.TemporaryDirectory() as tmp:
            optouts = Path(tmp) / "optouts.csv"
            optouts.write_text("email\nDANA@a.test\n", encoding="utf-8")
            report = batch(
                [draft()],
                Path(tmp) / "sent.csv",
                transport=recorder,
                confirm=True,
                optout_paths=[optouts],
            )

        self.assertEqual(report.skipped_opted_out, 1)
        self.assertEqual(recorder.sent, [])


class TestThrottling(unittest.TestCase):
    def test_cap_holds_back_the_remainder(self):
        drafts = [draft(to=f"a{i}@t.test", name=f"{i}.txt") for i in range(5)]
        recorder = Recorder()
        with tempfile.TemporaryDirectory() as tmp:
            report = batch(drafts, Path(tmp) / "sent.csv", transport=recorder, confirm=True, cap=2)

        self.assertEqual(len(recorder.sent), 2)
        self.assertEqual(report.capped, 3)

    def test_delay_is_applied_between_messages(self):
        slept = []
        drafts = [draft(to=f"a{i}@t.test", name=f"{i}.txt") for i in range(3)]
        with tempfile.TemporaryDirectory() as tmp:
            batch(
                drafts,
                Path(tmp) / "sent.csv",
                transport=Recorder(),
                confirm=True,
                delay_seconds=20,
                sleep=slept.append,
            )
        self.assertEqual(slept, [20, 20, 20])


class TestCredentials(unittest.TestCase):
    def test_missing_env_raises_with_guidance(self):
        import os

        saved = {k: os.environ.pop(k, None) for k in ("STILLECHO_SMTP_USER", "STILLECHO_SMTP_PASS")}
        try:
            with self.assertRaises(SendError) as ctx:
                sender.Credentials.from_env()
            self.assertIn("App Password", str(ctx.exception))
        finally:
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v


class TestDraftParsing(unittest.TestCase):
    def test_round_trips_a_rendered_draft(self):
        raw = (
            "To: dana@a.test\nSubject: After-hours calls at Acme\n"
            "X-Stillecho-Tier: hot\nX-Stillecho-Score: 120\n\nHi Dana,\n\nBody.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "001.txt"
            path.write_text(raw, encoding="utf-8")
            parsed = sender.parse_draft(path)

        self.assertEqual(parsed.to, "dana@a.test")
        self.assertEqual(parsed.subject, "After-hours calls at Acme")
        self.assertEqual(parsed.tier, "hot")
        self.assertTrue(parsed.body.startswith("Hi Dana,"))


if __name__ == "__main__":
    unittest.main()
