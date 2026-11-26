"""CI check for the demo: replay the recorded model answers and confirm the gate
still reaches the same verdict for every prompt version (no model, no cost)."""
import sys
from pathlib import Path

from evalgate.cli import main

HERE = Path(__file__).parent
EXPECTED = {
    "v1": "PASS",  # control: a prompt compared with itself must pass
    "v2": "FAIL",  # 59% cheaper, but misses every urgent ticket
    "v3": "FAIL",  # fixes order ids and priority, breaks categories, over token budget
    "v4": "FAIL",  # fixes categories, invents ORD-123456 for tickets with no order
    "v5": "FAIL",  # best so far; held on 3 safety tickets with debatable labels
}

failed = False
for version, want in EXPECTED.items():
    code = main(["gate", str(HERE / "evalgate.yaml"), "--baseline", "prompts/v1.txt",
                 "--candidate", f"prompts/{version}.txt", "--replay",
                 "--calibration", str(HERE / "runs" / "calibration.json"),
                 "--out-dir", str(HERE.parents[1] / "runs" / "ci" / version)])
    got = "FAIL" if code else "PASS"
    print(f"{version}: expected {want}, got {got}", file=sys.stderr)
    failed |= got != want
sys.exit(1 if failed else 0)
