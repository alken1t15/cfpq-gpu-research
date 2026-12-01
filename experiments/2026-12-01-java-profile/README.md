# Java GPU CFPQ: профили и пакетирование метаданных

Статус: изолированный кандидат подтверждён на двух входах; в `src/cfra` не переносился. Дата: 2026-12-01. Ветка: `research/flpq-expanded`, HEAD `c81a56ee1d3cea6227308d137312678c3649b510`. Main и пользовательские локальные файлы не менялись, push не выполнялся. Сырые профили и трассы остаются только локально в `data/flpq-all`.

## Вопрос и границы профиля

Разобрать затраты luindex/avrora, проверить завершение каждой очереди, затем изолированно проверить объединение двух DtoH копий metadata в `count_nz`. Первая конкретная гипотеза из matched count_nz trace: два массива по 9 `uint32_t` пересылаются отдельно как 2 × 36 B; можно хранить их смежно и передавать одним блоком 72 B.

Важно: Java `perf`/Nsight очереди используют не обычную неизменённую incremental реализацию. Манифесты `java-profile-*/{luindex,avrora}-{perf,nsys}/manifest.json` показывают `compare_cache=true`, `single_unpack=true`; скрипт `trial-store-column-blocks.py` генерирует отдельный вариант `incremental_algo.cpp` с store-column batching/cache. Поэтому `TrialMxM=79639` luindex и `175930` avrora относятся именно к этой тестовой реализации. Профили валидны для сравнения baseline/trial внутри своей очереди, но не как MxM-count для обычной сборки `gpu-fill-host-bins` и pack кандидата.

## Проверка очередей

- `java-profile-2026-12-01/status.tsv`: avrora perf=0, Nsight=0; luindex perf=2, Nsight=2; общий exit-code=1. Логи обоих luindex этапов (`java-profile-2026-12-01/luindex-*.log`) показывают `Unknown graph: luindex`: графа не было в `experiments/2026-11-27-flpq-expanded/cases.csv`. Оба этапа завершились до запуска CFRA. Это ошибка списка входов.
- Исправленная очередь `java-profile-luindex-retry/status.tsv`: оба этапа=0, queue exit-code=0, корректный case list из `experiments/2026-11-30-airflow-luindex/cases.csv`.
- Успешные профили avrora: baseline/trial `#SEdges=21532`, `TrialMxM=175930`, subprocess code 0; luindex: `#SEdges=9677`, `TrialMxM=79639`, code 0. В проверенных success stderr нет ошибки CFRA/Nsight. Nsight `DIAGNOSTIC_EVENT` (17 avrora, 14 luindex) не интерпретированы без конкретной диагностической семантики.
- Итоговая ночная сводка и исходные логи: `data/flpq-all/java-profile-night-summary.md`, `data/flpq-all/java-profile-2026-12-01`, `data/flpq-all/java-profile-luindex-retry`.

## CPU и CUDA затраты в этих очередях

`perf` использовал `cpu-clock:u`; потерянных отсчётов 0. Это доли sampled CPU time, не доли wall time. В baseline avrora top flat frame — неразрешённый адрес `libcuda.so.1.1` 46.69%; далее адреса этой библиотеки 2.98%, 2.81% и меньше. В call tree: `nsparse::spgemm_functor_t` inclusive 36.18%, `thrust::...exclusive_scan_n_impl` 28.70%, `cudaStreamSynchronize` 26.45%; root unknown около 94.26%. У luindex: неизвестный `libcuda.so.1.1` flat 48.85%; `spgemm_functor_t` 33.18%, `exclusive_scan_n_impl` 24.98%, `cudaStreamSynchronize` 23.29%, root unknown около 94.99%. Символизация драйвера неполная; вложенные доли не складываются в разбиение wall time.

Baseline Nsight avrora API: `cudaStreamSynchronize` 1,517,798 calls / 48.477 s sum (44.4%); `cudaMemcpyAsync` 607,701 / 27.798 s (25.4%); `cudaLaunchKernel` 1,285,445 / 12.454 s (11.4%); `cudaMalloc` 777,885 / 9.466 s (8.7%); `cudaFree` 764,641 / 7.023 s (6.4%). Сумма GPU kernel durations 22.023 s; `count_nz` 68,959 событий / 14.301 s, около 64.9% kernel sum.

Baseline Nsight luindex API: synchronize 1,445,070 / 43.063 s (44.6%); memcpy async 569,807 / 24.705 s (25.6%); launch 1,233,095 / 11.565 s (12.0%); malloc 774,593 / 7.150 s (7.4%); free 774,593 / 5.547 s (5.7%). GPU kernel sum 18.354 s; `count_nz` 79,639 / 11.746 s (64.0%). API и GPU суммарные durations перекрываются, их нельзя складывать в wall time. С profiled wall times не делались выводы о производительности.

## Pack metadata: два последовательных результата

Исходный алгоритм и входы зафиксированы baseline manifest SHA. Graph/query hashes сверялись с `airflow-luindex-night/gpu-{luindex,avrora}/manifest.json`; вершин: luindex 18,532, avrora 24,690. Грамматика luindex: 0 epsilon / 4 terminal / 0 chain / 4,475 complex rules; avrora: 0 epsilon / 4 terminal / 0 chain / 8,585 complex rules. Исходный `src/cfra` и `main` не менялись. Кандидаты собирались в отдельных `build/` каталогах из копии исходников коммита `2aa5641f217f9a4f1baff8c20e5a7ccb04f15794`; исходный header SHA256 `07a79b1498151588e4685be0f9cd4181e29569a0a725cf56f57cb71b8505e7db`. Обычные CUDA задачи запускались последовательно под существующим `flock` (`data/flpq-all/overnight-count-host-bins.lock`); каждый benchmark процесс имел timeout 900 s.

### Вариант A: thrust::fill для сброса

Один device vector размера `2*bin_count`, смежные `bin_size`/`bin_offset`, один host copy. Для сброса `bin_size` временно использован `thrust::fill`. Манифест/логи и trace локально в `data/flpq-all/gpu-pack-count-meta-baseline-source-*`. Regression suite и pizza smoke прошли в исходном кандидатном запуске; luindex ответ 9677.

Без profiler, 5 чередующихся пар, одинаковый raw build/input: baseline `[118.036, 118.290, 116.882, 116.788, 117.036]` s, median `117.036`; candidate `[122.995, 123.451, 120.899, 119.849, 122.946]` s, median `122.946`, все ответы 9677. В matched instrumented luindex запуске все 96,039 последовательностей bin-size/bin-offset совпали baseline и кандидата. Nsight показывает причину неудачи этого варианта: baseline 1,414,838 GPU kernel launches, кандидат 1,510,877 (+96,039); `thrust::fill` добавлял одно лишнее ядро на каждую MxM. Этот вариант отвергнут.

### Вариант B: сохранить исходные cudaMemsetAsync сбросы

Единственное содержательное изменение от варианта A: вернуть сброс bin_size к исходному `cudaMemsetAsync`, оставив объединённое размещение и одну передачу метаданных. Baseline `cfra/libcubool` hashes: `79417c6f4fe0de84a18ea65b488f352f246b50e4f81be0df55762f4411ba9b18` / `debb4eeca991b1d3444f864e89affbde0ec3547f64c5b15b1995c18843a9c566`; candidate hashes: `75160ae1fe2a1f994ae5f7d22192b5f8a6f677916f1d302ba2ff8ad8aa6ed56a` / `ac6a286769e3f2bc2d74fce1d43da5418c0e568ba5a9a43da9cd9173912212d1`. Candidate header SHA256 `90b38b9979aceee773b650c61c2f3410c984115a46609bc269cca263d2bded8a`.

Корректность: на luindex matrix pair tests, primitive probes, boundary checks и pizza incremental smoke прошли; benchmark и Nsight output `#SEdges=9677`. На avrora все пары и warmups вернули `#SEdges=21532`, code 0. Чередование без profiler, 5 пар:

- Luindex baseline `[115.440, 116.285, 120.093, 114.028, 118.648]` s, median `116.285`; candidate `[100.833, 103.031, 105.579, 106.140, 105.084]` s, median `105.084`; baseline/candidate `1.10659`, все 5 пар candidate быстрее.
- Avrora baseline `[239.829, 247.795, 241.781, 243.041, 250.593]` s, median `243.041`; candidate `[216.910, 214.777, 214.705, 214.606, 214.903]` s, median `214.777`; baseline/candidate `1.13160`, все 5 пар candidate быстрее.

Локальные серии: `data/flpq-all/gpu-pack-count-meta-memset-benchmark-{luindex,avrora}-runs/summary.json`. Внешний timeout первого avrora benchmark прервал только незавершённый `pair-4 baseline`; этот этап, а также `pair-5 baseline/trial` продолжены отдельно через `resume-pack-count-meta-avrora.py`. Завершённые ранее пары не дублировались; итоговая серия содержит 5 полных пар на граф.

Matched Nsight traces являются только attribution/счётчиками, не timing benchmark. На luindex count_nz=96,039 для обоих вариантов и все bin metadata совпали во всех вызовах. Kernel launches 1,414,838→1,318,799 (−96,039); GPU kernel sum 21.369→18.772 s. Metadata DtoH: 192,078 × 36 B baseline → 96,039 × 72 B candidate (число байт то же, число вызовов вдвое ниже). На avrora `count_nz=211,660` в обоих; kernel launches 2,803,226→2,591,566 (−211,660); kernel sum 40.288→38.151 s. Metadata DtoH 423,320 × 36 B → 211,660 × 72 B, также то же количество байт при вдвое меньшем числе копий. Остальные 4 B DtoH события в candidate стали чаще; не приписывать всю скорость только metadata transfer. Сводные трассы локально в `data/flpq-all/gpu-pack-count-meta-memset-profile-luindex/` и `data/flpq-all/gpu-pack-count-meta-memset-profile-avrora-pair/`.

Вывод baseline-source серии: вариант B подтверждён на luindex и avrora с одинаковыми count_nz metadata и 5/5 быстрых парах. После этого отдельно проверена совместимость с текущим HEAD; сводка ниже. Изменение в рабочий `src/cfra` пока не переносилось.

### Проверка совместимости с текущим HEAD

Поскольку HEAD содержит более позднюю модификацию `fill_nz.h`, собрана ещё одна пара из одинаковых текущих HEAD source snapshot: baseline и packed candidate отличаются только `count_nz.h`. Commit `c81a56ee1d3cea6227308d137312678c3649b510`; SHA baseline `cfra/libcubool` `cbea28621cb65b482566e46e5ffd804fec9aa38cf23653d0c71c82631a25a875` / `3bd69220928062725ecaf53dfab46275aa25fef566eaf98f7e9ce6b97662f8a2`; candidate `afeea323bd7988a1448917b185a883cb2a8581d2e5dbcf4f99c50f9368217415` / `9f046d48530ac34052f2a7aa0ca3085ebe869212bb21f7901e0353d2e6c7e62e`. Manifest: `data/flpq-all/gpu-pack-count-meta-head-build/manifest.json`.

Unprofiled, те же build pair/input hashes, warmup + 5 пар, timeout 900 s на процесс:

- Luindex: baseline `[116.994, 121.294, 120.495, 119.645, 120.799]` s, median `120.495`; candidate `[97.945, 100.590, 101.297, 100.341, 103.346]` s, median `100.590`; ratio `1.19789`, быстрее 5/5.
- Avrora: baseline `[246.628, 246.334, 243.673, 244.091, 246.646]` s, median `246.334`; candidate `[208.621, 208.619, 209.125, 208.795, 207.294]` s, median `208.620`; ratio `1.18078`, быстрее 5/5.
- Xz: baseline `[37.970, 37.119, 33.813, 37.921, 38.424]` s, median `37.921`; candidate `[29.454, 33.357, 33.658, 33.258, 30.551]` s, median `33.258`; ratio `1.14021`, быстрее 5/5. Вход: 30,492 vertices / 74,346 edges; все 30,492 IDs встретились среди endpoints (изолированных ID нет); grammar reports 1 epsilon rule, 0 terminal, 874 complex rules; ожидаемый ответ 358,834. Отдельная synthetic проверка покрывает изолированный ID.

Все baseline/candidate фазы на трёх графах code 0 и ожидаемое количество пар (luindex 9,677; avrora 21,532; xz 358,834). Матрицы/pizza проверки на exact HEAD candidate: `check-cubool-mxm-pairs.py`, `probe-matrix-primitives.py`, `check-gpu-mxm-boundaries.py`, pizza incremental 1,356 — все завершились успешно.

На той же current HEAD luindex pair Nsight показал `count_nz=96,039` для baseline и candidate, всего kernel launches 1,414,838→1,318,799, суммарные GPU kernel durations 21.959→18.903 s. DtoH metadata: 192,078 × 36 B baseline → 96,039 × 72 B candidate; переданный объём не меняется, число этих копий уменьшается вдвое. Nsight traces — только для счётчиков/атрибуции, их wall time не сравнивался. Артефакты только локально: `gpu-pack-count-meta-head-profile-luindex-pair2/`.

Проверка изолированной вершины на current HEAD: синтетический graph `0 2 a`, `2 0 a` создаёт 3 vertices, при этом ID 1 не имеет рёбер; grammar `S → a | S S`, start `S`. Baseline и candidate code 0, `Graph: 3 vertices`, `#SEdges=4`; контрольный relation состоит из двух исходных дуг и двух транзитивных петель для ID 0 и 2. См. `scripts/check-pack-count-meta-isolated-vertex.py` и локальные `build/gpu-pack-count-meta-head-isolated-vertex/` stdout/stderr.

Среда: WSL2 Linux 5.15.167.4; Intel i7-11370H; доступная Linux RAM 7.6 GiB; NVIDIA RTX 3060 Laptop 6 GiB, driver 621.01; CUDA 12.4.131, gcc/g++ 13.4.0, Nsight Systems 2026.1.3, perf 5.15.222. Bench timer — Python monotonic wall вокруг CFRA subprocess, с загрузкой/инициализацией; profiler выключен. Для этих новых пар отдельный VRAM sampler не запускался.

Вывод: packed metadata + исходный `cudaMemsetAsync` даёт положительный результат в текущем HEAD source context на трёх графах и синтетическом примере с внутренней изолированной вершиной. Экспериментальный протокол и самодостаточная трансформация в build helper зафиксированы локально на ветке `research/flpq-expanded`; изменение пока не перенесено в рабочий `src/cfra`. Широкая suite всех FLPQ входов и прямое сравнение полных отношений на крупных графах остаются до интеграции.

## Точные сценарии воспроизведения

Команды GPU выполнялись из WSL Ubuntu и обёрнуты в `flock -n /mnt/d/semen_task_avtomat/data/flpq-all/overnight-count-host-bins.lock`; сборки ограничены build helper timeout 120 s configure / 360 s compile. Основные benchmark команды:

```sh
python3 scripts/build-pack-count-meta-memset.py
python3 scripts/check-gpu-empty-fill-alias.py --pack-count-meta-memset --graph luindex
python3 scripts/check-gpu-empty-fill-alias.py --pack-count-meta-memset --graph avrora --skip-regressions
python3 scripts/resume-pack-count-meta-avrora.py
python3 scripts/build-pack-count-meta-head-pair.py
python3 scripts/check-gpu-empty-fill-alias.py --pack-count-meta-head --graph luindex
python3 scripts/check-gpu-empty-fill-alias.py --pack-count-meta-head --graph avrora --skip-regressions
python3 scripts/check-gpu-empty-fill-alias.py --pack-count-meta-head --graph xz --skip-regressions
```

Трассы для целевого вопроса: `scripts/trace-pack-count-meta.py` (packed luindex), `scripts/trace-pack-count-meta-baseline.py` (matching raw baseline luindex), `scripts/trace-pack-count-meta-avrora-pair.py` (matching avrora baseline/candidate), `scripts/trace-pack-count-meta-head-luindex-pair.py` (current HEAD luindex pair). Отдельная инструментированная проверка bins: `scripts/diagnose-pack-count-meta-bins.py`; она выводила `BIN` запись для каждого вызова и подтвердила полное совпадение luindex.

### Расширенная проверка

Запущена проверка 16 входов из основной и расширенной серий на согласованных baseline и trial. Режим incremental, лимит 1200 с на запуск. Сверяются хеши бинарников и эталонное число пар. Полное сравнение множеств пар остаётся отдельной задачей. jsonpath запускается со стандартной обработкой, без отдельного исключения меток.

```bash
flock -n data/flpq-all/overnight-count-host-bins.lock bash experiments/2026-12-01-java-profile/run-catalog.sh
```

Журналы и статусы сохраняются в data/flpq-all/pack-count-meta-catalog.

Проверка завершена: baseline 16/16, trial 15/16. Единственное исключение — jsonpath: baseline вернул 59 764 пары за 747,87 с, trial превысил лимит 1200 с. Это одиночная пара запусков. Причину расхождения и воспроизводимость ещё предстоит проверить.

### Контрольный повтор jsonpath

`bash experiments/2026-12-01-java-profile/repeat-jsonpath.sh data/flpq-all/pack-count-jsonpath-repeat`

По одному запуску baseline и trial при одинаковом лимите 1200 с. Если оба пройдут, очередь повторит пару в обратном порядке. Проверяются SHA бинарников и эталонный ответ 59 764, сохраняются SHA входов. Отдельно записываются секундные отсчёты памяти, загрузки и температуры GPU. В этой серии используются прежние бинарники, поэтому меток по итерациям в них нет. Если таймаут повторится, для локализации нужна отдельная сборка с метками в обеих версиях.

Контрольный повтор завершился 4/4. Все запуски вернули 59 764 пары. В порядке baseline/trial: 818,00 и 775,05 с. В порядке trial/baseline: 768,11 и 773,28 с. Таймаут trial не повторился. Двух пар недостаточно для оценки устойчивого ускорения jsonpath.

Следующая проверка сравнивает полные множества пар выходного символа на luindex, avrora, xz и jsonpath. В отдельные исполняемые файлы добавляется извлечение отношений после анализатора. Используются исходные библиотеки согласованной пары, проверенные по SHA. Первая сборка диагностического исполняемого файла потребовала привести счётчик к типу cuBool_Index. Исправленная команда:

```bash
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/check-relations.py data/flpq-all/pack-count-relations-retry
```

Проверка полных множеств завершилась с кодом 0. Исходная и экспериментальная CUDA-сборки дали одинаковые множества без дубликатов: luindex 9 677, avrora 21 532, xz 358 834 и jsonpath 59 764 пар. Сырые результаты сохранены в data/flpq-all/pack-count-relations-retry.

### Интеграция packed metadata

Проверенный кандидат перенесён в рабочий count_nz.h с сохранением исходных переводов строк в неизменённых строках. Сборка CUDA-only отдельная, под build/gpu-pack-count-meta-integrated. После сборки сценарий фиксирует SHA исполняемого файла и библиотеки, запускает три матричных набора и проверяет эталонное число пар на 16 графах.

```bash
bash experiments/2026-12-01-java-profile/validate-integrated.sh
```

Сценарий использует список data/flpq-all/pack-count-meta-catalog/cases.csv из предыдущей проверки. Результаты отдельной экспериментальной пары не подменяют результаты этой интеграционной сборки.

Интеграционная CUDA-only сборка завершилась с кодом 0. Пройдены 864/864 проверок MxM, 24/24 проверок примитивов, 138/138 граничных проверок и 16/16 графов в режиме incremental. На jsonpath получено 59 764 пары за 763,94 с. Это контрольный запуск корректности, без серии замеров производительности. Логи сохранены в data/flpq-all/gpu-pack-count-meta-integrated.

### Замеры интегрированной сборки

`bash experiments/2026-12-01-java-profile/benchmark-integrated.sh`

Согласованный baseline и сборка b591460 сравниваются на luindex, avrora и xz. По два прогрева и пять пар запусков с чередованием порядка. Перед запуском проверяются SHA бинарников и входов, а также путь реально загружаемой библиотеки cuBool. Матричные регрессии интегрированной сборки уже завершились. Журналы под data/flpq-all/pack-count-integrated-bench, результаты под gpu-pack-count-meta-integrated-<graph>-runs.

Серия завершилась с кодом 0. Все 30 измеряемых запусков и шесть прогревов вернули эталонное число пар. Интегрированная сборка быстрее во всех 15 парах.

| Граф | Медиана baseline, с | Медиана integrated, с | Сокращение времени |
|---|---:|---:|---:|
| luindex | 118,055 | 100,101 | 15,2% |
| avrora | 249,275 | 209,564 | 15,9% |
| xz | 38,723 | 30,953 | 20,1% |

### Диагностика пустых произведений на avrora

`flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/check-avrora-empty-mxm.py`

В копии интегрированной сборки записываются правило CFRA и размер произведения CUDA до объединения с накопленным результатом. Правила с индексами группируются по шаблону. Вызовы без входа в SpGEMM учитываются отдельно от пустых произведений в CUDA. Дополнительного вычисления произведения и чтения GPU для счётчика нет. Время под инструментированием не используют как бенчмарк. Проверяются SHA входов и 21 532 пары, материалы под data/flpq-all/avrora-empty-mxm.

Прогон завершился с кодом 0 и вернул 21 532 пары. Из 211 660 CUDA-умножений 195 899 дали пустое произведение (92,55%). Больше всего пустых произведений дали правила st_PTh_i → store_i PTh (46 375 из 49 126), Al_store_i → Al store_i (34 269 из 38 115) и ld_r_FTh_i → load_r_i FTh (31 677 из 33 793). Диагностическое время 314,48 с. Это обычный incremental с интегрированным count_nz, без экспериментального пакетирования.

Для булева произведения A×B пустота эквивалентна отсутствию общих индексов между непустыми столбцами A и непустыми строками B. Следующая гипотеза — проверить дешёвый консервативный фильтр для st_PTh_i, где левый операнд задаётся входными store_i. Стоимость построения и обновления сводок нужно включать в парные замеры.

### Фильтр пустых произведений st_PTh_i

Вариант проверяет только фазу M × Δ для st_PTh_i → store_i PTh. Список непустых столбцов store_i строится по входным рёбрам, если метка отсутствует в левых частях всех раскрытых правил. Непустые строки ΔPTh извлекаются при первом подходящем вызове каждой итерации. При пустом пересечении произведение пустое по определению булева умножения. Остальные вызовы исполняются прежним способом.

Baseline и кандидат используют одну проверенную интегрированную библиотеку CUDA. Три пары с чередующимся порядком на avrora. Время процесса включает сводки и одинаковую выгрузку результата. Обе версии сверяются по полному множеству пар и эталонному количеству. Хеши исполняемых файлов, библиотеки и входов сохраняются. Результаты пишутся локально в data/flpq-all/avrora-support-filter.

```bash
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/check-relations.py data/flpq-all/avrora-support-filter --avrora-filter
```

Результат: три пары завершились с кодом 0. Во всех запусках полные множества из 21 532 пар совпали, дубликатов нет. Время baseline: 213,262 / 215,219 / 216,316 с. Время кандидата: 181,918 / 180,425 / 178,868 с. Медиана сократилась с 215,219 до 180,425 с (16,2%). Кандидат быстрее во всех трёх парах. В каждом запуске пропущено 46 090 из 48 279 проверенных умножений. Оба варианта выгружают пары после анализа. Результат относится к Avrora, эксперимент ещё не переносился в рабочий алгоритм CFRA.
