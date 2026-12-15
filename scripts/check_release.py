"""Validate the release set and write checksums for these exact files."""
from email.parser import BytesParser
import hashlib
from pathlib import Path
import re
import tarfile
import tomllib
from zipfile import ZipFile

from readme_renderer.markdown import render

root = Path(__file__).resolve().parents[1]
dist = root / "dist"
project = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]
version = project["version"]
tag = f"v{version}"
repo = project["urls"]["Repository"]
raw = repo.replace("github.com", "raw.githubusercontent.com") + f"/{tag}/"
blob = f"{repo}/blob/{tag}/"
wheel = dist / f"memcourier-{version}-py3-none-any.whl"
source = dist / f"memcourier-{version}.tar.gz"
portable = dist / f"MemCourier-{tag}-win64.zip"
readmes = ["README.md", "README_ZH.md"]
notes = f"docs/RELEASE-{tag}.md"


def text(name):
    return (root / name).read_text(encoding="utf-8")


def check_docs():
    for name in readmes + [notes, "docs/GUIDE_ZH.md", "docs/WORKFLOW.md", "CHANGELOG.md"]:
        body = text(name)
        for url in re.findall(r"\]\(([^)]+)\)", body):
            if url.startswith("#"):
                continue
            url = url.split("#")[0]
            if url.startswith(raw):
                file = root / url[len(raw):]
            elif url.startswith(blob):
                file = root / url[len(blob):]
            elif url.startswith("https://"):
                assert not url.endswith(".png") and "/blob/" not in url, url
                continue
            else:
                assert name not in readmes, url
                file = (root / name).parent / url
            assert file.is_file(), file
        if name in readmes:
            html = render(body)
            assert html and "mermaid" not in body.lower()
            assert f'{raw}docs/pet-bubbles-dark.png' in html and "<pre" in html
            assert f"{repo}/releases/download/{tag}/{portable.name}" in html
            assert blob + readmes[1 - readmes.index(name)] in html
            print(f"Rendered {name} with {html.count('<img ')} images including badges")


def check_packages():
    prefix = f"memcourier-{version}"
    with ZipFile(wheel) as wh, tarfile.open(source) as sd, ZipFile(portable) as win:
        meta = BytesParser().parsebytes(wh.read(f"{prefix}.dist-info/METADATA"))
        assert meta["Version"] == version and meta["Description-Content-Type"].startswith("text/markdown")
        assert meta.get_payload(decode=True).decode("utf-8").splitlines() == text("README.md").splitlines()
        for name in readmes + ["CHANGELOG.md", notes, "docs/WORKFLOW.md", "docs/GUIDE_ZH.md"]:
            assert sd.extractfile(f"{prefix}/{name}").read() == (root / name).read_bytes(), name
        for path in (root / "src/memcourier").rglob("*"):
            if path.suffix not in {".md", ".png", ".wav", ".py"}:
                continue
            name = path.relative_to(root / "src").as_posix()
            assert wh.read(name) == sd.extractfile(f"{prefix}/src/{name}").read() == path.read_bytes(), name
            if path.suffix != ".py":
                assert win.read("_internal/" + name) == path.read_bytes(), name
        for name in ("LICENSE", "THIRD_PARTY_LICENSES.md"):
            assert wh.read(f"{prefix}.dist-info/licenses/{name}") == win.read(name) == (root / name).read_bytes()
        assert wh.testzip() is None and win.testzip() is None


if __name__ == "__main__":
    check_docs()
    check_packages()
    lines = []
    for file in (wheel, source, portable):
        with file.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        lines.append(f"{digest}  {file.name}\n")
    (dist / "SHA256SUMS.txt").write_text("".join(lines), encoding="ascii", newline="\n")
    print("".join(lines), end="")
