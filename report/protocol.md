# ЛР 13. Протокол сбора и проверки программы

Фактический протокол и ручная разметка хранятся в [`data/responses.csv`](../data/responses.csv) (50 наблюдений), разбор каждого фактического утверждения — в [`data/claims.csv`](../data/claims.csv). Проверенные факты о компании — в [`data/facts.csv`](../data/facts.csv), вопросы — в [`data/queries.csv`](../data/queries.csv).

Полные инструкции по воспроизведению расчёта и правилам разметки приведены в корневом [`README.md`](../README.md), полный аналитический отчёт — в `report.pdf` и `report.md` этой папки.

## Проверка в VS Code

Из корня папки проекта выполните:

```powershell
python -m pip install -r requirements.txt
python main.py --check
python main.py
```

Команда `python main.py --check` выполняет 5 тестов `tests/test_geo.py` и проверки заполненного протокола без обращений к внешним моделям; результат записывается в `LLM13_check.txt`. Команда `python main.py` рассчитывает `results/summary.csv` и сохраняет диаграммы в `results/charts/`.

![Проверка кода расчёта в VS Code](../results/screenshots/code.jpg)

![Результат проверки python main.py --check](../results/screenshots/check.jpg)
