# CFRA · CFL-достижимость на GPU

CFRA вычисляет пары вершин, связанные путями из контекстно-свободного языка. CUDA-реализация на cuBool сравнивается с FastMatrix на одинаковых задачах FLPQ.

[Отчёт CPU и GPU от 23 декабря](reports/cfpq-flpq-2026-12-23.pdf) · [Данные отчёта](experiments/2026-12-11-cfra-architecture/flpq-20261223.md) · [Последний эксперимент на 40 графах](experiments/2026-12-11-cfra-architecture/fill-rows.md) · [Методика](experiments/2026-12-11-cfra-architecture/gpu-solver-timing.md) · [Архивная CUDA-сборка](https://github.com/alken1t15/cfpq-gpu-research/releases/tag/cfra-cuda124-f7b618ad)

cuBool пропускает повторный поиск в разности для полностью сохранённых и удалённых строк. В сравнении с [предыдущей версией](experiments/2026-12-11-cfra-architecture/two-slots.md) на исходных грамматиках FLPQ сумма средних времён решателя за десять пар уменьшилась с 62,14 до 61,70 с (−0,70%). [Совместный эффект предыдущих оптимизаций памяти](experiments/2026-12-11-cfra-architecture/overnight.md).

Для текущей версии выполните `bash scripts/build-gpu.sh` из корня проекта. Исполняемый файл находится в `src/cfra/build-gpu-solver-timing/cfra`. В этом же дереве сборки лежит соответствующая библиотека cuBool.

## Замеры решателя через CFG_bench

CPU использует `CFL_adv -efbl`, GPU — адаптер `CFRA_gpu`. Для обоих можно передать один CSV с одинаковыми графами, грамматиками и эталонными числами пар. GPU-адаптер использует `SolverTime` из CFRA и проверяет результат через CFG_bench.

```bash
CFRA_BIN=/путь/к/cfra ./build/cfg_bench -t -a CFRA_gpu -c tests/data/configs/all.csv
```

Команда выполняется из каталога CFG_bench после применения патча и сборки. [Установка адаптера и границы таймера](experiments/2026-12-11-cfra-architecture/gpu-solver-timing.md)

## Воспроизведение прежней серии

Нужны Linux x86_64, Python 3, curl, видеокарта NVIDIA и драйвер с поддержкой CUDA 12.4. Для CPU-сборки также нужны Git, CMake 3.23 или новее, GCC с OpenMP и Make. Команды выполняются из корня проекта.

```bash
python3 scripts/run-flpq.py all --out data/run-01
```

`all` скачивает CUDA-сборку и архивы FLPQ 6.0.0 с проверкой SHA256, при необходимости собирает FastMatrix с зависимостями, запускает тесты и выполняет по пять замеров CPU и GPU. Полная серия скачивает крупные графы и может занять больше часа.

- Добавьте `--graph atom` к `all` для быстрой проверки на одном графе. Команда `test` запускает только GPU-проверки, `list` показывает список задач.
- Используйте `benchmark` для замеров без предварительных тестов. Добавьте `--resume` с тем же каталогом и параметрами, чтобы продолжить серию.
- Для отдельной сборки FastMatrix используйте `build-cpu`. Свой FastMatrix можно указать через `--cfg /путь/к/CFG_bench --lib /путь/к/библиотекам`. Флаг `--stock-cpu` требует совпадения бинарника и библиотек с исходной серией.

Медианы полного времени запуска и статусы записываются в `summary.csv`, отдельные замеры — в `results.jsonl`. Для PDF этой серии запустите `python3 scripts/run-flpq.py report --run-dir data/run-01`. Без `--run-dir` команда пересобирает [архивный отчёт](reports/cfpq-flpq-table-five-runs.pdf). Для PDF нужны ReportLab и Arial или Liberation Sans.

Исходники GPU — [src/cfra](src/cfra). Сборка из исходников — `bash scripts/build-gpu.sh` при установленных CUDA Toolkit 12.4, CMake и компиляторах, указанных в скрипте.
