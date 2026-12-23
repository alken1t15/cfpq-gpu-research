# CFRA · Сравнение CPU и GPU на графах FLPQ

## CPU со всеми оптимизациями и два режима GPU

Чтобы запустить все 40 графов и затем создать PDF, выполните из корня проекта

```bash
python3 scripts/run-flpq.py all --cpu-grammar rewritten --gpu-grammar both --verify-pairs --out data/comparison && python3 scripts/run-flpq.py report --run-dir data/comparison
```

На 10 графах Java points-to и анализа алиасов C процессор использует переписанную грамматику, а GPU запускается и с исходной, и с переписанной. На остальных 30 графах у обоих решателей одна исходная грамматика. Всего запланировано 200 замеров CPU и 250 замеров GPU.

В `data/comparison/comparison.pdf` каждая грамматика занимает отдельную строку. Прочерк в столбце CPU означает, что на этой грамматике CPU не запускался.

## О проекте

CFRA с CUDA и cuBool вычисляет пары вершин, между которыми есть путь из заданного контекстно-свободного языка. Для сравнения с FastMatrix обе реализации запускаются через [CFG_bench](https://github.com/homka122/CFG_bench/tree/ce2a4ca34fe3ed37ec0ba7037ebf251e5e84667a) на одном графе и одной грамматике.

[Отчёт на 40 графах](reports/cfpq-flpq-2026-12-23.pdf) · [Условия отчёта](experiments/2026-12-11-cfra-architecture/flpq-20261223.md) · [CUDA-сборка](https://github.com/alken1t15/cfpq-gpu-research/releases/tag/cfra-cuda124-solver-20261223) · [Адаптер](scripts/cfg-bench-cfra-gpu.patch) · [Исходники CFRA и cuBool](src/cfra)

## Быстрый старт

Нужны Linux x86_64, Python 3.10+, Git, curl, Make, GCC с OpenMP, G++ и CMake 3.23+. Для готовой CUDA-сборки нужен совместимый с CUDA 12.4 драйвер NVIDIA. Проверено на RTX 3060 Laptop.

```bash
git clone https://github.com/alken1t15/cfpq-gpu-research.git
cd cfpq-gpu-research
python3 scripts/run-flpq.py all --graph atom --verify-pairs --out data/check
```

Команда собирает CFG_bench с обоими адаптерами, скачивает CUDA-сборку и выбранный граф с проверкой SHA256, запускает тесты и делает по пять замеров. На `atom` ожидается шесть пар. Флаг `--verify-pairs` дополнительно проверяет координаты вне замеров.

## Выбор грамматики

```bash
python3 scripts/run-flpq.py benchmark --graph luindex --gpu-grammar original  --out data/original
python3 scripts/run-flpq.py benchmark --graph luindex --gpu-grammar rewritten --out data/rewritten
python3 scripts/run-flpq.py all --gpu-grammar both --verify-pairs --out data/full
```

| Режим | Какие задачи запускаются |
|---|---|
| `original` | Исходные грамматики FLPQ 6.0.0 |
| `rewritten` | Переписанные грамматики CFG_bench для Java points-to и анализа алиасов C. Для остальных задач сохраняются исходные |
| `both` по умолчанию | Оба варианта там, где они различаются. На 40 графах это 50 задач, по 5 запусков CPU и GPU на каждую |

По умолчанию CPU повторяет выбор GPU. В опубликованном PDF от 23 декабря у 10 графов грамматики CPU и GPU различаются.

- `list` показывает задачи без загрузки. Укажите `--graph` несколько раз для выбора графов. Без него запускается весь набор.
- `--backend gpu` или `--backend cpu` запускает один решатель. При отдельном запуске CPU по умолчанию используются переписанные грамматики там, где они есть.
- `benchmark` пропускает предварительные тесты и требует собранный CFG_bench. Для продолжения прерванной серии добавьте `--resume` к исходной команде.

## Как читать результаты

Главная метрика — **среднее арифметическое пяти времён решателя** в секундах. FastMatrix запускается с `CFL_adv -t -efbl`, измеряется `adapter.run()`. Адаптер `CFRA_gpu` берёт `SolverTime` из CFRA incremental с синхронизацией CUDA. Чтение файлов и подготовка входных матриц исключены. Порядок запусков чередуется.

В `summary.csv` записаны средние, выборочные стандартные отклонения и статусы. Если хотя бы один повтор не прошёл, среднее для этого решателя остаётся пустым. В `results.jsonl` есть каждый повтор и отдельное полное время процесса, в `manifest.json` — параметры и контрольные суммы.

```bash
python3 scripts/run-flpq.py report --run-dir data/full
```

Команда создаёт `data/full/comparison.pdf`. Для PDF нужны ReportLab и шрифт DejaVu Sans или Liberation Sans.

[Установка, таймеры и проверка ответов](docs/RUN_FLPQ.md) · [Методика Муравьёва и Комбаева](experiments/2026-12-11-cfra-architecture/cpu-reference-audit.md) · [Последний эксперимент cuBool](experiments/2026-12-11-cfra-architecture/fill-rows.md)
