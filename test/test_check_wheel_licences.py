"""scripts/check_wheel_licences.py: each rule fails on a small wheel that breaks it, and passes on one that keeps it."""
import importlib.util
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_wheel_licences.py"
spec = importlib.util.spec_from_file_location("check_wheel_licences", SCRIPT)
cwl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cwl)

APACHE = "Apache License\nVersion 2.0, January 2004\n"
CC_BY_SA = "Licence: Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0).\n"
GPL_NONCOMMERCIAL = """GNU GENERAL PUBLIC LICENSE
Version 3, 29 June 2007
This alternative is allowed only occasionally and noncommercially.
This alternative is allowed only for noncommercial distribution.
"""
MPL_SECONDARY = """Mozilla Public License Version 2.0
1.12. "Secondary License"
    means either the GNU General Public License, Version 2.0, the GNU
    Lesser General Public License, Version 2.1, the GNU Affero General
    Public License, Version 3.0, or any later versions of those
    licenses.
"""
EPL_SECONDARY = """Eclipse Public License - v 2.0
“Secondary License” means either the GNU General Public License, Version 2.0, or any later versions of that license, including any exceptions or additional permissions as identified by the initial Contributor.
"""
BIG = "x" * (cwl.LARGE + 1)


def make_wheel(tmp_path, files, expression="Apache-2.0", license_files=("LICENSE",)):
    meta = "Metadata-Version: 2.4\nName: pkg\nVersion: 1.0\n"
    if expression:
        meta += f"License-Expression: {expression}\n"
    meta += "".join(f"License-File: {f}\n" for f in license_files)
    path = tmp_path / "pkg-1.0-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pkg-1.0.dist-info/METADATA", meta)
        z.writestr("pkg-1.0.dist-info/licenses/LICENSE", APACHE)
        z.writestr("pkg/__init__.py", "")
        for name, text in files.items():
            z.writestr(name, text)
    return path


def errors(path, allow=None):
    return cwl.check(path, allow or {})[0]


def test_patterns_tell_the_licences_apart():
    assert cwl.licences_named(CC_BY_SA) == {"CC-BY-SA"}
    assert cwl.licences_named("under the CC BY 4.0 licence") == {"CC-BY"}
    assert cwl.licences_named("CC BY-NC 4.0") == {"CC-BY-NC"}
    assert cwl.licences_named("UNICODE LICENSE V3") == {"Unicode-3.0"}
    assert cwl.licences_named("MIT License\n\nPermission is hereby granted, free of charge") == {"MIT"}
    # The CC BY legal code mentions the CC0 dedication; that does not name CC0 1.0.
    assert cwl.licences_named("dedicated to the public domain under the CC0 Public Domain Dedication") == set()
    assert cwl.listed("CC-BY-SA", cwl.expression_ids("Apache-2.0 AND CC-BY-SA-4.0"))
    assert not cwl.listed("CC-BY", cwl.expression_ids("Apache-2.0 AND CC-BY-SA-4.0"))


def test_gpl_wording_does_not_name_cc_by_nc():
    # SPDX GPL-3.0-only uses "noncommercially"; GPL-2.0-only uses
    # "noncommercial distribution". Neither names a Creative Commons licence.
    assert cwl.licences_named(GPL_NONCOMMERCIAL) == {"GPL-family"}
    assert cwl.licences_named("noncommercial use only") == set()
    assert cwl.licences_named("Creative Commons Attribution-NonCommercial 4.0 International") == {"CC-BY-NC"}


def test_secondary_license_definitions_do_not_name_gpl():
    # MPL and EPL name the GNU licences only as optional Secondary Licenses.
    assert cwl.licences_named(MPL_SECONDARY) == {"MPL-2.0"}
    assert cwl.licences_named(EPL_SECONDARY) == set()
    assert cwl.licences_named("GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007") == {"GPL-family"}


def test_a_clean_wheel_passes(tmp_path):
    files = {"pkg/data/wiki/LICENSE": CC_BY_SA, "pkg/data/wiki/words.json": BIG}
    wheel = make_wheel(tmp_path, files, "Apache-2.0 AND CC-BY-SA-4.0", ("LICENSE", "pkg/data/wiki/LICENSE"))
    assert errors(wheel) == []


def test_no_expression_fails(tmp_path):
    assert any("no License-Expression" in e for e in errors(make_wheel(tmp_path, {}, expression=None)))


def test_a_licence_the_expression_does_not_list_fails(tmp_path):
    files = {"pkg/data/wiki/LICENSE": CC_BY_SA, "pkg/data/wiki/words.json": BIG}
    wheel = make_wheel(tmp_path, files, "Apache-2.0", ("LICENSE", "pkg/data/wiki/LICENSE"))
    assert errors(wheel) == ["pkg/data/wiki/LICENSE: names CC-BY-SA, which License-Expression does not list"]


def test_a_licence_file_that_license_file_does_not_list_fails(tmp_path):
    wheel = make_wheel(tmp_path, {"pkg/data/wiki/LICENSE": CC_BY_SA}, "Apache-2.0 AND CC-BY-SA-4.0")
    assert errors(wheel) == ["pkg/data/wiki/LICENSE: the wheel ships it, but License-File does not list it"]


def test_a_src_layout_licence_file_matches_its_dist_info_copy(tmp_path):
    path = "pkg/data/wiki/LICENSE"
    files = {path: CC_BY_SA, f"pkg-1.0.dist-info/licenses/src/{path}": CC_BY_SA}
    wheel = make_wheel(
        tmp_path,
        files,
        "Apache-2.0 AND CC-BY-SA-4.0",
        ("LICENSE", f"src/{path}"),
    )
    assert errors(wheel) == []


def test_code_modules_are_not_licence_files(tmp_path):
    files = {
        "pkg/license.py": "GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\n",
        "pkg/notices.py": "NOTICE: this is a Python module, not a licence file.\n",
        "pkg/copying_utils.py": "COPYING utility functions.\n",
    }
    wheel = make_wheel(tmp_path, files, "Apache-2.0", ("LICENSE",))
    assert errors(wheel) == []


def test_a_file_allow_key_stops_rule_two(tmp_path):
    path = "pkg/data/wiki/LICENSE"
    wheel = make_wheel(tmp_path, {path: CC_BY_SA}, "Apache-2.0 AND CC-BY-SA-4.0")
    assert errors(wheel) == [f"{path}: the wheel ships it, but License-File does not list it"]
    assert errors(wheel, {path: "src layout copy"}) == []


def test_large_data_without_a_licence_file_fails(tmp_path):
    wheel = make_wheel(tmp_path, {"pkg/data/big.tsv": BIG, "pkg/big_module.py": BIG})
    assert len(errors(wheel)) == 1 and errors(wheel)[0].startswith("pkg/data/: 1 data file(s) over 200 kB")


def test_a_licence_file_in_a_parent_folder_covers_large_data(tmp_path):
    files = {"pkg/data/LICENSE": APACHE, "pkg/data/en/big.tsv": BIG}
    assert errors(make_wheel(tmp_path, files, license_files=("LICENSE", "pkg/data/LICENSE"))) == []


def test_the_allow_table_stops_a_rule_and_a_stale_entry_fails(tmp_path):
    files = {"pkg/third/LICENSE-CC-BY-4.0.txt": "CC BY 4.0", "pkg/own/big.tsv": BIG}
    wheel = make_wheel(tmp_path, files, license_files=("LICENSE", "pkg/third/LICENSE-CC-BY-4.0.txt"))
    assert len(errors(wheel)) == 2
    allow = {"pkg/third/LICENSE-CC-BY-4.0.txt": "covers downloaded weights", "pkg/own": "own data"}
    assert errors(wheel, allow) == []
    assert errors(wheel, {**allow, "pkg/gone": "x"}) == ["allow entry 'pkg/gone' matches nothing in the wheel; remove it"]


@pytest.mark.parametrize("argv", [[], ["a.whl", "--build", "."]])
def test_the_cli_wants_one_input(argv):
    with pytest.raises(SystemExit):
        cwl.main(argv)


def test_a_wheel_that_does_not_build_exits_non_zero(tmp_path):
    # The workflow step reads only the exit status: a build failure must not exit 0,
    # so that "warn" mode reports it as a warning and "fail" mode fails the job.
    result = subprocess.run([sys.executable, str(SCRIPT), "--build", str(tmp_path)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "the wheel did not build" in result.stderr


WORKFLOW = SCRIPT.parent.parent / ".github" / "workflows" / "license-check.yml"


def test_the_workflow_job_defaults_to_warn_and_leaves_license_tests_alone():
    workflow = yaml.safe_load(WORKFLOW.read_text())
    assert workflow[True]["workflow_call"]["inputs"]["wheel_licences"]["default"] == "warn"
    job = workflow["jobs"]["wheel_licences"]
    assert job["if"] == "${{ inputs.wheel_licences != 'off' }}"
    assert "needs" not in job
    steps = {step.get("name"): step for step in job["steps"]}
    assert "set +e" in steps["Check the wheel licences"]["run"]
    assert "--build ." in steps["Check the wheel licences"]["run"]
    assert "== 'fail'" in steps["Fail job if the wheel licences do not match the metadata"]["if"]
    assert "!= 'fail'" in steps["Warn about wheel licence mismatches"]["if"]
    assert "wheel_licences" not in str(workflow["jobs"]["license_tests"])
