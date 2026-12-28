"""Clean-browser regression for the API workspace. Set REAL_TWINS=1 for a full run."""

from pathlib import Path
from tempfile import TemporaryDirectory
import io, json, os, sys, threading, zipfile
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app, engine
from enterprise import lab, private_run

with TemporaryDirectory() as tmp, sync_playwright() as pw:
    engine.HOME = Path(tmp)
    private_run.ROOT = Path(tmp) / "private"
    engine.setup()
    server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    server.host = "127.0.0.1:" + str(server.server_port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    browser = getattr(pw, os.getenv("BROWSER_ENGINE", "chromium")).launch(
        **(
            dict(executable_path=os.environ["CHROME"], args=["--disable-gpu"])
            if os.getenv("CHROME")
            else {}
        )
    )
    t = browser.new_page(viewport={"width": 1440, "height": 1060})
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.goto("http://" + server.host + "/enterprise")

    def click(name):
        t.get_by_role("button", name=name, exact=True).first.click()

    expect(t.locator("#ready")).not_to_contain_text("Checking", timeout=15000)
    expect(t.locator("#phase")).to_contain_text("Recorded Linux")
    if os.getenv("CHROME"):
        t.screenshot(path="../api4.png", full_page=True)
    click("Try V5 setup")
    expect(t.locator("#analysis")).to_contain_text("Bundler")
    click("Preview local edit")
    expect(t.locator("#out5")).to_contain_text(".find")
    click("Run offline build & tests")
    expect(t.locator("#out5")).to_contain_text("approve")
    click("Save as new snapshot →")
    expect(t.locator("#commands")).to_contain_text("directory_test.rb")
    t.locator("#config [data-close]").click()
    click("Arena")
    expect(t.locator("#view")).to_contain_text("Negative control")
    click("Compatibility")
    expect(t.locator("#view")).to_contain_text("Downstream outage")
    click("Review")
    assert t.get_by_text("Draft PR", exact=True).count() == 0
    click("Portfolio")
    click("Discovery")
    expect(t.locator("#view")).to_contain_text("Claims.java")
    click("Import API")
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as z:
        for path, b in lab.source("ruby").items():
            z.writestr("rails/" + path, b)
    t.set_input_files("#zip", dict(name="rails.zip", mimeType="application/zip", buffer=raw.getvalue()))
    click("Analyze application →")
    expect(t.locator("#view")).to_contain_text("Local snapshot")
    click("Configure experiment →")
    expect(t.locator("#commands")).to_contain_text("puma")
    click("Start experiment →")
    expect(t.locator("#options .error")).to_contain_text("approve")
    t.locator("#config [data-close]").click()
    click("View recorded run")
    for size in [390, 768, 1200]:
        t.set_viewport_size(dict(width=size, height=850))
        assert t.evaluate("document.documentElement.scrollWidth") <= size
    if os.getenv("REAL_TWINS"):
        click("Compare both APIs →")
        expect(t.locator("#phase")).to_contain_text("RUNNING", timeout=20000)
        t.reload()
        expect(t.locator("#phase")).to_contain_text("COMPLETE", timeout=360000)
        with t.expect_download() as result:
            click("Export evidence ↓")
        r = json.loads(result.value.path().read_text())
        assert len(r["services"]) == 2
        for s in r["services"]:
            print(s["language"], s["decision"], s.get("gain"), flush=True)
            assert s["trials"][0]["metrics"]["passed"]
            assert not s["trials"][1]["metrics"]["passed"]
            assert s["trials"][2]["metrics"]["passed"]
            if s["decision"] == "Keep baseline":
                assert "best" not in s and "winner" not in s
                assert s["trials"][2]["decision"] == "Passed · no improvement"
                assert s["reservedBaseline"]["passed"]
            else:
                assert len(s["holdout"]) == 2 and all(m["passed"] for m in s["holdout"])
        click("Review")
        if r["reviews"]:
            click("Draft PR")
            expect(t.locator("#outgoing")).not_to_be_empty()
            t.locator("#pr [data-close]").click()
            with t.expect_download() as result:
                click("Git patch ↓")
            assert "@@" in result.value.path().read_text()
    from test_private import fixture

    raw, profile = fixture()
    click("Private run")
    t.set_input_files("#privateZip", dict(name="shop.zip", mimeType="application/zip", buffer=raw))
    t.set_input_files(
        "#privateProfile", dict(name="shop.json", mimeType="application/json", buffer=profile.encode())
    )
    t.click("#privateSubmit")
    expect(t.locator("#privateInfo")).to_contain_text("Basket.java")
    t.click("#privateSubmit")
    expect(t.locator("#privateForm .error")).to_contain_text("approve")
    if os.getenv("REAL_TWINS"):
        t.check("#trustPrivate")
        t.click("#privateSubmit")
        expect(t.locator("#eyebrow")).to_contain_text("PRIVATE RUN")
        t.wait_for_function(
            """()=>/COMPLETE|ERROR/.test(document.querySelector('#phase').textContent)""",
            timeout=480000,
        )
        assert "COMPLETE" in t.locator("#phase").inner_text(), t.locator("#phase").inner_text()
        click("Review")
        assert t.locator("[data-action=draft]").count() == 0
        assert not t.locator("#export").is_visible()
        report = lab.status(None)["run"]
        assert report["private"] and report["reviews"] == 1, report["services"][0]["decision"]
        click("Import API")
        t.set_input_files("#zip", dict(name="shop.zip", mimeType="application/zip", buffer=raw))
        click("Analyze application →")
        expect(t.locator("#privateInfo")).to_contain_text("Basket.java")
        assert not t.locator("#trustPrivate").is_checked()
        print(
            "Private profile Docker build, Java comparison, reserved replay and publication block passed."
        )
    else:
        t.locator("#privateDialog [data-close]").click()
    t.goto("http://" + server.host + "/enterprise")
    t.locator(".v6link").click()
    t.locator("details:has(#campaign) summary").click()
    report9 = dict(version=9, model="offline", budget=2, trials=[
        dict(target="<img src=x>", role="database", passed=True, median=7.5, adjusted=.01),
        dict(target="second", role="allocation", passed=False, rejection="not confirmed")])
    t.set_input_files("#campaign", dict(name="report.json", mimeType="application/json",
                                        buffer=json.dumps(report9).encode()))
    expect(t.locator("#campaignReport")).to_contain_text("1 confirmed")
    expect(t.locator("#campaignReport")).to_contain_text("7.50%")
    assert not t.locator("#campaignReport img").count()
    report9.update(version=10, attribution=dict(stages=dict(cpu=dict(orm=8), allocation=dict(jdbc=4)),
                                               samples=dict(cpu=8, allocation=4), gcMs=8))
    t.set_input_files("#campaign", dict(name="v10.json", mimeType="application/json",
                                        buffer=json.dumps(report9).encode()))
    expect(t.locator("#campaignReport meter")).to_have_count(12)
    expect(t.locator("#campaignReport")).to_contain_text("100.0%")
    report9.update(version=11, control=dict(stable=False, median=10.6, mad=13))
    t.set_input_files("#campaign", dict(name="v11.json", mimeType="application/json",
                                        buffer=json.dumps(report9).encode()))
    expect(t.locator("#campaignReport")).to_contain_text("Scoring blocked")
    expect(t.locator("#campaignReport")).to_contain_text("13.00 percentage points")
    t.set_input_files("#campaign", dict(name="invalid.json", mimeType="application/json", buffer=b"{}"))
    expect(t.locator("#campaignReport")).to_contain_text("valid V9")
    t.locator("details:has(#campaign) summary").click()
    t.locator("#demo").click()
    expect(t.locator("#inspection")).to_contain_text("2 rule targets")
    expect(t.locator("#map")).to_contain_text("Architecture twin")
    t.locator("#node").select_option("Store.java")
    t.locator("[data-path='Items.java']").click()
    expect(t.locator("#node")).to_have_value("Items.java")
    t.click("#start")
    expect(t.locator("#error")).to_contain_text("approve")
    t.set_viewport_size(dict(width=390, height=850))
    assert t.evaluate("document.documentElement.scrollWidth <= innerWidth")
    t.check("#focused")
    expect(t.locator("#mode")).to_have_value("model")
    expect(t.locator("#traffic")).to_have_value("balanced")
    expect(t.locator("#validate")).to_be_checked()
    expect(t.locator("#requests")).to_have_value("280")
    expect(t.locator("#consent")).not_to_be_checked()
    t.check("#approve")
    t.click("#start")
    expect(t.locator("#error")).to_contain_text("approve local AI")
    assert t.evaluate("document.documentElement.scrollWidth <= innerWidth")
    t.uncheck("#focused")
    t.uncheck("#validate")
    t.select_option("#mode", "rules")
    t.select_option("#traffic", "original")
    if os.getenv("REAL_TWINS"):
        t.fill("#attempts", "2")
        t.fill("#requests", "30")
        t.check("#approve")
        t.click("#start")
        expect(t.locator("#status")).to_have_text("RUNNING", timeout=20000)
        t.reload()
        expect(t.locator("#status")).to_have_text("COMPLETE", timeout=360000)
        from enterprise import evolve

        record = evolve.read(t.url.split("#")[-1])
        assert len(record["trials"]) == 2
        assert all(x["search"]["passed"] for x in record["trials"])
        assert len(record["profiles"]) == 1 + len(record["changes"])
        assert "samples" in record["profiles"][0]["trace"]
        expect(t.locator("#instrument")).to_contain_text("Runtime evidence")
        print("V7 profiles", len(record["profiles"]))
        print("V7 two-file Docker experiment passed. Retained", len(record["changes"]))
    assert not errors, errors
    print("API dashboard, import, approval, history, mobile layout and review passed.")
    browser.close()
    server.shutdown()
    server.server_close()
