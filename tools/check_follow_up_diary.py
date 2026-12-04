"""Check the shipped offline diary using fictional counts and ordinary browser controls."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright

DEFAULT_PAGE = Path(__file__).resolve().parents[1] / "site" / "field-observation.html"
ZONE = "America/Chicago"


def clock(page, day):
    now = datetime(2027, 3, day, 17, tzinfo=ZoneInfo(ZONE))
    page.clock.set_fixed_time(now)


def download(page, control, destination):
    with page.expect_download() as wait:
        page.locator(control).click()
    wait.value.save_as(destination)
    return json.loads(destination.read_text(encoding="utf-8"))


def fill_day(page, day, use, numbers):
    page.locator("#day").fill(day)
    page.locator("#day").dispatch_event("change")
    page.locator("#use").select_option(use)
    for key, value in numbers.items():
        page.locator("#" + key).fill(str(value))
    page.locator("#reconciled").check()
    page.locator("#saveDay").click()


def check(browser, path, width, scratch):
    context = browser.new_context(
        viewport={"width": width, "height": 900}, timezone_id=ZONE, accept_downloads=True
    )
    network, errors = [], []
    context.on("request", lambda request: network.append(request.url) if request.url.startswith(("http:", "https:")) else None)
    context.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
    context.set_offline(True)
    output = scratch / "result.json"
    page = context.new_page()
    clock(page, 12)
    page.goto(path.as_uri())
    expect(page.locator("#setup")).to_be_visible()
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.locator("#role").select_option("independent")
    page.locator("#source").select_option("list")
    page.locator("#consent").check()
    page.locator("#enroll").click()
    expect(page.locator("#results")).to_be_visible()
    expect(page.locator("#daily")).to_be_hidden()
    initial = download(page, "#exportSummary", output)
    assert initial["phases"][0]["from"] == "2027-03-13"
    assert initial["phases"][1]["from"] == "2027-03-28"
    assert initial["phases"][0]["reviewedDays"] == 0
    assert initial["phases"][0]["missedShareBoundsOnReviewedDays"] is None

    # Include DST and an unknown day. Open a second tab on the same revision.
    clock(page, 29)
    page.reload()
    other = context.new_page()
    clock(other, 29)
    other.goto(path.as_uri())
    expect(other.locator("#daily")).to_be_visible()
    first = {"due": 3, "onTime": 1, "missed": 1, "oneCue": 1, "repeatCue": 1, "noCue": 1, "corrected": 1}
    fill_day(page, "2027-03-13", "usual", first)
    expect(page.locator("#status")).to_contain_text("Saved 2027-03-13")
    fill_day(other, "2027-03-13", "unknown", {"due": 27})
    expect(other.locator("#status")).to_contain_text("Another tab changed")
    other.close()

    fill_day(page, "2027-03-14", "usual", {"due": 0, "interruptions": 2, "maintenanceMinutes": 0})
    expect(page.locator("#status")).to_contain_text("Saved 2027-03-14")
    fill_day(page, "2027-03-28", "mixed", {"due": 2, "onTime": 2, "missed": 1})
    expect(page.locator("#status")).to_contain_text("exceed")
    fill_day(page, "2027-03-28", "mixed", {"due": 2, "onTime": 1, "missed": 0})
    expect(page.locator("#status")).to_contain_text("Saved 2027-03-28")
    report = download(page, "#exportSummary", output)
    baseline, intervention = report["phases"]
    assert (baseline["elapsedDays"], baseline["reviewedDays"], len(baseline["unreviewedDays"])) == (15, 2, 13)
    assert (baseline["dueOnReviewedDays"], baseline["confirmedMissed"], baseline["unknownOutcome"]) == (3, 1, 1)
    assert baseline["missedShareBoundsOnReviewedDays"] == [1/3, 2/3]
    assert baseline["cues"] == {"one": 1, "repeated": 1, "noneNoticed": 1, "unknown": 0}
    assert baseline["corrections"] == {"needed": 1, "noneNeeded": 0, "unknown": 2}
    assert baseline["burden"]["interruptions"] == {"observedDays": 1, "total": 2}
    assert baseline["burden"]["maintenanceMinutes"] == {"observedDays": 1, "total": 0}
    assert baseline["burden"]["reviewMinutes"] == {"observedDays": 0, "total": None}
    assert intervention["routineDays"]["mixed"] == 1
    assert intervention["cues"]["unknown"] == 2
    assert "entries" not in report and "enrolled" not in report

    # Changing a reviewed day is explicit, as is ending before the planned date.
    page.once("dialog", lambda d: d.accept())
    fill_day(page, "2027-03-28", "mixed", {"due": 2, "onTime": 1, "missed": 1})
    expect(page.locator("#status")).to_contain_text("Saved 2027-03-28")
    page.locator("#endPanel summary").click()
    page.locator("#decision").select_option("unsure")
    page.once("dialog", lambda d: d.accept())
    page.locator("#closeTrial").click()
    expect(page.locator("#daily")).to_be_hidden()
    sealed = download(page, "#exportSummary", output)
    assert sealed["status"] == "stopped early" and sealed["endDecision"] == "unsure"
    assert sealed["phases"][1]["revisedDays"] == 1
    backup = download(page, "#backup", output)
    assert backup["entries"]["2027-03-28"]["edits"] == 1
    page.reload()
    expect(page.locator("#results")).to_be_visible()
    assert download(page, "#exportSummary", output) == sealed

    # Use a fresh empty browser origin to restore, including invalid-file controls.
    fresh = browser.new_context(timezone_id=ZONE, accept_downloads=True)
    fresh.set_offline(True)
    target = fresh.new_page()
    clock(target, 30)
    target.goto(path.as_uri())
    expect(target.locator("#setup")).to_be_visible()
    wrong = dict(backup, family_name="a fictional name")
    for data in (wrong, report, dict(backup, closed=False)):
        target.locator("#importFile").set_input_files({
            "name":"diary.json", "mimeType":"application/json", "buffer":json.dumps(data).encode()
        })
        expect(target.locator("#status")).to_contain_text("could not be restored")
        expect(target.locator("#results")).to_be_hidden()
    target.locator("#importFile").set_input_files({
        "name":"diary.json", "mimeType":"application/json", "buffer":json.dumps(backup).encode()
    })
    expect(target.locator("#results")).to_be_visible()
    assert download(target, "#exportSummary", output) == sealed

    # The seven full days after the March 29 close run from March 30 to April 5.
    expect(target.locator("#returnForm")).to_be_hidden()
    target.clock.set_fixed_time(datetime(2027, 4, 5, 23, 59, tzinfo=ZoneInfo(ZONE)))
    target.reload()
    expect(target.locator("#returnForm")).to_be_hidden()
    target.clock.set_fixed_time(datetime(2027, 4, 6, 8, tzinfo=ZoneInfo(ZONE)))
    target.evaluate("window.dispatchEvent(new Event('pageshow'))")
    expect(target.locator("#returnForm")).to_be_visible()
    target.locator("#usedDays").fill("2")
    target.locator("#nonuseDays").fill("5")
    target.locator("#prompting").select_option("self")
    target.once("dialog", lambda d: d.accept())
    target.locator("#saveFollowUp").click()
    expect(target.locator("#returnForm")).to_be_hidden()
    returned = download(target, "#exportSummary", output)
    assert returned["phases"] == sealed["phases"] and returned["endDecision"] == "unsure"
    assert returned["postTrialUse"] == {
        "from":"2027-03-30", "through":"2027-04-05", "reportedOn":"2027-04-06",
        "usedDays":2, "confirmedNonuseDays":5, "unknownDays":0, "prompting":"self"
    }
    assert not network and not errors, (network, errors)
    fresh.close()
    context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--page", type=Path, default=DEFAULT_PAGE)
    parser.add_argument("--chromium", help="Optional Chrome/Chromium executable")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to keep verification assertions enabled.")
    path = args.page.resolve()
    with sync_playwright() as p, TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=args.chromium)
        try:
            for width in (320, 390, 1200):
                check(browser, path, width, Path(tmp))
                print(f"Passed {width}px")
        finally:
            browser.close()
    print("Tested HTML SHA-256", sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
