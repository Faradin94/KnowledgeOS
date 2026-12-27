"""Download the two public ONNX models and verify their SHA-256 checksums."""
from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent
BASE = "https://huggingface.co/"
PROJECTS = {
    "": "sentence-transformers/all-MiniLM-L6-v2",
    "rerank": "cross-encoder/ms-marco-MiniLM-L-6-v2",
}


def fetch_models() -> None:
    for line in (ROOT / "models/SHA256SUMS").read_text().splitlines():
        expected, relative = line.split(maxsplit=1)
        destination = ROOT / relative
        if destination.is_file() and hashlib.sha256(destination.read_bytes()).hexdigest() == expected:
            print(f"Verified {relative}")
            continue
        directory = "rerank" if destination.parent.name == "rerank" else ""
        remote = "onnx/" + destination.name if destination.suffix == ".onnx" else destination.name
        url = BASE + PROJECTS[directory] + "/resolve/main/" + remote
        destination.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {relative}", flush=True)
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as output:
            temporary = Path(output.name)
            try:
                with urllib.request.urlopen(url, timeout=90) as response:
                    while block := response.read(1024 * 1024):
                        output.write(block)
                output.close()
                if hashlib.sha256(temporary.read_bytes()).hexdigest() != expected:
                    raise ValueError(f"Checksum mismatch for {relative}. Review upstream model changes.")
                temporary.replace(destination)
            finally:
                temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    fetch_models()
