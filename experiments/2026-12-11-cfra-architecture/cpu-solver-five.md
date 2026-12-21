# Повтор CPU по внутреннему таймеру CFG_bench

21 декабря 2026 года. Повторены 40 задач из [предыдущей серии](five-runs.md) после [диагностики расхождения с работами Муравьёва и Комбаева](cpu-reference-audit.md). Штатная CPU-сборка ce2a4ca, GraphBLAS и LAGraph прежние, SHA256 сверены до и после. На GPU новых измерений нет.

## Методика

Одинаковые архивы, графы, размеры и эталонные количества. На восьми Java points-to и двух C alias задачах применены соответствующие переписанные грамматики из CFG_bench. Остальные грамматики прежние. Установлено OMP_NUM_THREADS=4, выбранное по контрольной серии. FastMatrix CFL_adv -t -efbl, 6400 МиБ RLIMIT_AS, 300 с на процесс. Для каждой задачи пять независимых запусков, без дополнительного прогрева, как отдельные процессы. Основная метрика — среднее арифметическое пяти внутренних времён adapter.run(), полученных из stdout CFG_bench. Внешнее время сохранено в журнале. На GPU прежние медианы полного процесса, поэтому пока нельзя вычислять корректное отношение CPU/GPU по промежуточной таблице.

## Результаты

Все 200 процессов завершились с эталонным числом пар, в том числе на apache и jackson. У taxonomy число пар совпало с CSV, известное расхождение архивной матрицы описано в прежнем протоколе. Сверены SHA256 stdout/stderr всех запусков. На всех 40 задачах совпали хеши графов и исходных грамматик с предыдущей серией. Для десяти переписанных грамматик подтверждены точные пары. Восемь проверены в CPU-аудите и совпали хеши графов и преобразованных грамматик, две оставшиеся (avrora и luindex) сверены отдельно с сохранёнными эталонными GPU-выгрузками.

| Граф | Среднее CPU, с |
|---|---:|
| apache | 19,011 |
| arch | 4,218 |
| tradebeans | 3,677 |
| tradesoap | 3,794 |
| jython | 0,583 |
| gson | 0,107 |
| jackson | 4,949 |
| junit5 | 0,363 |
| taxonomy | 0,672 |

[Журнал](cpu-solver-five.jsonl) · [Манифест](cpu-solver-five-builds.json) · [Дополнительная сверка координат](cpu-solver-five-exact-extra.jsonl).

## Воспроизведение

Из корня проекта в Linux, при наличии исходной CPU-сборки и архивов FLPQ. Каталог вывода должен быть новым.

```bash
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
python3 -u experiments/2026-12-11-cfra-architecture/run-cpu-solver-five.py
flock -u 9
bash experiments/2026-12-11-cfra-architecture/check-cpu-solver-extra.sh
```

Скопировать manifest.json как cpu-solver-five-builds.json, results.jsonl как cpu-solver-five.jsonl и exact-extra.jsonl как cpu-solver-five-exact-extra.jsonl из data/flpq-all/cpu-solver-five-20261221 в каталог протокола. Выполнить `python -X utf8 experiments/2026-12-11-cfra-architecture/make-cpu-solver-report.py`. PDF проверен визуально и по всем 40 строкам. SHA256 0c8284a5c32ac2470aa0b7345ce07483a137851abf4c90dbff3283ec302761a2. [Промежуточный отчёт](../../reports/cfpq-flpq-table-cpu-solver.pdf).

Следующий шаг — согласовать границы внутреннего таймера CFRA с CPU, проверить переписанные грамматики на GPU и измерить пять запусков на каждой задаче.
