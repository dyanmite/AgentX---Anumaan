"""Reproduce every number in the submission.

    python run_all.py

1. parser tests (tests/test_nlu.py) and agent tests (tests/test_agent.py)
2. the official evaluate.py on dev.jsonl        -> outputs/dev_results.jsonl, outputs/dev_report.txt
3. the same scorer on two unseen-wording sets    -> outputs/stress*_results.jsonl, outputs/stress*_report.txt
Standard library only.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "starter_kit" / "ps1-anticipatory-commerce"
OUT = ROOT / "outputs"
# relative on purpose: evaluate.py splits --agent on ":" (path:ClassName), which breaks "C:\..." paths
AGENT = Path("..") / ".." / "anumaan" / "agent.py"


def run(cmd, cwd, report=None):
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    text = res.stdout + res.stderr
    if report:
        report.write_text(text, encoding="utf-8")
    print(text)
    if res.returncode:
        sys.exit(res.returncode)


def main():
    OUT.mkdir(exist_ok=True)
    run([sys.executable, str(ROOT / "tests" / "test_nlu.py")], ROOT)
    run([sys.executable, str(ROOT / "tests" / "test_agent.py")], ROOT)
    run([sys.executable, "evaluate.py", "--agent", str(AGENT), "--log", str(Path("..") / ".." / "outputs" / "dev_results.jsonl")], KIT,
        OUT / "dev_report.txt")
    for name in ("stress", "stress2"):
        data = ROOT / "analysis" / f"{name}.jsonl"
        if data.exists():
            run([sys.executable, "evaluate.py", "--agent", str(AGENT), "--data", str(Path("..") / ".." / "analysis" / f"{name}.jsonl"),
                 "--log", str(Path("..") / ".." / "outputs" / f"{name}_results.jsonl")], KIT, OUT / f"{name}_report.txt")


if __name__ == "__main__":
    main()
