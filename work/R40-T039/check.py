#!/usr/bin/env python3
"""R40-T039 check: run the lab's tests in a fresh process and prove they bite.

1. Runs exactly:  python3 -m unittest discover -s 05-advanced-prompts/applied-labs/r40-t039 -p "test_*.py"
   and asserts a non-zero test count and a zero exit status.
2. Copies the lab to a temp dir, applies one deliberate wrong change
   (validated renderer stops rejecting unknown keys) and asserts the same test command now FAILS.
3. Saves the fixture, expected vs actual CLI output and tool versions to
   work/R40-T039/results.txt.

Exits non-zero if any of these assertions fail.
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
LAB = "05-advanced-prompts/applied-labs/r40-t039"
RESULTS = pathlib.Path(__file__).resolve().parent / "results.txt"
MUTATION = ('    if unknown:\n        raise TemplateError("unknown field(s): " + ", ".join(unknown))', '    if False:\n        raise TemplateError("unknown field(s): " + ", ".join(unknown))')
EXPECTED_CLI = 'template: You are a tutor. Explain {topic} to {name} in two sentences.\ncase                     | A naive_replace | B format_map | C validated\nnormal                   | ok              | ok           | ok\nmissing topic            | WRONG           | ok           | ok\nunknown key              | WRONG           | WRONG        | ok\nbraces naming a field    | WRONG           | ok           | ok\nbraces naming no field   | ok              | ok           | ok\nA naive_replace: correct=2/5 rejected=0 silent_wrong=3\nB format_map: correct=4/5 rejected=1 silent_wrong=1\nC validated: correct=5/5 rejected=2 silent_wrong=0'


def run_tests(lab_dir, cwd):
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s",
                        str(lab_dir), "-p", "test_*.py"], cwd=cwd,
                       capture_output=True, text=True, timeout=120)
    m = re.search(r"Ran (\d+) tests?", p.stderr)
    return p.returncode, int(m.group(1)) if m else 0, p.stderr


def main():
    log = []
    code, count, err = run_tests(LAB, ROOT)
    log.append(f"== unittest (real code) ==\nexit={code} tests={count}\n" + err.strip().splitlines()[-1])
    assert count > 0, "no tests were discovered"
    assert code == 0, "tests failed:\n" + err

    cli = subprocess.run([sys.executable, str(ROOT / LAB / "example.py")],
                         capture_output=True, text=True, check=True).stdout.strip()
    log.append("== expected CLI output ==\n" + EXPECTED_CLI)
    log.append("== actual CLI output ==\n" + cli)
    assert cli == EXPECTED_CLI, "CLI output differs from the documented output"

    with tempfile.TemporaryDirectory() as tmp:
        mut_lab = pathlib.Path(tmp) / "lab"
        shutil.copytree(ROOT / LAB, mut_lab, ignore=shutil.ignore_patterns("__pycache__"))
        src = (mut_lab / "example.py").read_text()
        assert MUTATION[0] in src, "mutation point not found"
        (mut_lab / "example.py").write_text(src.replace(MUTATION[0], MUTATION[1], 1))
        mcode, mcount, merr = run_tests(mut_lab, tmp)
    log.append(f"== unittest (deliberate wrong change: validated renderer stops rejecting unknown keys) ==\n"
               f"exit={mcode} tests={mcount}\n" + merr.strip().splitlines()[-1])
    assert mcode != 0, "tests did not catch the deliberate wrong change"

    log.append(f"== tools ==\nPython {sys.version.split()[0]} (standard library only)")
    RESULTS.write_text("\n\n".join(log) + "\n\nRESULT: PASS\n")
    print("R40-T039: all checks passed")


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, subprocess.CalledProcessError) as e:
        print(f"R40-T039: CHECK FAILED: {e}", file=sys.stderr)
        sys.exit(1)
