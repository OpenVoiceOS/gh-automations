"""Compare the tables and YAML examples in the docs with the source files.

Standard library only. Reads the workflow files and scripts as text. Exits 1 on a difference.
"""
import ast
import csv
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"
DOCS = ROOT / "docs"
PREFIX = "OpenVoiceOS/gh-automations/.github/workflows/"

problems = []
counts = {}


def compare(what, documented, actual):
    counts[what.split(":")[0]] = counts.get(what.split(":")[0], 0) + 1
    if documented != actual:
        problems.append(f"{what}\n    docs:   {documented}\n    source: {actual}")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def scalar(text):
    text = text.strip()
    if text.startswith('"'):
        return json.loads(re.match(r'"(?:[^"\\]|\\.)*"', text).group(0))
    if text.startswith("'"):
        return re.match(r"'((?:[^']|'')*)'", text).group(1).replace("''", "'")
    return text.split(" #")[0].strip()


def block(lines, key, indent):
    """The lines below `key:` at this indent, up to the next line that is not deeper."""
    start = next((i for i, l in enumerate(lines) if re.match(rf"^ {{{indent}}}{key}:\s*(#.*)?$", l)), None)
    if start is None:
        return []
    out = []
    for line in lines[start + 1:]:
        if line.strip() and not line.lstrip().startswith("#") and len(line) - len(line.lstrip()) <= indent:
            break
        out.append(line)
    return out


def entries(lines, indent):
    names = [m.group(1) for l in lines if (m := re.match(rf"^ {{{indent}}}([\w-]+):", l))]
    return {name: block(lines, name, indent) for name in names}


def attribute(lines, name):
    for line in lines:
        if m := re.match(rf"^\s+{name}:\s*(.*)$", line):
            return m.group(1)
    return None


def reusable():
    found = {}
    for path in sorted(WORKFLOWS.glob("*.yml")):
        lines = path.read_text(encoding="utf-8").splitlines()
        call = block(block(lines, "on", 0), "workflow_call", 2)
        if call and not path.name.startswith("self-check"):
            found[path.name] = (lines, call)
    return found


def inputs_of(call):
    out = {}
    for name, body in entries(block(call, "inputs", 4), 6).items():
        kind = scalar(attribute(body, "type"))
        if attribute(body, "required") and scalar(attribute(body, "required")) == "true":
            default = "required"
        else:
            raw = attribute(body, "default")
            value = "" if raw is None else scalar(raw)
            default = value if value != "" else '""'
        out[name] = (kind, default)
    return out


def permissions_of(lines):
    rank = {"read": 1, "write": 2}
    merged = {}
    for body in entries(block(lines, "jobs", 0), 2).values():
        for line in block(body, "permissions", 4):
            if m := re.match(r"^\s+([\w-]+):\s*(read|write)", line):
                scope, level = m.groups()
                if rank[level] > rank.get(merged.get(scope), 0):
                    merged[scope] = level
    return merged


def cells(row):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row.strip())[1:-1]]


def table(text, header):
    """Rows of the first table whose header row starts with these cells."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("|") and cells(line)[:len(header)] == header:
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append(cells(row))
            return rows
    return []


def plain(cell):
    return cell.strip("`")


def sections(text):
    parts = re.split(r"(?m)^## `([\w.-]+\.yml)`.*$", text)
    return {parts[i]: parts[i + 1].split("\n## ")[0] for i in range(1, len(parts), 2)}


def check_reference(workflows):
    text = read("docs/workflow-reference.md")
    found = sections(text)
    compare("sections", sorted(found), sorted(workflows))
    for name, (lines, call) in workflows.items():
        body = found.get(name, "")
        documented = {plain(r[0]): (r[1], plain(r[2])) for r in table(body, ["Input", "Type", "Default"])}
        compare(f"inputs: {name}", documented, inputs_of(call))
        for secret in entries(block(call, "secrets", 4), 6):
            compare(f"secrets: {name} {secret}", f"`{secret}`" in body, True)
    documented = {}
    for row in table(text, ["Workflow", "Permissions that the jobs declare"]):
        documented[plain(row[0])] = dict(re.findall(r"`([\w-]+): (read|write)`", row[1]))
    actual = {n: p for n, (lines, _) in workflows.items() if (p := permissions_of(lines))}
    compare("permissions", documented, actual)


def check_section_ids(workflows):
    actual = set()
    for name, (lines, _) in workflows.items():
        source = "\n".join(lines)
        ids = re.findall(r'--section-id "([^"]+)"', source) + re.findall(r'SECTION_ID="([^"]+)"', source)
        actual |= {(name, i.split("$")[0]) for i in ids if not i.startswith("$")}
    rows = table(read("docs/workflow-reference.md"), ["Workflow", "Section id"])
    documented = {(plain(r[0]), i.split("<")[0]) for r in rows for i in re.findall(r"`([^`]+)`", r[1])}
    compare("section ids", sorted(documented), sorted(actual))


def check_examples_yaml(workflows):
    pages = [ROOT / "README.md", ROOT / "AGENTS.md", *sorted(DOCS.glob("*.md"))]
    for page in pages:
        for snippet in re.findall(r"```yaml\n(.*?)```", page.read_text(encoding="utf-8"), re.S):
            lines = snippet.splitlines()
            for i, line in enumerate(lines):
                m = re.match(rf"^(\s*)uses: {re.escape(PREFIX)}([\w.-]+)@(\S+)", line)
                if not m:
                    continue
                indent, name, ref = len(m.group(1)), m.group(2), m.group(3)
                where = f"example: {page.name} {name}"
                compare(f"{where} is reusable", name in workflows, True)
                compare(f"{where} ref", ref, "dev")
                if name not in workflows:
                    continue
                job = []
                for later in lines[i + 1:]:
                    if later.strip() and len(later) - len(later.lstrip()) < indent:
                        break
                    job.append(later)
                passed = []
                for body_line in block(job, "with", indent):
                    if k := re.match(rf"^ {{{indent + 2}}}([\w-]+):", body_line):
                        passed.append(k.group(1))
                declared = inputs_of(workflows[name][1])
                compare(f"{where} unknown inputs", [k for k in passed if k not in declared], [])
                missing = [k for k, v in declared.items() if v[1] == "required" and k not in passed]
                compare(f"{where} missing required inputs", missing, [])


def check_catalog(workflows):
    text = read("docs/index.md")
    documented = sorted(plain(r[0]) for r in table(text, ["Workflow", "Use it to"]))
    compare("catalog", documented, sorted(workflows))
    without = sorted(n for n, (_, call) in workflows.items() if "gh_automations_ref" not in inputs_of(call))
    paragraph = next((p for p in text.split("\n\n") if p.startswith("These workflows have no `gh_automations_ref`")), "")
    compare("no ref input", sorted(re.findall(r"`([\w-]+\.yml)`", paragraph)), without)


def check_whitelist():
    text = read("docs/license-whitelist.md")
    workflow = read(".github/workflows/license-check.yml")
    assignment = re.search(r"central = \((.*?)\)\n\s*\n", workflow, re.S).group(1)
    pattern = "".join(re.findall(r'r"([^"]*)"', assignment))
    names = sorted(n.replace("[-_]", "-") for n in re.findall(r"\(\?i:\^(.+?)\(\[=<>", pattern))
    rows = table(text, ["Package", "Declared license"])
    compare("central whitelist rows", sorted(plain(r[0]) for r in rows), names)
    fenced = re.search(r"## Regex form.*?```\n(.*?)```", text, re.S).group(1)
    compare("central whitelist regex", fenced.replace("\n", ""), pattern)
    spdx = re.search(r"PERMISSIVE_SPDX = \{(.*?)\}", workflow, re.S).group(1)
    paragraph = text.split("The permissive identifiers are:")[1].split("\n\n")[0]
    compare("SPDX identifiers", sorted(i.upper() for i in re.findall(r"`([^`]+)`", paragraph)),
            sorted(re.findall(r'"([^"]+)"', spdx)))


def constant(path, name):
    for node in ast.parse(read(path)).body:
        target = node.target if isinstance(node, ast.AnnAssign) else (
            node.targets[0] if isinstance(node, ast.Assign) else None)
        if getattr(target, "id", None) == name:
            return ast.literal_eval(node.value)
    raise SystemExit(f"{path}: no constant {name}")


def check_bumps():
    text = read("docs/workflow-reference.md")
    for header, name in ((["Label", "Predicted bump"], "_LABEL_BUMP"),
                         (["Title prefix", "Predicted bump"], "CONVENTIONAL_PREFIXES")):
        documented = {}
        for row in table(text, header):
            for key in re.findall(r"`([^`]+)`", row[0]):
                documented[key] = None if row[1] == "alpha" else row[1]
        compare(name, documented, constant("scripts/check_release.py", name))
    workflow = read(".github/workflows/publish-alpha.yml")
    actual = {}
    for condition, part in re.findall(r'(?:if|elif) (\[ "\$label".*?); then\n\s+(\w+)=1', workflow):
        for label in re.findall(r'== "([\w ]+)"', condition):
            actual[label] = {"MAJOR": "major", "MINOR": "minor", "BUILD": "build"}[part]
    documented = {}
    for row in table(read("docs/release-flow.md"), ["Pull request label", "Bump"]):
        for label in re.findall(r"`([^`]+)`", row[0]):
            documented[label] = row[1]
    compare("publish-alpha labels", documented, actual)


def check_docs_only():
    source = read("scripts/docs_only.py")
    group = re.search(r'DOCS_FILE = re\.compile\(r"docs/\.\+\\\.\(([^)]*)\)"', source).group(1)
    actual = set()
    for ext in group.split("|"):
        actual |= {"jpg", "jpeg"} if ext == "jpe?g" else {ext}
    line = next(l for l in read("docs/maintenance.md").splitlines() if l.startswith("- In `docs/`"))
    compare("docs-only extensions", set(re.findall(r"`\.(\w+)`", line)), actual)


def check_callers():
    with open(DOCS / "img/callers.csv", newline="") as handle:
        actual = [(r["workflow"], r["caller_repos"]) for r in csv.DictReader(handle)]
    rows = table(read("docs/repos.md"), ["Workflow", "Caller repositories"])
    compare("caller counts", [(plain(r[0]), r[1]) for r in rows], actual)
    top = {"publish-stable.yml", "release-preview.yml", "publish-alpha.yml", "build-tests.yml"}
    ranked = sorted(actual, key=lambda r: -int(r[1]))[:len(top)]
    compare("caller figure text: leaders", sorted(top), sorted(name for name, _ in ranked))
    bounds = (ranked[-1][1], ranked[0][1])
    for page in ("index.md", "repos.md"):
        stated = re.search(r"with (\d+) to (\d+) repositories", read(f"docs/{page}"))
        compare(f"caller figure text: {page}", stated.groups() if stated else None, bounds)


def check_scripts():
    actual = sorted(p.name for p in (ROOT / "scripts").iterdir() if p.is_file())
    rows = table(read("docs/workflow-reference.md"), ["Script", "What it does"])
    compare("scripts", sorted(plain(r[0]) for r in rows), actual)


if __name__ == "__main__":
    found = reusable()
    check_reference(found)
    check_section_ids(found)
    check_examples_yaml(found)
    check_catalog(found)
    check_whitelist()
    check_bumps()
    check_docs_only()
    check_callers()
    check_scripts()
    print(f"{len(found)} reusable workflows read")
    for what, number in counts.items():
        print(f"compared {number}: {what}")
    for problem in problems:
        print(f"DIFF {problem}")
    print(f"{sum(counts.values())} comparisons, {len(problems)} differences")
    sys.exit(1 if problems else 0)
