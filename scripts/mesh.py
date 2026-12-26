import gzip
from pathlib import Path

import requests

folder = Path("data/raw")
folder.mkdir(parents=True, exist_ok=True)
p = folder / "desc2026.xml"
if not p.exists():
    r = requests.get(
        "https://nlmpubs.nlm.nih.gov/projects/mesh/2026/xmlmesh/desc2026.gz",
        timeout=180,
    )
    r.raise_for_status()
    data = (
        gzip.decompress(r.content)
        if r.content.startswith(bytes([31, 139]))
        else r.content
    )
    if b"DescriptorRecordSet" not in data[:1000]:
        raise ValueError("Expected descriptor XML")
    p.write_bytes(data)
print(p, p.stat().st_size)
