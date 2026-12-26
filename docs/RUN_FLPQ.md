# Запуск FLPQ через CFG_bench

[Быстрый старт](../README.md) · [Скрипт](../scripts/run-flpq.py) · [Патч](../scripts/cfg-bench-cfra-gpu.patch) · [Проверка методики](../experiments/2026-12-11-cfra-architecture/cpu-reference-audit.md)

## Установка

Все команды выполняются из корня репозитория в Linux x86_64. Установите Python 3.10+, Git, curl, Make, GCC с OpenMP, G++ с C++20 и CMake 3.23 или новее. Если системный CMake старее, передайте путь через `--cmake`. Для установки CMake и ReportLab в локальном окружении Python можно использовать следующие команды.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'cmake>=3.23,<4' reportlab
python scripts/run-flpq.py all --graph atom --verify-pairs --out data/check
python scripts/run-flpq.py report --run-dir data/check
```

Команда `all` устанавливает зависимости в `$XDG_CACHE_HOME/cfpq-gpu-research/fastmatrix` или `~/.cache/cfpq-gpu-research/fastmatrix`. Чтобы вынести сборку на другой диск, задайте `XDG_CACHE_HOME` до первого запуска и сохраняйте его при следующих запусках. Архивы FLPQ и CUDA хранятся в `data/flpq-all`, распакованные входы и выгрузки координат временно размещаются в каталоге серии. Выберите диск с запасом места. На крупных графах распакованные файлы могут занимать несколько гигабайт.

Закреплены [GraphBLAS](https://github.com/DrTimothyAldenDavis/GraphBLAS/tree/afbe9aaefe5df7632ca82b478d65d0f6c1e14db0), [LAGraph](https://github.com/SparseLinearAlgebra/LAGraph/tree/0242764eb854986dc8ea0228020f0df62e498bd7) и [CFG_bench](https://github.com/homka122/CFG_bench/tree/ce2a4ca34fe3ed37ec0ba7037ebf251e5e84667a). Скрипт применяет патч в отдельной копии CFG_bench. Единый исполняемый файл поддерживает оба адаптера, поэтому его зависимости нужны и в режиме `--backend gpu`. Для CPU без CUDA укажите `--backend cpu`.

## Команды

```bash
python3 scripts/run-flpq.py list --graph atom --graph luindex
python3 scripts/run-flpq.py prepare --graph atom --graph luindex
python3 scripts/run-flpq.py build-cpu --jobs 2
python3 scripts/run-flpq.py test --out data/tests
python3 scripts/run-flpq.py benchmark --graph luindex --gpu-grammar both --verify-pairs --out data/java
python3 scripts/run-flpq.py report --run-dir data/java
```

`test` проверяет `configs/for_test.csv` и 15 задач `tests/data/configs/all.csv` из CFG_bench. Отдельно можно выполнить `python3 scripts/test_flpq.py` без скачиваний и GPU. Дополнительные микротесты CFRA находятся в [check-edge-cases.py](../scripts/check-edge-cases.py).

Варианты для всего набора после установки зависимостей приведены ниже. Эти команды запускают длительные серии. Чтобы ограничить каждую одним графом, добавьте `--graph имя`.

```bash
python3 scripts/run-flpq.py benchmark --backend cpu --cpu-grammar rewritten --out data/cpu
python3 scripts/run-flpq.py benchmark --backend gpu --gpu-grammar original --out data/gpu-original
python3 scripts/run-flpq.py benchmark --backend gpu --gpu-grammar rewritten --out data/gpu-rewritten
python3 scripts/run-flpq.py benchmark --cpu-grammar match --gpu-grammar both --verify-pairs --out data/matched
```

Для продолжения добавьте `--resume` к той же команде. Сверяются параметры, оборудование, SHA256 программ и входов, а также журналы завершённых повторов. Прерванный процесс запускается заново, его неполные файлы переносятся в `interrupted`. Зафиксированные ошибки остаются в серии. Для повторной оценки с другим лимитом или после сбоя используйте новый каталог.

## Грамматики и проверка

[Набор задач](../experiments/2026-12-11-cfra-architecture/five-runs-cases.csv) фиксирует граф, грамматику и число пар. Хеши графов и исходных грамматик взяты из [CPU-серии](../experiments/2026-12-11-cfra-architecture/cpu-solver-five.jsonl). Хеши готовых вариантов Муравьёва проверены в [архивах FLPQ](../experiments/2026-12-26-cfg/inventory.csv). Для воспроизведения старых замеров с файлами CFG_bench укажите `--grammar-source cfg`. Изменения общего реестра FLPQ не меняют этот набор.

| Исходная грамматика | Готовая грамматика FLPQ | Графов |
|---|---|---:|
| `java_points_to.cnf` | `java_points_to_muravev2024.cnf` | 8 |
| `c_alias.cnf` | `c_alias_muravev2024.cnf` | 2 |

Выбор зависит от грамматики. Для остальных 30 графов существует одна задача. Если запрошенный файл переписанной грамматики отсутствует или изменён, скрипт останавливает серию. Указание `original` меняет только входную грамматику. Инкрементальная схема и внутренние оптимизации CFRA и cuBool сохраняются.

Оба решателя читают один CSV на сочетание графа и грамматики. Подготовка сохраняет обратные метки, четвёртое поле индекса и размер графа, включая последнюю изолированную вершину. Адаптеры решают задачу для всех пар. При ручном запуске из корня собранного CFG_bench задайте пути к библиотекам и CFRA.

```bash
export OMP_NUM_THREADS=4
export LD_LIBRARY_PATH=/path/to/fastmatrix/local/lib
export CFRA_BIN=/path/to/cuda-build/cfra
./build/cfg_bench -t -a CFL_adv -efbl -c configs/for_test.csv
./build/cfg_bench -t -a CFRA_gpu --gpu-options all,middle -c configs/for_test.csv
```

Каждый повтор требует код возврата 0, ровно один результат со статусом `[OK]` и эталонное число пар. `--verify-pairs` добавляет отдельные запуски `pairs_extractor` и диагностической CFRA через GPU-адаптер после пяти повторов. Отсортированные координаты с нулевой нумерацией кодируются двумя 32-битными беззнаковыми числами в порядке little-endian. SHA256 сравнивается с [контрольными выгрузками](../experiments/2026-12-11-cfra-architecture/fill-rows-exact.jsonl). Это проверка по сохранённым координатам. Для `taxonomy` исходная матрица эталона в архиве пуста, число пар взято из FLPQ CSV.

## Что входит во время

| Решатель | Измеряемый участок |
|---|---|
| CPU · FastMatrix | CFG_bench измеряет `adapter.run()` после `prepare` и `init_outputs`. Инкрементальный алгоритм встроен в `CFL_adv`. Флаги `-efbl` включают четыре оптимизации, переписывание выбирается отдельно файлом CNF |
| GPU · CFRA | [SolverTime](../src/cfra/src/incremental_algo/incremental_algo.cpp) складывает планирование правил и выполнение до неподвижной точки. CUDA синхронизируется перед планированием, после построения входных матриц и в конце вычислений. Время операций и ожиданий внутри решателя учитывается |

[GPU-адаптер](../scripts/cfg-bench-cfra-gpu.patch) запускает `cfra --algo incremental --solver-time --cfg-bench-input` и читает `SolverTime` и `#SEdges`. Параметры FastMatrix ему не передаются. Чтение файлов, проверка и отдельный экспорт координат исключены из времени обоих решателей. Подробные границы двух интервалов приведены в [протоколе таймера](../experiments/2026-12-11-cfra-architecture/gpu-solver-timing.md).

В каждом варианте пять независимых процессов, без дополнительного прогрева на графе. Порядок решателей и двух грамматик меняется между повторами. По умолчанию заданы `--threads 4` для OpenMP, `--timeout 300` секунд на процесс и `--cpu-as-mib 6400` для адресного пространства CPU. GPU использует доступную видеопамять. Методика использует среднее пяти измерений из ВКР и внутренний таймер CFG_bench. Оборудование, версии библиотек и детали прогрева в опубликованных работах могут отличаться.

- `manifest.json` фиксирует конфигурацию, оборудование, входы, SHA256 программ и библиотек.
- `results.jsonl` содержит все повторы. Основная метрика — `solver_seconds`. Полное время `wall_seconds` хранится отдельно для диагностики.
- `summary.csv` даёт среднее и выборочное стандартное отклонение для каждой грамматики. `counts_only` означает проверку количества, `exact` — проверку координат. Статус `not_requested` означает, что решатель на этой грамматике не запускался.
- Тайм-аут, ошибка памяти, неверный ответ или сбой проверки оставляют соответствующее среднее пустым. Скрипт сохраняет сводку и завершается с ненулевым кодом. В PDF такие результаты обозначены словом «сбой». Причину ищите в CSV и файлах `stdout`, `stderr` соответствующего запуска.

## Своя сборка

Вместо скачивания [релиза](../scripts/cuda-release.json) можно собрать CFRA из этого дерева. Для [скрипта сборки](../scripts/build-gpu.sh) нужны CUDA Toolkit 12.4, GCC/G++ 13, G++ 11 для NVCC и CMake с генератором Unix Makefiles. По умолчанию выбрана архитектура 86. Для экспорта нужен второй шаг.

```bash
export CFRA_BUILD_DIR="$PWD/build/cuda-local"
bash scripts/build-gpu.sh
python3 scripts/build-cfra-pairs.py "$CFRA_BUILD_DIR"
python3 scripts/run-flpq.py all --graph atom --gpu-build "$CFRA_BUILD_DIR" --verify-pairs --out data/local
```

### Общее произведение на GPU

После сборки из исходников сравнить FastMatrix и CFRA с дополнительной оптимизацией `middle` можно командой

```bash
python3 scripts/run-flpq.py all --gpu-build "$CFRA_BUILD_DIR" --gpu-options all,middle --cpu-grammar rewritten --gpu-grammar both --verify-pairs --pdf --out data/comparison-middle
```

Для контрольного запуска укажите `--gpu-options all` и другую выходную папку. Флаг `middle` меняет порядок вычислений для подходящих семейств рекурсивных правил внутри CFRA. Файл грамматики выбирается независимо через `--gpu-grammar`. [Результаты и условия применения](../experiments/2026-12-26-shared-middle/README.md).

Без `--gpu-build` скрипт запускает `all,middle`. При наличии локальной сборки `build/middle053` он сверяет три SHA256 с [манифестом эксперимента](../experiments/2026-12-26-shared-middle/java/manifest.json) и останавливается при несовпадении. В остальных случаях скачивает [релиз CUDA 12.4](https://github.com/alken1t15/cfpq-gpu-research/releases/tag/cfra-cuda124-middle-20261226) в `data/flpq-all/runtime` и проверяет [SHA256 архива и трёх файлов](../scripts/cuda-release.json). Релиз собран из чистого дерева исходников и имеет собственные контрольные суммы. При повторном запуске проверенные файлы используются из кэша.

Явный `--gpu-options` заменяет список целиком. Для собственного `--gpu-build` без флагов действует базовый режим самой сборки. После смены сборки выберите новую папку `--out`. Для `--resume` нужны прежние бинарники и параметры запуска.

### Проверки операций cuBool

Для проверки новых операций cuBool в этой сборке выполните

```bash
python3 scripts/test-row-union.py --gpu-build "$CFRA_BUILD_DIR"
python3 scripts/test-gpu-flags.py --gpu-build "$CFRA_BUILD_DIR" --borrow
python3 scripts/run-flpq.py all --backend gpu --graph wc --gpu-build "$CFRA_BUILD_DIR" --gpu-options all,format,lazy,block --verify-pairs --out data/device-check
```

Для [проверки начальной дельты без дублирования входов](../experiments/2026-12-26-borrow-inputs/README.md) используйте сборку этой ветки. Флаг `borrow` действует на GPU в первой итерации и применяется только к неизменяемым меткам. Он выключен по умолчанию.

```bash
python3 scripts/run-flpq.py all --backend gpu --graph luindex --gpu-build "$CFRA_BUILD_DIR" --gpu-options all,borrow --gpu-grammar both --verify-pairs --out data/borrow-check
```

На GPU `format` выбирает временный формат ELL для узких строк результата, `block` собирает блочные матрицы в видеопамяти, `lazy` откладывает сложение и проверяет две маски в одной операции разности. Подробности и ограничения приведены в [протоколе](../experiments/2026-12-26-device-products/README.md). Используйте исполняемые файлы и библиотеку cuBool из одного каталога сборки.

Для своей сборки CFG_bench передайте `--cfg` с каталогом проекта и `--lib` с библиотеками GraphBLAS и LAGraph. Отдельный каталог с GPU-адаптером задаётся через `--gpu-cfg`. Дополнительные параметры `--cpu-export` и `--gpu-export` указывают пути к диагностическим исполняемым файлам. Флаг `--stock-cpu` требует точных SHA256 CPU-сборки из серии 21 декабря. Обновлённый общий адаптер имеет другой хеш.
