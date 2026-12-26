"""Проверка тестов и сохранённых результатов без вызовов внешних API."""
import csv
import os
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
        raise ValueError("Проверьте 20 идентификаторов запросов")
    if any("[" in r["question"] or "]" in r["question"] for r in queries):
        raise ValueError("В запросах остались шаблонные скобки [Компания]/[Город]/[Услуга]")
    intents = {}
    for r in queries:
        intents[r["intent"]] = intents.get(r["intent"], 0) + 1
    print("Запросов:", len(ids), "| категории:", intents)
    if sorted(intents.values()) != [4, 4, 4, 4, 4]:
        raise ValueError("Должно быть ровно по 4 запроса каждой из 5 категорий")

    facts = [r for r in rows("data/facts.csv") if r.get("claim", "").strip()]
    if len(facts) < 10 or any(not r["source_url"].strip() or not r["date"].strip() for r in facts):
        raise ValueError("Нужно минимум 10 заполненных фактов с URL и датой проверки")
    print(f"Проверяемых фактов о компании: {len(facts)} (все с URL и датой доступа)")

    print("Повторы (run=2):", *sorted(i for i in ids if i.endswith("01")))
    print("План наблюдений:", 2 * (len(ids) + 5))

    resp_path = ROOT / "data/responses.csv"
    if resp_path.exists():
        resp = rows("data/responses.csv")
        filled = [r for r in resp if r.get("status", "").strip()]
        ok = [r for r in filled if r["status"] == "ok"]
        err = [r for r in filled if r["status"] != "ok"]
        print(f"Протокол responses.csv: строк в плане {len(resp)}, выполнено попыток {len(filled)}, из них ok={len(ok)}, ошибок/недоступно={len(err)}")
        if len(filled) >= 50:
            missing = [r for r in ok if r["brand_mentioned"] not in ("0", "1") or r["brand_cited"] not in ("0", "1")]
            if missing:
                raise ValueError(f"Есть неразмеченные ok-ответы (brand_mentioned/brand_cited): {len(missing)}")
            for r in ok:
                for k in ("claims_true", "claims_false", "claims_unknown"):
                    if not r.get(k, "").isdigit():
                        raise ValueError(f"Не число {k} в строке {r['query_id']} {r['system']} {r['run']}")
            mentioned = sum(int(r["brand_mentioned"]) for r in ok)
            cited = sum(int(r["brand_cited"]) for r in ok)
            print(f"Разметка заполнена: упоминаний {mentioned}/{len(ok)}, ссылок на официальный домен {cited}/{len(ok)}")
            claims_path = ROOT / "data/claims.csv"
            if claims_path.exists():
                claims = rows("data/claims.csv")
                claims = [c for c in claims if c.get("query_id")]
                per_key = {}
                for c in claims:
                    k = (c["query_id"], c["system"], c["run"])
                    v = per_key.setdefault(k, {"true": 0, "false": 0, "unknown": 0})
                    if c["verdict"] in v:
                        v[c["verdict"]] += 1
                    else:
                        raise ValueError(f"Неверный verdict в claims.csv: {c['verdict']}")
                for r in ok:
                    k = (r["query_id"], r["system"], r["run"])
                    got = per_key.get(k, {"true": 0, "false": 0, "unknown": 0})
                    exp = {kk: int(r["claims_" + kk]) for kk in got}
                    if got != exp:
                        raise ValueError(f"Суммы фактов не сходятся с claims.csv для {k}: {exp} != {got}")
                print(f"Сверка с data/claims.csv: {len(claims)} проверенных утверждений, все суммы совпадают")
    else:
        print("Файл data/responses.csv ещё не сформирован — этап подготовки стенда завершён, сбор не выполнен.")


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
