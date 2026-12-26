"""Download the pinned PubMedBERT weights with resumable byte ranges."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

REVISION = "b79526d6ef3645e0df4530322e266f24c829f5ef"
SIZE = 437_951_328
SHA256 = "929ddc16369bb4ff6f8e92a6ee9f5e0748f2bef33989b5617533dd50beebe4ef"
BASE = "https://huggingface.co/NeuML/pubmedbert-base-embeddings/resolve/"
FOLDER = Path("data/interim/pubmedbert")
BLOCK = 8 * 1024 * 1024


def download(start):
    end = min(start + BLOCK, SIZE) - 1
    out = FOLDER / f"weight_chunk_{start}"
    if out.exists() and out.stat().st_size == end - start + 1:
        return out
    for attempt in range(3):
        try:
            r = requests.get(
                BASE
                + f"{REVISION}/model.safetensors?download=true&range_start={start}",
                headers={"Range": f"bytes={start}-{end}"},
                timeout=(15, 45),
            )
            r.raise_for_status()
            if (
                r.status_code != 206
                or len(r.content) != end - start + 1
                or r.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"
            ):
                raise ValueError(f"Unexpected range starting at {start}")
            out.write_bytes(r.content)
            print(end + 1, flush=True)
            return out
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
    raise RuntimeError("Download attempts exhausted")


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    target = FOLDER / "model.safetensors"
    if not target.exists():
        stage = FOLDER / "weights.download"
        digest = hashlib.sha256()
        with ThreadPoolExecutor(max_workers=8) as executor, stage.open("wb") as out:
            for chunk in executor.map(download, range(0, SIZE, BLOCK)):
                data = chunk.read_bytes()
                digest.update(data)
                out.write(data)
        if digest.hexdigest() != SHA256:
            raise ValueError("Weights do not match the pinned checksum")
        stage.replace(target)
    print(target, target.stat().st_size)
