"""Check that the licence metadata of a wheel lists the licences that the wheel ships.

The check reads License-Expression and License-File from the METADATA of the wheel. It fails when:

1. a licence file in the wheel (LICENSE*, LICENCE*, NOTICE*, COPYING*) names a licence that the expression
   does not list;
2. a licence file in the wheel is not listed in License-File;
3. a folder holds a data file of more than 200 kB, and neither that folder nor a parent folder inside the
   package holds a licence file.

A repository can allow an exception with a reason, in its pyproject.toml:

    [tool.wheel-licence-check.allow]
    "pkg/_thirdparty/x/LICENSE-CC-BY-4.0.txt" = "covers model files that download at run time; the wheel has none"
    "pkg/data/own" = "data written by the authors of the package, under the package licence"

A key that is a licence file stops rules 1 and 2 for that file. A key that is a folder stops rule 3 for that folder
and its sub-folders. A key that matches no file in the wheel is an error, so a stale entry does not stay.

Usage:
    check_wheel_licences.py --build SOURCE_DIR      build the wheel, then check it
    check_wheel_licences.py WHEEL [--config PYPROJECT]
"""
import argparse
import re
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from email.parser import Parser
from pathlib import Path

LARGE = 200_000
LICENCE_FILE = re.compile(r"^(LICEN[CS]E|NOTICE|COPYING)", re.IGNORECASE)
CODE_SUFFIXES = (".py", ".pyi", ".pyc", ".so", ".pyd", ".dll", ".dylib")

# Text by which a licence file names a licence -> a pattern that an identifier in the expression must match
# for the licence to count as listed. CC BY must not match CC BY-SA, CC BY-NC or CC BY-ND.
CC_VARIANT = r"(?![ -](SA|NC|ND)\b)"
# MPL and EPL define Secondary License by naming GNU licences. Those names
# are options in the definition, not the licence of the text itself.
SECONDARY_LICENSE_DEFINITION = re.compile(
    r"\bsecondary\s+licen[cs]e\b[\"'“”]?\s+means\s+.*?\.(?=\s|$)",
    re.IGNORECASE | re.DOTALL,
)
LICENCES = {
    "Apache-2.0": (r"Apache License,? (Version )?2\.0|\bApache-2\.0\b", r"Apache-2\.0"),
    "MIT": (r"\bMIT License\b|\bMIT-licen[cs]ed\b", r"MIT(-0)?"),
    "BSD": (r"Redistribution and use in source and binary forms|\bBSD-[234]-Clause\b", r"BSD-.*"),
    "ISC": (r"\bISC License\b|Permission to use, copy, modify, and/or distribute this software", r"ISC"),
    "Unicode-3.0": (r"UNICODE LICENSE V3|\bUnicode-3\.0\b", r"Unicode-3\.0"),
    "Unicode-DFS": (r"UNICODE, INC\. LICENSE AGREEMENT|\bUnicode-DFS-201[56]\b", r"Unicode-DFS-201[56]"),
    "CC0-1.0": (r"\bCC0[ -]1\.0\b", r"CC0-1\.0"),
    "CC-BY-SA": (r"\bCC[ -]BY-SA\b|Attribution-ShareAlike \d", r"CC-BY-SA-.*"),
    "CC-BY": (rf"\bCC[ -]BY{CC_VARIANT}[ -]\d\.\d\b|Creative Commons Attribution \d\.\d", r"CC-BY-\d\.\d"),
    "CC-BY-NC": (r"\bCC[ -]BY-NC\b|Attribution-NonCommercial\b", r"CC-BY-NC.*"),
    "CC-BY-ND": (r"\bCC[ -]BY-ND\b|NoDerivatives", r"CC-BY(-NC)?-ND.*"),
    "MPL-2.0": (r"Mozilla Public License,? (Version |v\. ?)?2\.0|\bMPL-2\.0\b", r"MPL-2\.0"),
    "GPL-family": (r"GNU (Lesser |Affero |Library )?General Public License|\b[AL]?GPL(v?\d|-\d)",
                   r"[AL]?GPL-.*"),
    "ODbL": (r"Open Database License|\bODbL\b", r"ODbL-1\.0"),
}


def licences_named(text):
    """The licences that a licence text names."""
    text = SECONDARY_LICENSE_DEFINITION.sub("", text)
    return {name for name, (pattern, _) in LICENCES.items() if re.search(pattern, text, re.IGNORECASE)}


def expression_ids(expression):
    return set(re.findall(r"[A-Za-z0-9.+-]+", expression or "")) - {"AND", "OR", "WITH"}


def listed(licence, ids):
    return any(re.fullmatch(LICENCES[licence][1], i) for i in ids)


def build_wheel(source, out):
    run = subprocess.run(["uv", "build", "--wheel", "--out-dir", str(out), str(source)],
                         capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"the wheel did not build:\n{run.stderr}")
    return next(Path(out).glob("*.whl"))


def load_allow(pyproject):
    if not pyproject or not Path(pyproject).is_file():
        return {}
    with open(pyproject, "rb") as f:
        return tomllib.load(f).get("tool", {}).get("wheel-licence-check", {}).get("allow", {})


def check(wheel_path, allow):
    """Return (errors, warnings, report lines) for one wheel."""
    wheel = zipfile.ZipFile(wheel_path)
    names = wheel.namelist()
    meta_name = next(n for n in names if n.endswith(".dist-info/METADATA"))
    dist_info = meta_name.rsplit("/", 1)[0] + "/"
    meta = Parser().parsestr(wheel.read(meta_name).decode())
    expression = meta.get("License-Expression")
    ids = expression_ids(expression)
    license_files = set(meta.get_all("License-File") or [])
    errors, warnings = [], []
    report = [f"wheel: {Path(wheel_path).name}", f"License-Expression: {expression}",
              f"License-File: {sorted(license_files)}"]
    if not expression:
        errors.append("the wheel has no License-Expression")

    # A licence file at its path in the package, or its PEP 639 copy under .dist-info/licenses/.
    licence_files = {}
    for n in names:
        if (n.endswith("/") or n.endswith(CODE_SUFFIXES)
                or not LICENCE_FILE.match(n.rsplit("/", 1)[-1])):
            continue
        if n.startswith(dist_info + "licenses/"):
            licence_files.setdefault(n[len(dist_info + "licenses/"):], n)
        elif not n.startswith(dist_info):
            licence_files[n] = n
    used_allow = set()

    def listed_file(path, member):
        if path in license_files:
            return True
        # PEP 639 keeps the source path in License-File and in the dist-info
        # copy. A src layout drops the leading src/ from the package copy.
        content = wheel.read(member)
        return any(
            listed.endswith("/" + path)
            and dist_info + "licenses/" + listed in names
            and wheel.read(dist_info + "licenses/" + listed) == content
            for listed in license_files
        )

    for path, member in sorted(licence_files.items()):
        named = licences_named(wheel.read(member).decode("utf-8", "ignore"))
        report.append(f"  {path}: {sorted(named) or 'no licence the check knows'}")
        if path in allow:
            used_allow.add(path)
            report.append(f"    allowed: {allow[path]}")
            continue
        if not listed_file(path, member):
            errors.append(f"{path}: the wheel ships it, but License-File does not list it")
        if not named:
            warnings.append(f"{path}: names no licence that the check knows; read it")
        missing = sorted(lic for lic in named if not listed(lic, ids))
        if missing:
            errors.append(f"{path}: names {', '.join(missing)}, which License-Expression does not list")

    def covered(folder):
        parts = folder.split("/")
        for i in range(len(parts), 0, -1):
            parent = "/".join(parts[:i])
            if parent in allow:
                used_allow.add(parent)
                return True
            if any(p.rsplit("/", 1)[0] == parent for p in licence_files if "/" in p):
                return True
        return False

    large = {}
    for info in wheel.infolist():
        n = info.filename
        if (info.file_size > LARGE and "/" in n and not n.startswith(dist_info)
                and not n.endswith(CODE_SUFFIXES) and not LICENCE_FILE.match(n.rsplit("/", 1)[-1])):
            large.setdefault(n.rsplit("/", 1)[0], []).append((n, info.file_size))
    for folder, files in sorted(large.items()):
        if not covered(folder):
            biggest = max(files, key=lambda f: f[1])
            errors.append(f"{folder}/: {len(files)} data file(s) over {LARGE // 1000} kB "
                          f"(largest {biggest[0]}, {biggest[1] // 1000} kB) and no licence file in the folder")

    for key in sorted(set(allow) - used_allow):
        if not any(n == key or n.startswith(key.rstrip("/") + "/") for n in names):
            errors.append(f"allow entry {key!r} matches nothing in the wheel; remove it")
    report.append(f"licence files: {len(licence_files)}; folders with large data: {len(large)}")
    return errors, warnings, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("wheel", nargs="?", help="a built wheel")
    parser.add_argument("--build", metavar="SOURCE_DIR", help="build the wheel of this source tree, then check it")
    parser.add_argument("--config", help="pyproject.toml with [tool.wheel-licence-check.allow] "
                                         "(default: SOURCE_DIR/pyproject.toml with --build)")
    args = parser.parse_args(argv)
    if bool(args.wheel) == bool(args.build):
        parser.error("give a wheel or --build SOURCE_DIR")
    config = args.config or (Path(args.build) / "pyproject.toml" if args.build else None)
    allow = load_allow(config)
    with tempfile.TemporaryDirectory() as out:
        wheel = build_wheel(args.build, out) if args.build else args.wheel
        errors, warnings, report = check(wheel, allow)
    print("\n".join(report))
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"FAIL: {e}")
    print("result:", "FAIL" if errors else "PASS")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
