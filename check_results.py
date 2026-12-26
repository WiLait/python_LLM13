"""Проверка тестов и сохранённых результатов без вызовов внешних API."""
import os
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def results():
    queries = rows("data/queries.csv")
    ids = {r["query_id"] for r in queries}
    if len(ids) != 20 or len(ids) != len(queries):
        raise ValueError("Проверьте 20 идентификаторов")
    print("Запросов:", len(ids))
    print("Повторы:", *sorted(i for i in ids if i.endswith("01")))
    print("План на две системы:", 2 * (len(ids) + 5))
    print("Проверен шаблон. Ответы поисковиков не оценивались.")


def check():
    run = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT, capture_output=True, encoding="utf8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    print(run.stderr.strip())
    run.check_returncode()
    print("\nПроверка по сохранённым файлам")
    results()


def save_report(number):
    import contextlib
    import io
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        print(f"ЛР {number}  |  python main.py --check")
        check()
    print(output.getvalue(), end="")
    (ROOT / f"LLM{number}_check.txt").write_text(output.getvalue(), encoding="utf8")
