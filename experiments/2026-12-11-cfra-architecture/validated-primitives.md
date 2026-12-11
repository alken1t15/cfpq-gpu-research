# Сборка CFRA с проверенными изменениями cuBool

11 декабря 2026 года. Исходники `689c88107f187c34d7b3a396e7eeff1135450b20`, ветка `research/cubool-validated-primitives`. Сборка из чистого каталога `build/gpu-cubool-validated-primitives`, WSL2, CUDA 12.4, `sm_86`, RTX 3060 Laptop GPU. Параметры CMake выбирают CUDA и исключают Sequential. Для тестов используется SHA загруженной библиотеки, подтверждённый `ldd`. [Скрипт сборки и проверок](validate-primitives-build.sh).

## Изменения cuBool

- Транспонирование материализует ожидающие вставки исходной матрицы. На GPU сокращено число копий CSR и буферов сортировки. [Проверка](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-transpose-buffers/experiments/2026-12-11-cfra-architecture/transpose.md).
- Конструктор пустого CSR создаёт `rows + 1` нулевых смещений. В базовой CUDA-сборке редукция пустой матрицы `1×5` ошибочно возвращала одну пару. [Воспроизведение](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-empty-csr/experiments/2026-12-11-cfra-architecture/empty-csr.md).
- Булево произведение строится без предварительной материализации пустого CSR результата. Для коротких строк, обрабатываемых в одном потоке CUDA, порядок подсчёта и префиксной суммы обеспечивается самим потоком. Для обработки через дополнительные потоки используется общий барьер. Самостоятельный выигрыш от правки барьера повторился на `jiaozi`. [Тесты пустого назначения](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-mxm-empty-output/experiments/2026-12-11-cfra-architecture/mxm-empty-output.md) · [Тесты барьера](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-mxm-short-stream/experiments/2026-12-11-cfra-architecture/mxm-short-stream.md).
- Построение CSR сразу копирует индексы канонически упорядоченных координат. В остальных случаях дубли удаляются в выходных массивах, сохраняя порядок строк и столбцов. У этой правки совпали полные ответы, а `jsonpath` ускорился с 63,09 до 60,36 с по медиане двух пар. [Прямые тесты и повторы](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-csr-compaction/experiments/2026-12-11-cfra-architecture/csr-compaction.md).

CFRA содержит ранее измеренное ограничение входных матриц используемыми метками и исправление пересечения входных рёбер с начальными правилами в Base и Lazy. Итоговый каталог запускается в режиме Incremental. Опытный CUDA-пул показал нестабильные результаты по `jsonpath` и замедление `avrora` в двух порядках. В этой сборке используется исходный аллокатор CUDA. [Загрузка входных меток](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cfra-live-input-labels/experiments/2026-12-11-cfra-architecture/live-labels.md) · [Начальные отношения](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cfra-initial-relations/experiments/2026-12-11-cfra-architecture/initial-relations.md) · [Проверка пула](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-private-pool/experiments/2026-12-11-cfra-architecture/private-pool.md).


## Проверка чистой сборки

CUDA-каталог прошёл 16/16. Нормализованные графы и грамматики совпали по SHA256 со свежим каталогом версии с оптимизированной загрузкой входных меток. Отдельно прошли 62 проверки транспонирования, 12 пустого CSR, 10 построения и материализации, 864 MxM, 142 границ, 44 примитивов и 54 сценария Base, Incremental и Lazy. [Манифест сборки](validated-primitives-builds.json) · [Статусы тестов](validated-primitives-tests.json).

В таблице для каждого графа один чистый запуск нового исполняемого файла без профилировщика. Время анализа взято из `AnalysisTime` CFRA. Время процесса включает чтение файлов и инициализацию CUDA. [Входы, сырые времена и пиковая RAM](validated-primitives-catalog.jsonl) · [Дискретные замеры VRAM всего устройства](validated-primitives-device-memory.json).

| Граф | Эталонных пар | Анализ, с | Полный запуск, с |
|---|---:|---:|---:|
| `atom` | 6 | 0,140 | 0,318 |
| `airflow` | 91 350 | 0,229 | 0,520 |
| `apache` | 92 806 768 | 43,802 | 44,697 |
| `luindex` | 9 677 | 9,909 | 10,204 |
| `unigraph_3` | 52 471 840 | 9,528 | 9,756 |
| `xz` | 358 834 | 3,780 | 4,032 |
| `xz_field_sensitive_alias` | 205 164 | 1,232 | 1,421 |
| `arch` | 5 339 563 | 6,034 | 7,695 |
| `avrora` | 21 532 | 27,052 | 27,419 |
| `django` | 615 946 | 0,192 | 0,418 |
| `generations` | 12 | 0,119 | 0,318 |
| `jiaozi` | 14 435 | 8,922 | 9,199 |
| `jsonpath` | 59 764 | 60,904 | 61,607 |
| `leela` | 662 466 | 4,371 | 4,632 |
| `nab_field_sensitive_alias` | 262 566 | 1,624 | 1,825 |
| `unigraph_1` | 376 578 | 0,141 | 0,318 |

## Контроль всех координат jsonpath

В паре кандидат → база использован один диагностический бинарник CFRA и две версии cuBool. `ldd` подтвердил загрузку нужной библиотеки. Время анализа составило 62,275 → 58,850 с, полное время с выгрузкой пар — 63,165 → 59,658 с. Все 59 764 координаты обеих сторон совпали с опубликованной `results.mtx` FLPQ_Data 6.0.0. Хеш загруженной cuBool совпадает с библиотекой чистой сборки из каталога. Это одна контрольная пара. [Время и хеши входов](validated-primitives-jsonpath.jsonl) · [SHA бинарника и библиотек](validated-primitives-jsonpath-builds.json) · [Проверка координат](validated-primitives-jsonpath-equivalence.json).

В каталожном запуске без экспорта наибольшая зафиксированная занятость памяти всего GPU составила 4 833 МиБ на `jsonpath` при опросе раз в две секунды. FastMatrix `CFL_adv -efbl` на этом же нормализованном входе показал 28,254 с полного процесса по медиане отдельной CPU-серии. [Методика и результаты CPU](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cfra-architecture/experiments/2026-12-11-cfra-architecture/README.md).

## Профиль проверенной библиотеки

В режиме Incremental запущено `run-cfra.py profile --candidate-only --library-dir build/gpu-cubool-validated-primitives/cuBool/cubool --graphs jsonpath avrora --out data/flpq-all/architecture-2026-12-11/validated-primitives-trace`. Для обоих процессов подтверждён путь загруженной cuBool с тем же SHA256, что и у каталожной сборки. Обе задачи вернули эталонное число пар.

| Граф | Решение NVTX, с | GPU активен, с | MxM, вызовы | API MxM, с | API разности, с | API объединения, с |
|---|---:|---:|---:|---:|---:|---:|
| `jsonpath` | 50,79 | 9,74 | 37 748 | 28,63 | 8,46 | 3,01 |
| `avrora` | 26,09 | 3,64 | 68 967 | 17,60 | 2,99 | 1,32 |

На `jsonpath` зарегистрировано по 262 566 вызовов `cudaMalloc` и `cudaFree`. В них прошло суммарно 23,32 с времени API, включая ожидания. 91 782 копирования GPU → CPU передали 3 242 284 байта и занимали 0,214 с активности копирования. Таймеры API и GPU покрывают общие интервалы. Длительности служат для атрибуции времени и не дают сумму независимых затрат. В обоих запросах ноль вызовов транспонирования. [Сырые данные и SHA256](validated-primitives-trace.jsonl).
