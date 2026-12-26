"""Code and settings only. No recursive inclusion of research data."""

import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

files = [
    Path(p)
    for p in [
        "run.py",
        "pyproject.toml",
        "Makefile",
        "RUNBOOK.md",
        "DATA_EXPORT_CHECKLIST.md",
        "data/schema.md",
        "data/README.md",
        "tests/fixtures/build.py",
    ]
]
files += (
    list(Path("src").rglob("*.py"))
    + list(Path("configs").glob("*.yaml"))
    + list(Path("tests").glob("test_*.py"))
    + list(Path("scripts").glob("*.py"))
    + [Path("configs/references.txt")]
)
folder = Path("outputs")
folder.mkdir(exist_ok=True)
archive = folder / "BioContrastTM-code.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as z:
    for p in sorted(files):
        assert p.resolve() == Path.cwd() / p and p.suffix in {
            ".py",
            ".md",
            ".yaml",
            ".toml",
            ".txt",
            "",
        }
        assert not re.search(
            rb'(?i)(?:api_key|password|secret|access_token)\s*=\s*["\x27][^"\x27]{5,}',
            p.read_bytes(),
        )
        z.write(p, p.as_posix())
with ZipFile(archive) as z:
    assert z.testzip() is None and not any(
        s.startswith(("data/raw", "outputs/", "paper/", ".env")) for s in z.namelist()
    )
    print(archive, len(z.namelist()), "files verified")
