#!/usr/bin/env python3
"""Offline tests for monitor-datlume.py."""
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("monitor", Path(__file__).with_name("monitor-datlume.py"))
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)


def at(text):
    return datetime.fromisoformat(text).replace(tzinfo=monitor.JST)


def jobs(daily, topics="2026-12-23", weekly="2026-12-20"):
    return {"daily": {"lastVerifiedDate": daily}, "topics": {"lastVerifiedDate": topics},
            "weekly": {"lastVerifiedDate": weekly}}


def severities(found):
    return {item["key"]: item["severity"] for item in found}


class MonitorTests(unittest.TestCase):
    def test_yesterdays_success_is_normal_before_the_job_window_closes(self):
        for moment in ("2026-12-24T00:00", "2026-12-24T08:30"):
            self.assertEqual(monitor.job_findings(jobs("2026-12-23"), at(moment)), [])

    def test_missing_todays_success_warns_in_the_afternoon(self):
        found = monitor.job_findings(jobs("2026-12-23"), at("2026-12-24T14:00"))
        self.assertEqual(severities(found), {"job:daily:stale": "warning"})

    def test_long_stop_is_critical_and_old_weekly_audit_warns(self):
        found = monitor.job_findings(jobs("2026-12-10", weekly="2026-12-06"), at("2026-12-24T08:30"))
        self.assertEqual(severities(found), {"job:daily:stale": "critical", "job:weekly:stale": "warning"})

    def test_upstream_events_collapse_to_one_finding_per_source(self):
        report = {"jobs": jobs("2026-12-23"), "upstreamFailures": [
            {"source": "jetro", "event": "upstream-probe-failed", "at": "a"},
            {"source": "jetro", "event": "upstream-probe-failed", "at": "b"}]}
        found = monitor.report_findings(report, at("2026-12-24T08:30"))
        self.assertEqual([item["key"] for item in found], ["upstream:jetro"])
        self.assertEqual(found[0]["detail"]["at"], "b")

    def test_production_failures_and_release_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "data/automation"
            state.mkdir(parents=True)
            (state / "last-production-verification.json").write_text(json.dumps({"releaseId": "good"}))

            def fetcher(url):
                if "release-manifest" in url:
                    return 200, b'{"releaseId":"other"}'
                if url.endswith("/topics/"):
                    raise OSError("boom")
                return 200, b"<title>DATLUME</title><h1>x</h1>"

            found = monitor.check_production(Path(directory), fetcher, pause=0)
        self.assertEqual(severities(found), {"production:/topics/": "critical", "production:release-id": "warning"})

    def test_usage_sums_both_datasets_and_applies_thresholds(self):
        def api(path, body):
            return {"data": {"viewer": {"accounts": [{"d": [
                {"dimensions": {"date": "2026-12-23"}, "sum": {"requests": 36000, "errors": 0}}]}]}}}

        metrics = {}
        found = monitor.check_usage(at("2026-12-24T08:30"), metrics, api)
        self.assertEqual(metrics["cloudflareRequestsByUtcDate"]["2026-12-23"]["requests"], 72000)
        self.assertEqual(severities(found), {"cloudflare:functions-usage": "warning"})
        busy = {"2026-12-23": {"requests": 95000, "errors": 2000}}
        self.assertEqual(severities(monitor.usage_findings(busy)),
                         {"cloudflare:functions-usage": "critical", "cloudflare:functions-errors": "warning"})

    def test_usage_query_errors_are_not_treated_as_zero(self):
        with self.assertRaises(RuntimeError):
            monitor.daily_requests(at("2026-12-24T08:30"), lambda path, body: {"errors": ["denied"]})

    def test_a_check_that_crashes_is_reported(self):
        def broken():
            raise RuntimeError("no gh")

        found, ran = monitor.collect([("ci", broken), ("ok", list)])
        self.assertEqual(severities(found), {"monitor:ci": "warning"})
        self.assertEqual(ran, ["ok"])


if __name__ == "__main__":
    unittest.main()
