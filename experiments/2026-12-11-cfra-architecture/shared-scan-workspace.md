# Общий буфер префиксной суммы и перестановки строк SpGEMM

11 декабря 2026 года. Ветка `research/cubool-shared-scan-workspace`, исходники `c0d717d`. База — проверенная сборка `gpu-cubool-validated-primitives`, cuBool SHA256 `90d57d55e335e37b3d466be6c4914e40b0d288d15a1f427d95a23c816d1906af`. RTX 3060 Laptop GPU, WSL2, CUDA 12.4, Release `sm_86`. Меняется объект `cuda_matrix_multiply.cu.o`. Алгоритм CFRA, структура CSR и булево полукольцо в сравнении одинаковы.

## Гипотеза

Свежая трасса базы на `jsonpath` зарегистрировала 37 748 MxM и 262 566 вызовов каждого из `cudaMalloc` и `cudaFree`. Вызовы MxM занимают 28,63 с из 50,79 с внутри NVTX решения. Расчёт префиксной суммы смещений CSR в Thrust использует собственную временную память. Она нужна одновременно с буфером перестановки строк, поэтому эти области можно предоставить одной аллокацией cuBool. Ожидается примерно на один `cudaMalloc` и `cudaFree` меньше на каждое произведение, для которого выполняется сканирование.

## Реализация

CUB возвращает необходимое число байт рабочего пространства до запуска. В начале существующего выделения расположен буфер сканирования, за ним — индексы перестановки и счётчики групп. Смещения CSR рассчитываются на месте, с прежней зависимостью от ядер подсчёта. Результат сканирования читается в стандартном потоке. Объект-держатель освобождает память после её последнего использования, включая этап заполнения. При размере, превышающем предел `int` в CUDA 12.4 CUB, используется прежний путь Thrust. Для пустого произведения сохраняется ранний возврат, хотя рабочая область уже входит в выделение. [Документация CUB](https://nvidia.github.io/cccl/unstable/cub/api/structcub_1_1DeviceScan.html).

## Воспроизведение

Из дерева ветки в WSL.

```bash
bash experiments/2026-12-11-cfra-architecture/check-primitive.sh multiply \
  data/flpq-all/architecture-2026-12-11/shared-scan-workspace \
  build/gpu-cubool-shared-scan-workspace \
  build/gpu-cubool-validated-primitives/cuBool/cubool
```

Скрипт на фиксированной базе проверяет полные результаты матричных операций. Для синтетики сохраняет 25 замеров с CUDA Events и таймером вызова C API. Для графов сравниваются две библиотеки на одном инструментированном бинарнике вне профилировщика. Две пары меняют порядок прогона. Экспорт и проверка полного отношения выполняются после `AnalysisTime`.

Сравнение графов использует `compare-libraries.py` и его `run-cfra.py` из дерева `../cubool-private-pool-src` на `1ccf583`. Для записи трассы кандидата используется раннер этой ветки с загрузкой библиотеки по явному пути.

```bash
exp=experiments/2026-12-11-cfra-architecture
out=data/flpq-all/architecture-2026-12-11
baseline=build/gpu-cubool-validated-primitives/cuBool/cubool
candidate=build/gpu-cubool-shared-scan-workspace
lock=data/flpq-all/overnight-count-host-bins.lock
flock "$lock" python3 "../cubool-private-pool-src/$exp/compare-libraries.py" \
  "$baseline/libcubool.so" "$candidate/libcubool.so" --graphs jsonpath avrora jiaozi \
  --pairs 2 --candidate-first --out "$out/shared-scan-workspace-relations"
flock "$lock" python3 "$exp/run-cfra.py" profile --candidate-only --library-dir "$candidate" \
  --graphs jsonpath --out "$out/shared-scan-workspace-trace"
```

## Прямые проверки

Кандидат прошёл 864/864 сравнений MxM по координатам, 142/142 граничных сценария, 8/8 длинных строк и 44/44 проверки других примитивов. На синтетике коротких и разреженных строк эффект по времени вызова API меняет знак между порядками. На плотном и неравномерном входе медиана кандидата ниже в обоих порядках. [Тайминги](shared-scan-workspace-timings.jsonl) · [Проверки](shared-scan-workspace-tests.json) · [Изолированная сборка](shared-scan-workspace-build.json).

## Парные прогоны

В каждой паре использовался один бинарник CFRA и менялась только библиотека. Перед запуском проверено разрешение библиотеки через `ldd`. Отдельного прогрева и профилировщика не было. Для второго повтора порядок изменён. Медианы приведены по двум запускам на сторону.

| Граф | Пар | Анализ, база → кандидат, с | Время процесса, база → кандидат, с |
|---|---:|---:|---:|
| `jsonpath` | 59 764 | 43,589 → 40,006 (−8,2%) | 45,119 → 41,812 |
| `avrora` | 21 532 | 19,728 → 21,347 (+8,2%) | 20,979 → 22,532 |
| `jiaozi` | 14 435 | 7,150 → 7,783 (+8,8%) | 8,342 → 8,566 |

В шести парах результаты совпали побайтово. Все четыре выгрузки `jsonpath` сверены по координатам с `results.mtx` FLPQ_Data 6.0.0. Выигрыш `jsonpath` и замедление `avrora` повторились в обоих порядках. Изменение осталось в экспериментальной ветке. [Сырые пары](shared-scan-workspace-relations.jsonl) · [Библиотеки](shared-scan-workspace-relations-builds.json) · [Сверка с эталоном](shared-scan-workspace-jsonpath-equivalence.json).

Проверка каталога через `run-cfra.py catalog --binary build/gpu-cubool-validated-primitives/cfra --library-dir build/gpu-cubool-shared-scan-workspace` прошла 16/16. У исполняемого файла, графов и грамматик совпали SHA256 с проверенной сборкой. `jsonpath` занял 42,205 с анализа и 43,595 с от старта нового процесса. Каталожные запуски выполнены по одному разу, оценка изменения времени дана по парной серии. [Все 16 графов](shared-scan-workspace-catalog.jsonl) · [Манифест](shared-scan-workspace-catalog-builds.json).

## Контроль аллокаций в Nsight Systems

| Граф | `cudaMalloc` и `cudaFree`, каждого, база → кандидат | `cudaStreamSynchronize`, база → кандидат | API MxM, с, база → кандидат |
|---|---:|---:|---:|
| `jsonpath` | 262 566 → 238 032 | 348 830 → 324 296 | 28,627 → 28,194 |
| `avrora` | 261 014 → 245 253 | 307 813 → 292 052 | 17,604 → 14,735 |

Число вызовов MxM и запусков ядер совпало на каждом графе. Дополнительная память на пике зарегистрированных CUDA-выделений составила 1 536 байт на `jsonpath` и 73 байта на `avrora`. Для `avrora` отдельная трасса кандидата через `run-cfra.py profile --candidate-only --library-dir build/gpu-cubool-shared-scan-workspace --graphs avrora --out data/flpq-all/architecture-2026-12-11/shared-scan-workspace-avrora-trace` показала сокращение времени API, тогда как оба парных прогона без профилировщика показали увеличение времени анализа. Эти трассы подтверждают сокращение аллокаций. Причина замедления `avrora` в парных прогонах остаётся открытой. [Трассы кандидата](shared-scan-workspace-profile.jsonl) · [Трассы базы](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-validated-primitives/experiments/2026-12-11-cfra-architecture/validated-primitives-trace.jsonl).
