#!/usr/bin/env python3
"""Job queue for the job-search skill. Data lives in $JOB_SEARCH_DIR/jobs.json, outside this repository."""
import argparse
import base64
import json
import os
import re
import sys
import tempfile
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

STATUSES = ["new", "fit", "maybe", "ready", "waiting", "applied", "skipped", "closed"]
RESUME_TYPES = [".NET PT", ".NET EN", "PHP PT", "PHP EN"]
TRACKING = re.compile(r"^(utm_.*|trk.*|refid|trackingid|ebp|lipi|mid(token|sig)|eid|otptoken|"
                      r"alternatechannel|gh_src|source|src|jobboardsource|origin)$", re.I)
BRASILIA = timezone(timedelta(hours=-3))


def data_file():
    return Path(os.environ.get("JOB_SEARCH_DIR", "/mnt/project-files/job-search")) / "jobs.json"


def load():
    path = data_file()
    return json.loads(path.read_text("utf-8")) if path.exists() else {}


def save(jobs):
    path = data_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as output:
        json.dump(jobs, output, ensure_ascii=False, indent=1)
    os.replace(temporary, path)


def today():
    return datetime.now(BRASILIA).strftime("%d/%m/%Y")


def job_key(url):
    """Same job, same key, whatever tracking parameters the link carries."""
    parts = urlsplit(url.strip())
    host = (parts.hostname or "").removeprefix("www.")
    if not host:
        raise ValueError(f"not a full link: {url!r}")
    query = parse_qsl(parts.query, keep_blank_values=True)  # some portals put the id in a bare ?token
    if host.endswith("linkedin.com"):
        match = re.search(r"/jobs/view/(?:[^/]*-)?(\d+)", parts.path)
        job_id = match[1] if match else dict(query).get("currentJobId")
        if not job_id:
            raise ValueError(f"no job id in LinkedIn link: {url!r}")
        return f"linkedin:{job_id}"
    if host.endswith("gupy.io"):
        match = re.search(r"/jobs/(\d+)", parts.path)
        if match:
            return f"gupy:{match[1]}"
        match = re.search(r"/job/([\w-]+)", parts.path)
        if match:
            try:
                token = match[1] + "=" * (-len(match[1]) % 4)
                return f"gupy:{json.loads(base64.urlsafe_b64decode(token))['jobId']}"
            except (ValueError, KeyError, TypeError):
                pass
    kept = sorted((k, v) for k, v in query if not TRACKING.match(k))
    return host + parts.path.rstrip("/") + ("?" + urlencode(kept) if kept else "")


def clean_url(url):
    key = job_key(url)
    return f"https://www.linkedin.com/jobs/view/{key[9:]}/" if key.startswith("linkedin:") else url.strip()


def plain(text):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9+#.]+", text))


def add(args):
    jobs = load()
    entries = json.load(sys.stdin if args.file == "-" else open(args.file, encoding="utf-8"))
    for entry in entries:
        key = job_key(entry["url"])
        if key in jobs:
            print(f"known    {key}  {jobs[key]['status']}  {jobs[key]['company']}: {jobs[key]['title']}")
            continue
        notes = []
        for other_key, other in jobs.items():
            if plain(other["company"]) != plain(entry["company"]) or not plain(entry["company"]):
                continue
            if plain(other["title"]) == plain(entry["title"]):
                notes.append(f"possible repost of {other_key} ({other['status']})")
            elif other["status"] == "applied":
                notes.append(f"already applied there on {other.get('applied_on') or '?'}: {other['title']}")
        jobs[key] = {
            "title": entry["title"].strip(), "company": entry["company"].strip(), "url": clean_url(entry["url"]),
            "location": entry.get("location", ""), "easy_apply": entry.get("easy_apply"),
            "status": "new", "found_on": today(),
        }
        print("  ".join([f"new      {key}  {entry['company']}: {entry['title']}", *notes]))
    save(jobs)


def import_sheet(args):
    payload = json.load(open(args.file, encoding="utf-8"))
    rows = payload["values"] if isinstance(payload, dict) else payload
    header = [cell.strip() for cell in rows[0]]
    missing = {"Vaga", "Empresa", "Data de Aplicação", "Link"} - set(header)
    if missing:
        sys.exit(f"The sheet's columns changed, missing: {', '.join(sorted(missing))}")
    jobs, imported = load(), 0
    for number, cells in enumerate(rows[1:], start=2):
        row = dict(zip(header, cells))
        if not row.get("Link"):
            if any(cells):
                print(f"line {number} has no link, not imported: {row.get('Vaga')}")
            continue
        try:
            key = job_key(row["Link"])
        except ValueError as error:
            print(f"line {number} not imported: {error}")
            continue
        job = jobs.setdefault(key, {
            "title": row["Vaga"].strip(), "company": row.get("Empresa", "").strip(), "url": clean_url(row["Link"]),
        })
        if job.get("status") != "applied" or not job.get("logged"):
            job.update(status="applied", logged=True, applied_on=row.get("Data de Aplicação", ""))
            imported += 1
    save(jobs)
    print(f"{imported} applications imported, {len(jobs)} jobs in the queue")


def find(jobs, key):
    key = job_key(key) if "://" in key else key
    if key not in jobs:
        sys.exit(f"Unknown job: {key}")
    return key


def set_job(args):
    jobs = load()
    key = find(jobs, args.key)
    job = jobs[key]
    for name in ("score", "resume", "note"):
        if getattr(args, name) is not None:
            job[name] = getattr(args, name)
    if args.status:
        if args.status == "applied" and job["status"] != "applied":
            job["applied_on"] = args.date or today()
        job["status"] = args.status
    if args.logged:
        if job["status"] != "applied":
            sys.exit(f"{key} is {job['status']}, not applied, so it can't be in the sheet")
        job["logged"] = True
    save(jobs)
    print(f"{key}  {job['status']}  {job['company']}: {job['title']}")


def show(jobs, status):
    for key, job in jobs.items():
        if job["status"] == status:
            score = f"{job['score']}%  " if job.get("score") is not None else ""
            print(f"  {key}  {score}{job['company']}: {job['title']}  {job['url']}")
            for name in ("resume", "note"):
                if job.get(name):
                    print(f"      {name}: {job[name]}")


def list_jobs(args):
    jobs = load()
    for status in [args.status] if args.status else STATUSES:
        total = sum(job["status"] == status for job in jobs.values())
        if total:
            print(f"{status} ({total})")
            show(jobs, status)


def next_steps(args):
    jobs = load()
    steps = [("ready", "Apply (step 5)"), ("fit", "Tailor a resume (step 4)"), ("new", "Read and score (step 3)"),
             ("waiting", "Waiting on André"), ("maybe", "Ask André whether to apply")]
    unlogged = [key for key, job in jobs.items() if job["status"] == "applied" and not job.get("logged")]
    if unlogged:
        print("Log in the sheet (step 6):\n  " + "\n  ".join(unlogged))
    for status, title in steps:
        if any(job["status"] == status for job in jobs.values()):
            print(f"{title}:")
            show(jobs, status)
    sent = sum(job["status"] == "applied" and job.get("applied_on") == today() for job in jobs.values())
    print(f"Sent today: {sent}")
    if not unlogged and not any(job["status"] in ("ready", "fit", "new") for job in jobs.values()):
        print("Nothing else for Claude in the queue: search with the next query (step 2)")


def row(args):
    jobs = load()
    key = find(jobs, args.key)
    job = jobs[key]
    if job["status"] != "applied":
        sys.exit(f"{key} is {job['status']}, not applied. Only sent applications go in the sheet")
    if job.get("logged"):
        sys.exit(f"{key} is already in the sheet")
    print(json.dumps([[job["title"], job["applied_on"], job["company"], args.salary, "Aplicada",
                       args.resume_type, args.note, job["url"]]], ensure_ascii=False))


def search_url(args):
    params = {"keywords": args.keywords, "f_TPR": f"r{args.days * 86400}", "sortBy": "DD"}
    if args.geo_id:
        params["geoId"] = args.geo_id
    elif args.location:
        params["location"] = args.location
    models = [code for code, chosen in (("1", args.onsite), ("2", args.remote), ("3", args.hybrid)) if chosen]
    if models:
        params["f_WT"] = ",".join(models)
    if args.levels:
        params["f_E"] = args.levels
    if args.easy_apply:
        params["f_EA"] = "true"
    if args.page > 1:
        params["start"] = (args.page - 1) * 25
    print("https://www.linkedin.com/jobs/search/?" + urlencode(params))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)

    command = commands.add_parser("url", help="build a LinkedIn search link")
    command.add_argument("keywords")
    command.add_argument("--days", type=int, default=7)
    command.add_argument("--location", default="Brasil")
    command.add_argument("--geo-id", help="copied from a LinkedIn address, replaces --location")
    command.add_argument("--remote", action="store_true")
    command.add_argument("--hybrid", action="store_true")
    command.add_argument("--onsite", action="store_true")
    command.add_argument("--easy-apply", action="store_true")
    command.add_argument("--levels", help="2 entry, 3 associate, 4 mid-senior, separated by commas")
    command.add_argument("--page", type=int, default=1)
    command.set_defaults(run=search_url)

    command = commands.add_parser("add", help="add jobs from a JSON list, - for stdin")
    command.add_argument("file")
    command.set_defaults(run=add)

    command = commands.add_parser("import-sheet", help="mark the sheet's jobs as applied")
    command.add_argument("file", help="JSON of Vagas!A:H, header included")
    command.set_defaults(run=import_sheet)

    command = commands.add_parser("set", help="update a job")
    command.add_argument("key", help="key or link")
    command.add_argument("--status", choices=STATUSES)
    command.add_argument("--score", type=int)
    command.add_argument("--resume")
    command.add_argument("--note")
    command.add_argument("--date", help="day it was sent, DD/MM/YYYY, if not today")
    command.add_argument("--logged", action="store_true", help="the line is in the sheet")
    command.set_defaults(run=set_job)

    command = commands.add_parser("list", help="list jobs by status")
    command.add_argument("--status", choices=STATUSES)
    command.set_defaults(run=list_jobs)

    commands.add_parser("next", help="show what to do next").set_defaults(run=next_steps)

    command = commands.add_parser("row", help="print the sheet line of a sent application")
    command.add_argument("key", help="key or link")
    command.add_argument("--salary", default="?")
    command.add_argument("--resume-type", choices=RESUME_TYPES, required=True)
    command.add_argument("--note", default="")
    command.set_defaults(run=row)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
