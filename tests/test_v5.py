import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from enterprise import lab, onboard, runner, catalog
import engine


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old = engine.HOME
        self.addCleanup(setattr, engine, "HOME", old)
        engine.HOME = Path(tmp.name)
        self.files = {
            "pom.xml": b"<project><parent><groupId>org.example</groupId><artifactId>starter</artifactId><version>1</version></parent></project>",
            "shop/pom.xml": b"<project/>",
            "shop-mocks/pom.xml": b"<project/>",
            "shop-mocks/src/main/App.java": b"@SpringBootApplication class M {}",
            "shop/src/main/App.java": b'@SpringBootApplication @RequestMapping("/v3") class Shop { @GetMapping("/stock/{id}") void find(){ items.stream().collect(toList()); }}',
        }
        self.key = lab.inspect(
            dict(files=[[k, base64.b64encode(v).decode()] for k, v in self.files.items()])
        )["id"]
        self.plan = lab.handle("plan", {"id": self.key})
        self.draft = self.plan["draft"]

    def test_manifests(self):
        self.assertEqual(self.plan["build"], "Maven")
        self.assertEqual(self.plan["routes"], ["/v3/stock/{id}"])
        self.assertTrue(self.plan["dependencies"][0]["parent"])
        self.assertEqual(self.draft["lab.json"]["tests"][-2], "shop")
        self.assertIn("ArrayList", lab.handle("preview", dict(id=self.key, draft=self.draft))["patch"])

    def test_languages(self):
        for name, lang, build in [
            ("Gemfile", "x.rb", "Bundler"),
            ("build.gradle.kts", "x.java", "Gradle"),
        ]:
            files = {name: b"", lang: b""}
            self.assertEqual(onboard.plan(files, catalog.inventory(files))["build"], build)
        self.assertIn(".find", onboard.propose("ruby", "a.select { |s| s.valid? }.first"))

    def test_contract(self):
        with self.assertRaisesRegex(ValueError, "Replace both"):
            lab.handle("prepare", dict(id=self.key, draft=self.draft))
        for group in self.draft["cases.json"].values():
            group[0]["value"] = {}
        result = lab.handle("prepare", dict(id=self.key, draft=self.draft))
        self.assertTrue(result["ready"])
        self.assertEqual(lab.source(self.key), self.files)
        self.assertNotEqual(result["id"], self.key)

    def test_junit(self):
        doc = '<testsuite><testcase name="a"/><testcase name="b"><error>private details</error></testcase><testcase name="c"><skipped/></testcase></testsuite>'
        q = lab.handle("junit", dict(id=self.key, reports=[doc]))
        self.assertEqual([q["passed"], q["failed"], q["skipped"]], [1, 1, 1])
        self.assertNotIn("private details", lab.file(self.key, ".qa").read_text())
        with self.assertRaisesRegex(ValueError, "JUnit failures"):
            lab.launch(dict(projects=[self.key], approve=True))
        with self.assertRaises(ValueError):
            onboard.reports([doc, doc])

    def test_private_destination(self):
        uid = "a" * 12
        lab.save(
            dict(
                id=uid,
                status="complete",
                services=[dict(project=self.key, source="before", winner="after")],
            )
        )
        with patch.object(
            catalog, "github", return_value=dict(full_name="org/repo", private=False)
        ) as api:
            with self.assertRaisesRegex(ValueError, "private destination"):
                lab.publish(
                    dict(
                        id=uid,
                        index=0,
                        repo="org/repo",
                        path="app.rb",
                        confirm=catalog.HOST + "/org/repo/app.rb",
                    )
                )
            self.assertEqual(api.call_count, 1)

    def test_preflight(self):
        with patch.object(
            runner, "docker", return_value=b"bellbotics-probe:5\nevolution-local:5"
        ) as docker, patch.object(runner, "bench") as bench:
            with self.assertRaisesRegex(ValueError, "Approve"):
                lab.handle("check", dict(id=self.key, draft=self.draft))
            bench.assert_not_called()
            self.draft["lab.json"]["database"] = "postgres"
            with self.assertRaisesRegex(ValueError, "postgres:16"):
                lab.handle("check", dict(id=self.key, draft=self.draft, approve=True))
            bench.assert_not_called()

    def test_evidence(self):
        m = dict(p95=10, cpu=2, memory=40, rps=70, checks=[dict(ok=True)])
        body = lab.review_body(dict(id="abc"), dict(holdout=[m, m], gain=5))
        self.assertIn("Candidate | 10", body)
        self.assertIn("Objective gain: 5%", body)

    def test_dependency_pack(self):
        import io, tarfile
        from enterprise.maven_image import context

        root = engine.HOME
        artifact = root / "example" / "widget" / "1" / "widget-1.jar"
        artifact.parent.mkdir(parents=True)
        artifact.write_bytes(b"example")
        (root / "settings.xml").write_text("ignored")
        (artifact.parent / "secrets.txt").write_text("ignored")
        buf = io.BytesIO()
        self.assertEqual(context(root, buf), 1)
        buf.seek(0)
        with tarfile.open(fileobj=buf) as archive:
            self.assertEqual(
                archive.getnames(), ["Dockerfile", "repository/example/widget/1/widget-1.jar"]
            )

    def test_baseline_replays_reserved_cases(self):
        key = lab.inspect(dict(sample="regions"))["id"]
        draft = lab.handle("plan", dict(id=key))["draft"]
        key = lab.handle("prepare", dict(id=key, draft=draft))["id"]
        r = dict(
            id="e" * 12,
            services=[],
            reviews=0,
            config=dict(
                count=8, models=[], rounds=1, goal="performance", profile="normal", automatic=False
            ),
        )
        with patch.object(lab, "measured", return_value=dict(passed=True)) as bench:
            lab.process(r, key)
        self.assertEqual(bench.call_count, 2)
        self.assertNotEqual(*[x.args[-1]["checks"] for x in bench.call_args_list])
        self.assertEqual(r["services"][0]["decision"], "Baseline verified")
        self.assertNotIn("winner", r["services"][0])
