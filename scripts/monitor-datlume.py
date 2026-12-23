#!/usr/bin/env python3
"""Read-only DATLUME monitor for the scheduled Claude runs.

Prints one JSON document with findings keyed by a stable id, so that repeated
runs can be compared and the same incident is not filed twice. It never writes
to the repository, never deploys and never restarts anything.

It can be piped from a ref that is newer than the checkout:
    git show origin/main:scripts/monitor-datlume.py | python3 - --root . --mode full
"""
import argparse
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import time
import urllib.request
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")
BASE_URL = "https://datlume.com"
PAGES = ("/", "/topics/", "/procurement/", "/listed-companies/", "/listed-companies/7203/",
         "/unlisted-companies/")
FILES = ("/sitemap.xml", "/robots.txt")
CRON_JOBS = ("daily-refresh.sh", "refresh-wikipedia-topics.sh", "weekly-audit.sh", "gsc-seo-report.py")
MIN_FREE_GIB = 10  # scheduled-refresh.py refuses to run below this.
WARN_FREE_GIB = 30
ORDER = {"critical": 0, "warning": 1, "info": 2}
CF_API = "https://api.cloudflare.com/client/v4"
# Workers Free plan: Pages Functions and Workers share this many requests per UTC day, account wide.
# https://developers.cloudflare.com/pages/functions/pricing/
CF_DAILY_LIMIT = 100_000
CF_WARN_RATIO, CF_CRITICAL_RATIO = 0.70, 0.90
CF_DATASETS = ("pagesFunctionsInvocationsAdaptiveGroups", "workersInvocationsAdaptive")


def finding(key, severity, title, detail=None):
    return {"key": key, "severity": severity, "title": title, "detail": detail}


def job_findings(jobs, now):
    """Staleness is judged against the hour each job normally finishes by."""
    found = []
    today = now.astimezone(JST).date()
    for job, done_by_hour in (("daily", 10), ("topics", 16)):
        info = jobs.get(job) or {}
        expected = today if now.astimezone(JST).hour >= done_by_hour else today - timedelta(days=1)
        try:
            last = datetime.strptime(info["lastVerifiedDate"], "%Y-%m-%d").date()
        except (KeyError, TypeError, ValueError):
            found.append(finding(f"job:{job}:stale", "critical", f"{job}: no recorded success", info))
            continue
        if last < expected:
            severity = "critical" if (expected - last).days >= 2 else "warning"
            found.append(finding(f"job:{job}:stale", severity, f"{job}: last verified success {last}", info))
    weekly = jobs.get("weekly") or {}
    try:
        age = (today - datetime.strptime(weekly["lastVerifiedDate"], "%Y-%m-%d").date()).days
    except (KeyError, TypeError, ValueError):
        age = None
    if age is None or age > 8:
        found.append(finding("job:weekly:stale", "warning", "weekly audit has not succeeded for over 8 days", weekly))
    return found


def report_findings(report, now):
    """Translate report-update-status.py output into keyed findings."""
    found = job_findings(report.get("jobs") or {}, now)
    for row in report.get("sources") or []:
        if row.get("issues"):
            found.append(finding(f"source:{row['id']}", "warning", f"{row['id']}: " + " / ".join(row["issues"]),
                                 {"collectedAt": row.get("collectedAt")}))
    latest = {}
    for event in report.get("upstreamFailures") or []:
        latest[event.get("source", "unknown")] = event
    for source, event in latest.items():
        severity = "critical" if event.get("event") == "source-fallback-unavailable" else "warning"
        found.append(finding(f"upstream:{source}", severity, f"{source}: upstream fetch failed", event))
    for text in report.get("issues") or []:
        if "本番" in text:
            found.append(finding("production:record", "warning", text))
    return found


def fetch(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": "datlume-monitor/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.read(2_000_000)


def check_production(root, fetcher=fetch, pause=5):
    found = []

    def get(path):
        for attempt in (1, 2, 3):
            try:
                return fetcher(BASE_URL + path)
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(pause)

    for path in PAGES + FILES:
        try:
            status, body = get(path)
            if status != 200:
                raise ValueError(f"HTTP {status}")
            if path in PAGES and (b"DATLUME" not in body or b"<h1" not in body):
                raise ValueError("title or h1 missing")
        except Exception as error:
            found.append(finding(f"production:{path}", "critical", f"production check failed: {path}", str(error)))
    record = root / "data/automation/last-production-verification.json"
    try:
        expected = json.loads(record.read_text(encoding="utf-8"))["releaseId"]
        actual = json.loads(get(f"/data/release-manifest.json?monitor={int(time.time())}")[1])["releaseId"]
        if actual != expected:
            found.append(finding("production:release-id", "warning",
                                 "published release differs from the last verified one (or a deploy is running)",
                                 {"verified": expected, "published": actual}))
    except Exception as error:
        found.append(finding("production:release-id", "warning", "release manifest could not be compared", str(error)))
    return found


def run(args, cwd, timeout=120):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def check_host(root, now):
    found = []
    free = shutil.disk_usage(root).free / 1024**3
    if free < WARN_FREE_GIB:
        severity = "critical" if free < MIN_FREE_GIB else "warning"
        found.append(finding("host:disk", severity, f"free disk {free:.0f} GiB"))
    crontab = run(["crontab", "-l"], root)
    active = [line for line in crontab.stdout.splitlines() if not line.lstrip().startswith("#")]
    for name in CRON_JOBS:
        if not any(name in line for line in active):
            found.append(finding(f"host:cron:{name}", "critical", f"crontab entry missing: {name}"))
    logs = list((root / "data/automation/logs").glob("20*.log"))
    newest = max((path.stat().st_mtime for path in logs), default=0)
    silent_hours = (now.timestamp() - newest) / 3600
    if silent_hours > 8:
        found.append(finding("host:scheduler-silent", "critical",
                             f"daily job has not written a log for {silent_hours:.0f} hours"))
    status = run(["git", "status", "--porcelain"], root)
    branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], root).stdout.strip()
    if status.returncode or status.stdout.strip() or branch != "main":
        found.append(finding("host:git", "warning", "canonical checkout is not a clean main",
                             {"branch": branch, "changes": status.stdout.splitlines()[:10]}))
    return found


def find_npm():
    found = shutil.which("npm")
    if found:
        return found
    versions = sorted(Path.home().glob(".nvm/versions/node/v*/bin/npm"),
                      key=lambda p: [int(x) for x in p.parts[-3].lstrip("v").split(".")])
    return str(versions[-1]) if versions else "npm"


def check_audit(root):
    npm = find_npm()
    command = f'PATH="{Path(npm).parent}:$PATH" exec "{npm}" audit --omit=dev --json'
    result = run(["bash", "-c", command], root, 180)
    data = json.loads(result.stdout)
    counts = data["metadata"]["vulnerabilities"]
    if counts["total"]:
        return [finding("security:npm-audit", "critical",
                        f"npm audit reports {counts['total']} findings; release:check will stop the daily publish",
                        {"counts": counts, "packages": sorted(data.get("vulnerabilities", {}))})]
    return []


def check_search_console(root):
    result = run(["/usr/bin/python3", "scripts/check-gsc-sitemap.py"], root, 180)
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return [finding("seo:gsc", "warning", "Search Console check did not run", f"exit {result.returncode}")]
    found = []
    if not data.get("ok") or data.get("errors") or data.get("warnings") or data.get("pendingOver48h"):
        found.append(finding("seo:gsc", "warning", "Search Console sitemap needs attention", data))
    return found


def check_ci(root):
    result = run(["gh", "run", "list", "--branch", "main", "--workflow", "ci.yml", "--limit", "1",
                  "--json", "conclusion,status,createdAt,headSha"], root)
    latest = json.loads(result.stdout)[0]
    if latest["status"] == "completed" and latest["conclusion"] != "success":
        return [finding("ci:main", "warning", "latest Build check on main failed", latest)]
    return []


def cloudflare(path, body=None):
    """Call the Cloudflare API with the host's deploy token. The token is never printed."""
    home = Path.home()
    token = (home / ".datlume-cloudflare-token").read_text().strip()
    account = (home / ".datlume-cloudflare-account-id").read_text().strip()
    request = urllib.request.Request(
        CF_API + path.format(account=account),
        data=None if body is None else json.dumps(body(account)).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                 "User-Agent": "datlume-monitor/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def daily_requests(now, api=cloudflare):
    """Requests and errors per UTC date for yesterday and today, across the account."""
    end = now.astimezone(timezone.utc).date()
    start = end - timedelta(days=1)
    totals = {day.isoformat(): {"requests": 0, "errors": 0} for day in (start, end)}
    for dataset in CF_DATASETS:
        query = ("query($a:string!,$s:Date!,$e:Date!){viewer{accounts(filter:{accountTag:$a}){d:" + dataset +
                 "(limit:1000,filter:{date_geq:$s,date_leq:$e}){sum{requests errors} dimensions{date}}}}}")
        reply = api("/graphql", lambda account: {"query": query, "variables": {
            "a": account, "s": start.isoformat(), "e": end.isoformat()}})
        if reply.get("errors"):
            raise RuntimeError(f"{dataset}: {reply['errors']}")
        for row in reply["data"]["viewer"]["accounts"][0]["d"]:
            for name in ("requests", "errors"):
                totals[row["dimensions"]["date"]][name] += row["sum"][name]
    return totals


def usage_findings(totals):
    found = []
    peak = max(totals, key=lambda day: totals[day]["requests"])
    ratio = totals[peak]["requests"] / CF_DAILY_LIMIT
    if ratio >= CF_WARN_RATIO:
        severity = "critical" if ratio >= CF_CRITICAL_RATIO else "warning"
        found.append(finding("cloudflare:functions-usage", severity,
                             f"Functions/Workers requests reached {ratio:.0%} of the free daily limit",
                             {"utcDate": peak, **totals[peak]}))
    for day, counts in totals.items():
        if counts["requests"] and counts["errors"] / counts["requests"] > 0.01:
            found.append(finding("cloudflare:functions-errors", "warning",
                                 "more than 1% of Functions/Workers requests failed", {"utcDate": day, **counts}))
            break
    return found


def check_usage(now, metrics, api=cloudflare):
    metrics["cloudflareRequestsByUtcDate"] = totals = daily_requests(now, api)
    return usage_findings(totals)


def check_deployment(api=cloudflare):
    latest = api("/accounts/{account}/pages/projects/datlume/deployments?env=production")["result"][0]
    stage = latest["latest_stage"]
    if stage["status"] == "failure":
        return [finding("cloudflare:deployment", "critical", "latest production deployment failed",
                        {"id": latest["short_id"], "createdOn": latest["created_on"], "stage": stage["name"]})]
    return []


def check_summaries(root):
    """Company, financial record and detail shard counts against their baselines."""
    result = run(["/usr/bin/python3", "scripts/check-monitor-summaries.py"], root)
    data = json.loads(result.stdout)
    if data["alerts"]:
        return [finding("data:listed-counts", "critical", "listed company summary counts look wrong", data["alerts"])]
    return []


def check_watchdog(root):
    timer = run(["systemctl", "is-active", "wifi-reconnect-watchdog.timer"], root).stdout.strip()
    service = run(["systemctl", "is-failed", "wifi-reconnect-watchdog.service"], root).stdout.strip()
    if timer != "active" or service == "failed":
        return [finding("host:wifi-watchdog", "warning", "Wi-Fi reconnect watchdog is not healthy",
                        {"timer": timer, "service": service})]
    return []


def load_report(root, now):
    spec = importlib.util.spec_from_file_location("update_status", root / "scripts/report-update-status.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_report(root, now)


def collect(checks):
    """A check that cannot run is itself a finding, never a silent pass."""
    found, ran = [], []
    for name, check in checks:
        try:
            found.extend(check())
            ran.append(name)
        except Exception as error:
            found.append(finding(f"monitor:{name}", "warning", f"check could not run: {name}",
                                 f"{type(error).__name__}: {error}"[:300]))
    found.sort(key=lambda item: (ORDER[item["severity"]], item["key"]))
    return found, ran


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--mode", choices=("light", "full"), default="light")
    args = parser.parse_args()
    root = args.root.resolve()
    now = datetime.now(JST)
    metrics = {}
    checks = [("update-status", lambda: report_findings(load_report(root, now), now)),
              ("production", lambda: check_production(root)),
              ("host", lambda: check_host(root, now))]
    if args.mode == "full":
        checks += [("npm-audit", lambda: check_audit(root)),
                   ("search-console", lambda: check_search_console(root)),
                   ("ci", lambda: check_ci(root)),
                   ("summary-counts", lambda: check_summaries(root)),
                   ("cloudflare-usage", lambda: check_usage(now, metrics)),
                   ("cloudflare-deployment", check_deployment),
                   ("wifi-watchdog", lambda: check_watchdog(root))]
    found, ran = collect(checks)
    print(json.dumps({"checkedAt": now.isoformat(timespec="seconds"), "mode": args.mode, "ran": ran,
                      "worst": found[0]["severity"] if found else "ok", "metrics": metrics, "findings": found},
                     ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
