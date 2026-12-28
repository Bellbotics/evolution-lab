"""Local-only bridge to the checksum-pinned Qwen3-32B reasoning model."""
import hashlib
import json
from pathlib import Path
import subprocess

SHA = "f56466009e871000ba6b589dede83d5dfd6d5bfc7c1f7b879122514369223468"
MODEL = "Qwen3-32B-UD-IQ1_S"


SHA11 = "cd88ad3379043617fe7028b808ac67b01c9dda29d34d173de958dd467bda1e75"
MODEL11 = "Qwen3-32B-UD-IQ2_XXS"


class Qwen32:
    def __init__(self, path, v11=False):
        self.model = MODEL11 if v11 else MODEL
        digest = hashlib.sha256()
        with Path(path).open("rb") as src:
            for block in iter(lambda: src.read(8 * 1024**2), b""):
                digest.update(block)
        if digest.hexdigest() != (SHA11 if v11 else SHA):
            raise ValueError("Expected the pinned Qwen3 32B GGUF")
        self.path = Path(path).resolve()
        self.process = None
        self.usage = []

    def receive(self):
        for line in self.process.stdout:
            if line.startswith("@@V10 "):
                return json.loads(line[6:])
        raise RuntimeError("Local reasoning process stopped")

    def __enter__(self):
        self.process = subprocess.Popen(["node", Path(__file__).with_name("qwen32.mjs"), self.path, self.model],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, encoding="utf-8")
        try:
            if not self.receive().get("ready"):
                raise RuntimeError("Local model failed to start")
        except BaseException:
            self.close()
            raise
        return self

    def __call__(self, model, prompt, seed):
        if model != self.model:
            raise ValueError("Unexpected model")
        self.process.stdin.write(json.dumps(dict(prompt=prompt, seed=seed)) + "\n")
        self.process.stdin.flush()
        result = self.receive()
        if "error" in result:
            raise ValueError(result["error"])
        value = result.pop("replacement")
        self.usage.append(dict(result, seed=seed))
        return value

    def close(self):
        if self.process is not None:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.process.stdout.close()
            self.process = None

    def __exit__(self, *args):
        self.close()
