#!/usr/bin/env python3
"""Rebuilds the public list for nurses trained outside the US from what NursingJobs.Now serves to its own phone app:
README.md, a page per country, the jobs for Canadian and Mexican citizens, and the same facts as data. Standard library only.

Every fact, job, recruiter and address comes from https://nursingjobs.now/api/app/nurses. This script only lays them out, and
it writes nothing when the answer looks broken, so the last good list stays. layout.py is update.py of our two job lists
(ops/new-grad-list), copied beside this file: the same table cells, dates and lists of names.
"""
import json
import os
import re
import sys
import urllib.request

from layout import OWNER, SITE, day, names, text

SOURCE = os.environ.get("SOURCE", f"{SITE}/api/app/nurses?src=github-list")
ROOT = os.environ.get("ROOT", os.path.dirname(os.path.abspath(__file__)))
REPO = "USA-Nurse-Jobs-Visa-Sponsorship"
TAG = "utm_source=github&utm_medium=nurse-visa-list"
TITLE = "Nurse Jobs in the USA with Visa Sponsorship"
FEWEST_COUNTRIES, FEWEST_JOBS, FEWEST_RECRUITERS = 25, 5, 3  # fewer is a broken answer, not a list
SHORT = {"open": "Open", "pause-ended": "Open again", "suspended": "Suspended"}


def link(url):
    """Our own page, counted as a visit from this list."""
    base, _, section = (url if url.startswith("http") else SITE + url).partition("#")
    base = re.sub(r"([?&])src=[^&#]*&?", r"\1", base).rstrip("?&")
    return f"{base}{'&' if '?' in base else '?'}{TAG}{'#' + section if section else ''}"


def visas(note):
    """The visas a posting names itself (the site puts them before the posting's own words)."""
    named = re.match(r"^((?:(?:H-1B|Green card|TN|EB-3|E-3)(?:, )?)+):", note or "")
    return named.group(1) if named else "Not named"


def rows(jobs, visa=True):
    out = [f"| Employer | Job | Where | Pay in the posting |{' Visa it names |' if visa else ''} Listed on |", f"|---|---|---|---|{'---|' if visa else ''}---|"]
    for j in jobs:
        out.append(f"| {text(j['employer'])} | [{text(j['title'])}]({link(j['url'])}) | {text(j['place'])} | {text(j['pay'])} |{' ' + visas(j['note']) + ' |' if visa else ''} {day(j['listed'])} |")
    return out


def recruiter(r, home=None):
    """One recruiter as a few lines: what it pays, what it asks, and our introduction."""
    lines = [f"**{text(r['name'])}**" + (f" names {home} among the countries it takes nurses from" if home else ""), ""]
    if r.get("pays"):
        lines.append(f"- Pays: {text(r['pays'])}")
    if r.get("contract"):
        lines.append(f"- Contract: {text(r['contract'])}")
    lines.append("- When: " + ("you can apply before you pass the NCLEX" if r["exam"] == "later" else "once you have passed the NCLEX"))
    if r.get("takes"):
        lines.append(f"- Asks: {text(r['takes'])}")
    if r.get("from") and not home:
        lines.append(f"- Takes nurses from: {text(re.sub('^From ', '', r['from']))}")
    return lines + [f"- [Ask NursingJobs.Now to introduce you]({link(r['url'])}), free", ""]


def main():
    if SOURCE.startswith("http"):
        req = urllib.request.Request(SOURCE, headers={"User-Agent": "nursingjobsnow-public-list/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=90) as r:
            doc = json.load(r)
    else:
        with open(SOURCE) as f:
            doc = json.load(f)
    countries, recruiters, remote = doc["countries"], doc["openings"]["sponsors"], doc["openings"]["remote"]
    every = sorted(doc["visaJobs"]["jobs"], key=lambda j: (j["listed"], j["employer"], j["title"]), reverse=True)
    anyone, treaty = [j for j in every if not j["tn"]], [j for j in every if j["tn"]]
    if len(countries) < FEWEST_COUNTRIES or len(anyone) < FEWEST_JOBS or len(recruiters) < FEWEST_RECRUITERS:
        sys.exit(f"{len(countries)} countries, {len(anyone)} jobs, {len(recruiters)} recruiters read: keeping the last list")

    read = doc["builtAt"][:10]
    updated, month = day(read, year=True), doc["bulletinMonth"]
    remote_of = {r["id"]: r for r in remote}
    suspended = [c for c in countries if c["visa"]["status"] == "suspended"]
    partner_line = "Some of the links are from our partners. We might earn a commission if you click one."
    app = "https://play.google.com/store/apps/details?id=now.nursingjobs.app"
    written = {}

    def page(path, title, description, lines):
        head = ["---", f"title: {json.dumps(title, ensure_ascii=False)}", f"description: {json.dumps(description, ensure_ascii=False)}", "---", "", f"# {title}", ""]
        written[path] = "\n".join(head + lines + [""])

    def from_home(r):
        return f"- [{text(r['title'])}, {text(r['employer'])}]({link(r['url'])}): {text(r['pay'])}. {text(r['asks'])}"

    for c in countries:
        here, stopped, results, exam, line = c["inSentence"], c["visa"]["status"] == "suspended", c["results"], c["exam"], c["line"]
        first = [r for r in recruiters if c["slug"] in r["names"]]
        others = [r for r in recruiters if r not in first]
        lines = [f"**{c['visa']['title']}.** {c['visa']['text']}", "", f"Updated {updated}. [The whole route from {here}, step by step]({link(c['url'])}).", "",
                 "## The facts", ""]
        if line:
            lines.append(f"- **How long the line is:** {line['text']} The date moves every month.")
        lines.append(f"- **Where you sit the NCLEX:** {exam['text']}" if exam else f"- **Where you sit the NCLEX:** in {here}: it is the exam nurses are licensed with there too.")
        lines.append(f"- **English:** {c['english']}")
        if results:
            lines.append(f"- **Who passes:** {results['candidates']:,} nurses trained in {here} sat the NCLEX-RN for the first time in {results['year']}, and {results['rate']:.1%} passed.")
        lines += ["", f"## US recruiters that take nurses from {here}" if first else "## US recruiters that take nurses from abroad", ""]
        if stopped:
            lines += ["No recruiter can get you this visa while the suspension lasts. Ask one what it can do for you now before you sign or pay for anything.", ""]
        for r in first:
            lines += recruiter(r, here)
        if others:
            lines += [f"{'These do not name ' + here + ' on their pages, or name no countries at all. Ask first: ' if first else 'Their pages do not name ' + here + ', or name no countries at all. Ask first: '}"
                      + ", ".join(f"[{text(r['name'])}]({link(r['url'])})" for r in others) + ".", ""]
        lines += [partner_line, ""]
        if c["tn"]:
            lines += [f"## Jobs for citizens of {here}", "", f"The TN visa has no line and is only for citizens of Canada and Mexico. [{len(treaty)} open nursing jobs offer it](../tn-visa-nurse-jobs.md).", ""]
        lines += ["## US nursing jobs whose posting offers a visa", "", f"[{len(anyone)} are open today](../README.md#jobs-whose-posting-offers-a-visa), with the employer, the place and the pay.", ""]
        mine = [remote_of[i] for i in c["remote"] if i in remote_of]
        if mine:
            lines += [f"## Paid work you can do from {here}", "", *[from_home(r) for r in mine], ""]
        lines += ["[All countries](../README.md#by-country)"]
        page(f"countries/{c['slug']}.md", f"Nurse Jobs in the USA for {c['nurses'][0].upper() + c['nurses'][1:].replace('nurses', 'Nurses')}",
             f"Green card visa for nationals of {here}: {SHORT[c['visa']['status']].lower()}. The line, the NCLEX, the English test and the US recruiters that sponsor.", lines)

    page("tn-visa-nurse-jobs.md", "TN Visa Nurse Jobs in the USA", f"{len(treaty)} open US nursing jobs that offer the TN visa, for citizens of Canada and Mexico. Updated every day.",
         [f"**{len(treaty)} open US nursing jobs whose posting offers the TN visa, at {names(sorted({j['employer'] for j in treaty}, key=lambda n: -sum(j['employer'] == n for j in treaty)), 3)}. Updated {updated}.**", "",
          "The TN visa is only for citizens of Canada and Mexico. Nurses from other countries need another visa: [the jobs that offer one](README.md#jobs-whose-posting-offers-a-visa).", "",
          "For your country: [Canada](countries/canada.md), [Mexico](countries/mexico.md).", ""] + rows(treaty, visa=False)) if treaty else None

    before = [r["name"] for r in recruiters if r["exam"] == "later"]
    readme = [
        f"# {TITLE}", "",
        f"For nurses trained outside the United States: the US recruiters that sponsor you, the open nursing jobs whose own posting offers a visa, and what holds for your country today.", "",
        f"**{len(recruiters)} recruiters, {len(anyone)} jobs with a visa for any nationality, {len(treaty)} for Canadian and Mexican citizens, {len(countries)} countries. Updated {updated}.**", "",
        f"- Few US nursing jobs say that they offer a visa. Most nurses from abroad come through a recruiter that files the green card petition (EB-3) for them.",
        f"- {names(before, 6)} take you before you have passed the NCLEX.",
        f"- US green card visas are suspended for nationals of {len(suspended)} of the {len(countries)} countries here: {', '.join(f'''[{c['name']}](countries/{c['slug']}.md)''' for c in suspended)}.",
        "- No honest employer asks you to pay for a job.", "",
        "[Recruiters](#us-recruiters-that-sponsor-nurses) · [Jobs](#jobs-whose-posting-offers-a-visa) · [Your country](#by-country) · [Work from home](#paid-work-from-home) · [Guides](#guides)", "",
        "## US recruiters that sponsor nurses", "",
    ]
    for r in recruiters:
        readme += recruiter(r)
    readme += [f"[More agencies, with contract length and who pays what]({link('/agencies-that-sponsor-foreign-nurses')})", "", partner_line, "",
               "## Jobs whose posting offers a visa", "", f"Read every night from the employers' own job sites. A job is taken off when the employer closes it. [The same jobs with filters]({link(doc['visaJobs']['url'])}).", "", *rows(anyone), ""]
    if treaty:
        readme += [f"Citizens of Canada and Mexico: [{len(treaty)} more jobs offer the TN visa](tn-visa-nurse-jobs.md).", ""]
    readme += ["## By country", "", f"The green card line is the one of the US visa bulletin for {month}: how far back it has got. Your country page has the exam, the English test and the recruiters that name your country.", "",
               "| Country | Green card visa | Green card line is behind | NCLEX center there | Passed first time |", "|---|---|---|---|---|"]
    for c in countries:
        r = c["results"]
        readme.append(f"| [{c['name']}](countries/{c['slug']}.md) | {SHORT[c['visa']['status']]} | {c['line']['short'] if c['line'] else ''} | {'Yes' if not c['exam'] or c['exam']['here'] else 'No'} | {format(r['rate'], '.0%') + ' of ' + format(r['candidates'], ',') if r else ''} |")
    readme += ["", "Open again: a court has ended the pause that covered these countries in 2026.", "",
               "## Paid work from home", "", "Open to nurses outside the US. Each country page says which of them take a license from there.", "", *[from_home(r) for r in remote], "",
               "## Guides", "",
               *[f"- [{l['label']}]({link(l['url'])}): {l['about'][0].lower() + l['about'][1:]}" for l in doc["links"]],
               f"- [{len(doc['practice']['questions'])} NCLEX-RN practice questions with sourced answers]({link('/nclex-practice-questions')}), also as [PDF, Word and Anki files](https://github.com/{OWNER}/nursing-practice-questions)",
               f"- [What a contract can make a nurse pay back, state by state](https://github.com/{OWNER}/us-nurse-contract-laws)",
               f"- [The same on your Android phone, free, and the NCLEX questions work offline]({app})", "",
               "## Where this comes from", "",
               "Jobs come from the employers' own job sites, what a recruiter pays and asks from its own pages. Visa facts come from the [US Department of State](https://travel.state.gov) and [USCIS](https://www.uscis.gov), exam results and test centers from [NCSBN](https://www.ncsbn.org). "
               "NursingJobs.Now is a private job board and gives no legal advice. Visa rules change: confirm yours with the US consulate or an immigration lawyer.", "",
               "The same facts as data, free to reuse with credit (CC BY 4.0): [jobs](data/jobs.json), [countries](data/countries.json), [recruiters](data/recruiters.json).", "",
               "Something wrong or missing? Write to hello@nursingjobs.now.", ""]
    written["README.md"] = "\n".join(readme)

    def data(name, key, some):
        written[f"data/{name}.json"] = json.dumps({"source": "NursingJobs.Now (https://nursingjobs.now)", "license": "CC BY 4.0", "updated": read, key: some}, indent=1, ensure_ascii=False) + "\n"

    data("jobs", "jobs", [{"employer": j["employer"], "title": j["title"], "place": j["place"], "pay": j["pay"], "listed": j["listed"], "only_canada_and_mexico": j["tn"], "posting_says": j["note"], "url": link(j["url"])} for j in every])
    data("countries", "countries", [{"country": c["name"], "code": c["code"], "green_card_visa": c["visa"]["status"], "green_card_line_behind": (c["line"] or {}).get("short"), "visa_bulletin": month,
                                     "nclex_center": not c["exam"] or c["exam"]["here"], "english_test": c["english"], "nclex_rn_first_time": c["results"], "url": link(c["url"])} for c in countries])
    data("recruiters", "recruiters", [{"name": r["name"], "pays": r["pays"], "contract": r["contract"], "apply_before_nclex": r["exam"] == "later", "asks": r["takes"], "from": r["from"], "url": link(r["url"])} for r in recruiters])
    home = f"https://{OWNER}.github.io/{REPO}/"
    written["data/pages.txt"] = "\n".join([home] + sorted(home + p[:-3] + ".html" for p in written if p.endswith(".md") and p != "README.md")) + "\n"

    # A country the site no longer serves loses its page here too (28 Dec 2026: Iran and Cuba stayed up after the site dropped them).
    pages = os.path.join(ROOT, "countries")
    for name in os.listdir(pages) if os.path.isdir(pages) else []:
        if name.endswith(".md") and f"countries/{name}" not in written:
            os.remove(os.path.join(pages, name))

    for path, body in written.items():
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(body)
    print(f"{len(anyone)} jobs, {len(treaty)} TN jobs, {len(recruiters)} recruiters, {len(countries)} country pages")


if __name__ == "__main__":
    main()
