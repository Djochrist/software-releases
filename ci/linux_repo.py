"""Build an isolated, signed TypeError Linux channel. Never pushes or deploys."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

PUBLIC = "25F1DBB6245B6D4CE61A8D1408A5DFE2569A8060"
ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd).decode().strip()


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_rpm_files(rpm):
    """Require a root-owned, non-writable installation tree and mandatory notices."""
    query = "[%{FILENAMES} %{FILEMODES:octal} %{FILEUSERNAME} %{FILEGROUPNAME} %{FILEFLAGS:fflags}\\n]"
    listing = run("rpm", "-qp", "--qf", query, rpm)
    expected = {"/usr/lib/typeerror/TypeError"}
    required = {"/usr/share/licenses/typeerror/" + name for name in
                ("LICENSE", "COPYRIGHT", "LICENSE-GPL-3.0-HISTORICAL.txt", "THIRD_PARTY_NOTICES.md")}
    for line in listing.splitlines():
        path, mode, owner, group, *flags = line.split()
        bits = int(mode, 8)
        require(owner == group == "root" and not bits & 0o6022, "Unexpected RPM permissions")
        if path in expected and bits == 0o100755:
            expected.remove(path)
        if path in required and bits == 0o100644 and flags and "l" in flags[0]:
            required.remove(path)
    require(not expected and not required, "Missing executable or mandatory licence files")


def build(src, dest, version, revision, test=False):
    key = os.environ["RELEASE_KEY"]
    require(re.fullmatch(r"[A-F0-9]{40}", key), "Full signing fingerprint required")
    require((key != PUBLIC) if test else (key == PUBLIC), "Wrong channel key")
    require(re.fullmatch(r"(0|[1-9]\d{0,8})(\.(0|[1-9]\d{0,8})){2}", version, re.ASCII)
            and 0 < revision < 1000000, "Invalid version or revision")
    require(not dest.exists(), "Use a new staging directory")
    if test:
        require(ROOT not in dest.resolve().parents, "Keep test signatures outside repository")
    previous = ROOT / "docs/linux/catalog.json"
    if not test and previous.exists() and previous.read_bytes().strip() != b'null':
        run("gpgv", "--keyring", ROOT / "docs/release.gpg", previous.with_suffix(".json.sig"), previous)
        old = json.loads(previous.read_text())
        require(tuple(map(int, version.split("."))) > tuple(map(int, old["version"].split("."))),
                "Stable version must increase")
    evr = f"{version}-{revision}"
    deb = src / f"typeerror_{evr}_amd64.deb"
    rpm = src / f"typeerror-{evr}.x86_64.rpm"
    tar = src / f"typeerror-{version}-linux-x86_64.tar.gz"
    for path in (deb, rpm, tar):
        require(path.is_file() and 0 < path.stat().st_size < 100000000, str(path))
    for field, value in (("Architecture", "amd64"), ("Package", "typeerror"), ("Version", evr)):
        require(run("dpkg-deb", "-f", deb, field) == value, field)
    require(run("rpm", "-qp", "--qf", "%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}", rpm)
            == rpm.stem, "Invalid RPM")
    check_rpm_files(rpm)
    apt = dest / "apt"
    dist = apt / "dists/stable"
    index = dist / "main/binary-amd64/Packages"
    index.parent.mkdir(parents=True)
    (apt / "pool").mkdir()
    (dest / "rpm").mkdir()
    pub = dest / "release.gpg"
    pub.write_bytes(subprocess.check_output(["gpg", "--batch", "--export", key]))
    asc = dest / "release.asc"
    asc.write_bytes(subprocess.check_output(["gpg", "--armor", "--export", key]))
    require(pub.stat().st_size > 0, "Missing public key")

    def sign(path, out, mode="--detach-sign"):
        run("gpg", "--batch", "--armor", "--local-user", key, "--output", out, mode, path)
        run("gpgv", "--keyring", pub, out, *([path] if mode == "--detach-sign" else []))

    shutil.copyfile(deb, apt / "pool" / deb.name)
    index.write_text(run("dpkg-scanpackages", "pool", cwd=apt) + "\n\n")
    release = dist / "Release"
    now = datetime.datetime.now(datetime.timezone.utc)
    release.write_text("Origin: Djochrist\nLabel: TypeError\nSuite: stable\nCodename: stable\n"
                       "Architectures: amd64\nComponents: main\n"
                       f"Date: {now:%a, %d %b %Y %H:%M:%S +0000}\nSHA256:\n"
                       f" {digest(index)} {index.stat().st_size} {index.relative_to(dist)}\n")
    sign(release, dist / "InRelease", "--clearsign")
    sign(release, dist / "Release.gpg")
    signed = dest / "rpm" / rpm.name
    shutil.copyfile(rpm, signed)
    options = ["--define", f"_openpgp_sign_id {key}"]
    if run("rpm", "--version").split()[-1].startswith("4."):
        options = ["--define", f"_gpg_name {key}", "--define", "__gpg /usr/bin/gpg"]
    run("rpmsign", *options, "--addsign", signed)
    with tempfile.TemporaryDirectory() as db:
        run("rpmkeys", "--dbpath", db, "--import", asc)
        run("rpmkeys", "--dbpath", db, "--checksig", "--verbose", signed)
        report = run("rpm", "--dbpath", db, "-Kv", signed)
        require(any("signature" in line.lower() and "OK" in line for line in report.splitlines()),
                "Missing RPM signature")
    run("createrepo_c", "--compatibility", dest / "rpm")
    meta = dest / "rpm/repodata/repomd.xml"
    sign(meta, meta.with_suffix(".xml.asc"))
    shutil.copyfile(tar, dest / tar.name)
    files = [apt / "pool" / deb.name, signed, dest / tar.name]
    catalog = dest / "catalog.json"
    catalog.write_text(json.dumps(dict(app="typeerror-linux", version=version, revision=revision,
        files={p.suffix[1:]:digest(p) for p in files}), indent=2) + "\n")
    sign(catalog, dest / "catalog.json.sig")
    (dest / "latest.txt").write_text(version + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("src", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("version")
    parser.add_argument("revision", type=int)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    os.umask(0o022)
    build(args.src.resolve(), args.dest.resolve(), args.version, args.revision, args.test)
