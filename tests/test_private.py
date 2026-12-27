"""Public test inputs for the private profile interface. No user material."""

import base64
from pathlib import Path
import hashlib
import io
import json
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import engine
from enterprise import catalog, lab, private_run as pr


def fixture():
    # Deliberate delay makes this a predictable gate exercise, not a performance claim.
    src = """import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
class Basket {
 public static void main(String[] args) throws Exception {
   var server = HttpServer.create(new InetSocketAddress("127.0.0.1",8080),0);
   server.createContext("/sum", req -> {
     try { Thread.sleep(25); } catch (InterruptedException e){Thread.currentThread().interrupt();}
     byte[] value = "7".getBytes();
     req.getResponseHeaders().add("Content-Type","application/json");
     req.sendResponseHeaders(200,value.length);
     req.getResponseBody().write(value);
     req.close();
   });
   server.start();
 }
}
"""
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as z:
        z.writestr("shop/Basket.java", src)
        z.writestr("shop/local.txt", "not included")
    data = raw.getvalue()
    spec = dict(
        language="java",
        file="Basket.java",
        tests=["sh", "-ec", "test -s /opt/fixtures/h2-2.3.232.jar && javac Basket.java"],
        start=["java", "Basket"],
    )
    cases = {
        k: [dict(name=k, path="/sum?item=" + k, status=200, value=7, load=True)]
        for k in ("search", "holdout")
    }
    contract = {"paths": {"/sum": {"get": {"responses": {"200": {}}}}}}
    start = src.index("25")
    profile = dict(
        version=1,
        sha256=hashlib.sha256(data).hexdigest(),
        include=["Basket.java"],
        overlay={
            "lab.json": json.dumps(spec),
            "cases.json": json.dumps(cases),
            "openapi.json": json.dumps(contract),
        },
        edits=[dict(start=start, end=start + 2, text="0")],
    )
    return data, json.dumps(profile)


class PrivateRun(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for module, name, value in [
            (pr, "ROOT", Path(tmp.name) / "local"),
            (engine, "HOME", Path(tmp.name) / "work"),
        ]:
            ctx = patch.object(module, name, value)
            ctx.start()
            self.addCleanup(ctx.stop)
        data, profile = fixture()
        self.obj = dict(zip=base64.b64encode(data).decode(), profile=profile)

    def test_match_and_preview(self):
        _, _, files, spec, candidate = pr.parse(self.obj)
        self.assertEqual(spec["image"], pr.IMAGE)
        self.assertNotIn("local.txt", files)
        self.assertIn("sleep(0)", candidate)
        with self.assertRaisesRegex(ValueError, "different ZIP"):
            pr.parse(dict(self.obj, zip="YQ=="))
        with self.assertRaisesRegex(ValueError, "No profile"):
            pr.parse(dict(zip=self.obj["zip"]))
        with self.assertRaisesRegex(ValueError, "approve"):
            lab.handle("private-start", self.obj)
        self.assertEqual(list(lab.home().iterdir()), [])

    def test_invalid_assets(self):
        for name in ("../escape", "Basket.java", ".env"):
            p = json.loads(self.obj["profile"])
            p["overlay"][name] = "not permitted"
            with self.assertRaisesRegex(ValueError, "overlay|Invalid relative file path"):
                pr.parse(dict(self.obj, profile=json.dumps(p)))

    def test_bad_edits(self):
        for edits in [None, [], [1], [{"start": -1, "end": 0, "text": "x"}]]:
            p = json.loads(self.obj["profile"])
            p["edits"] = edits
            with self.assertRaisesRegex(ValueError, "edit"):
                pr.parse(dict(self.obj, profile=json.dumps(p)))

    def test_retry(self):
        review = lab.handle("private-review", self.obj)
        args = dict(self.obj, approve=True, fingerprint=review["fingerprint"])
        with self.assertRaisesRegex(ValueError, "approve"):
            lab.handle("private-start", dict(args, profile=args["profile"] + " "))
        with patch.object(pr, "images", side_effect=ValueError("Docker unavailable")), patch.object(
            lab, "health"
        ) as health:
            uid = lab.handle("private-start", args)["id"]
            import time

            for _ in range(100):
                if not lab.active:
                    break
                time.sleep(0.02)
            self.assertEqual(lab.read(uid)["status"], "error")
            health.assert_not_called()
        self.assertEqual(lab.handle("inspect", dict(zip=args["zip"])), {"privateMatch": True})
        self.assertEqual(lab.handle("private-review", dict(zip=args["zip"])), review)
        self.assertEqual(list(lab.home().iterdir()), [])
        with patch.object(catalog, "github") as gh:
            with self.assertRaisesRegex(ValueError, "cannot be published"):
                lab.publish(dict(id=uid))
            gh.assert_not_called()

    def test_context(self):
        with patch.object(pr.shutil, "which", return_value="docker"), patch.object(
            pr.runner, "docker", return_value=b"tcp://remote"
        ):
            with self.assertRaisesRegex(ValueError, "local Docker"):
                pr.local_engine()

    def test_build_inputs(self):
        jar = pr.directory("libraries") / "sample.jar"
        jar.write_bytes(b"public sample")
        seen = []

        def build(*args, **kwargs):
            folder = Path(args[-1])
            seen.append({p.name for p in folder.rglob("*") if p.is_file()})

        import threading

        with patch.object(pr, "local_engine"), patch.object(
            pr, "public_libraries", return_value=[jar]
        ), patch.object(pr.runner, "docker", build):
            pr.images(lambda _: None, threading.Event())
        self.assertEqual(seen, [{"sample.jar", "Dockerfile"}, {"replay.py", "twin.py", "Dockerfile"}])
