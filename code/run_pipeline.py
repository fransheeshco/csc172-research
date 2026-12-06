from __future__ import annotations

import subprocess
import sys
from pathlib import Path


CODE_DIR = Path(__file__).resolve().parent


def main() -> None:
    stages = [
        "audit_data.py",
        "build_profiles.py",
        "cluster_profiles.py",
        "validate_clusters.py",
        "visualize_results.py",
    ]
    for stage in stages:
        command = [sys.executable, str(CODE_DIR / stage)]
        print(f"\n==> {' '.join(command)}", flush=True)
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
