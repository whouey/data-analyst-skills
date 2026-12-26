"""Shared helpers for case generators: write answer.yaml with a data hash."""
import hashlib
from pathlib import Path

import yaml


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_answer(case_dir: Path, answer: dict) -> None:
    answer = dict(answer)
    answer["data_sha256"] = sha256(case_dir / "data.csv")
    with open(case_dir / "answer.yaml", "w", encoding="utf-8") as f:
        f.write("# 由 generate.py 依 data.csv 算出，請勿手改。只給評分程式看，不給受測 agent。\n")
        yaml.safe_dump(answer, f, allow_unicode=True, sort_keys=False, width=1000)
