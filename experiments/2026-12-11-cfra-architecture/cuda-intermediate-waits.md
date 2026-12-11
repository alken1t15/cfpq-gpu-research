# Промежуточные ожидания CPU в матричных операциях cuBool

Эксперимент от 11 декабря 2026 года. Правка `c94b065` проверена на полном каталоге и отменена в общей сборке.

## Гипотеза

Некоторые промежуточные стадии Thrust синхронизируют поток с CPU, хотя следующую операцию с результатом можно поставить в очередь CUDA сразу. В SpGEMM, общем объединении и структурной разности для таких стадий применили `thrust::cuda::par_nosync` на legacy default stream. Сохранены получение размеров на CPU, барьер перед чтением результатов боковых потоков и обычное поведение при per-thread default stream. Замена допускает пропуск промежуточного ожидания. Работа аллокатора временной памяти при этом может по-прежнему блокировать хост. [Политика Thrust](https://github.com/NVIDIA/thrust/releases/tag/1.16.0) · [Семантика потоков CUDA](https://docs.nvidia.com/cuda/archive/12.4.0/cuda-runtime-api/stream-sync-behavior.html).

## Условия и корректность

Использованы исходники `5de42fe` и `c94b065`, WSL2, CUDA 12.4, RTX 3060 Laptop и Release. SHA исполняемого CFRA совпал у обеих сторон. Каждый процесс загружал свою cuBool, что раннер проверяет командой `ldd`. Для каждой задачи сравнили два порядка. Таймер `AnalysisTime` охватывает алгоритм, включая сборку отношений cuBool, до выгрузки результата. В этих запусках профилирование было выключено. [SHA файлов](cuda-intermediate-waits-builds.json).

Совпали количества ответов и SHA графов и грамматик на 16 задачах FLPQ_Data 6.0.0 и на дополнительном `gson`. Пройдено 864 проверки MxM, 148 граничных конфигураций, 8 произведений с длинными строками, 48 проб примитивов и 60 сценариев CFRA. [Сырые парные результаты](cuda-intermediate-waits-paired.jsonl).

## Замеры

| Граф | Эталонных пар | Медиана базы, с | Медиана кандидата, с |
|---|---:|---:|---:|
| avrora | 21 532 | 18,474 | 21,544 |
| jsonpath | 59 764 | 66,644 | 59,432 |
| apache | 92 806 768 | 60,649 | 59,596 |
| jiaozi | 14 435 | 13,496 | 13,303 |
| atom | 6 | 0,303 | 0,258 |
| airflow | 91 350 | 0,417 | 0,367 |
| luindex | 9 677 | 16,891 | 16,690 |
| unigraph_3 | 52 471 840 | 10,869 | 10,826 |
| xz | 358 834 | 5,426 | 4,855 |
| xz_field_sensitive_alias | 205 164 | 2,077 | 2,115 |
| arch | 5 339 563 | 7,823 | 7,795 |
| django | 615 946 | 0,414 | 0,318 |
| generations | 12 | 0,266 | 0,403 |
| leela | 662 466 | 6,024 | 6,298 |
| nab_field_sensitive_alias | 262 566 | 2,647 | 2,726 |
| unigraph_1 | 376 578 | 0,276 | 0,338 |
| gson | 56 325 | 32,905 | 29,003 |

Сумма медиан 16 задач составила 212,70 → 206,86 с. Время `avrora` выросло в обоих порядках, медиана на 16,6%. На `jsonpath` пары разошлись: 68,667 → 35,856 и 64,621 → 83,009 с. На `gson` обе пары быстрее. Такой разброс и повторяемое замедление на `avrora` привели к отмене кандидата в общей сборке.

## Трассы

Число вызовов `cudaStreamSynchronize` снизилось с 106 075 до 82 283 на `jiaozi` и с 240 571 до 214 999 на `avrora`. Число запусков CUDA, выделений, освобождений и копирований совпало, в том числе 12 531 и 61 404 чтения по 36 байт соответственно. Правка убрала часть ожиданий между ядрами. Структура передачи метаданных осталась прежней. Для сравнения времени запроса использованы парные замеры без профилирования. [Счётчики трасс](cuda-intermediate-waits-traces.json).

## Воспроизведение

Перед сборкой кандидата сохранены исходные `cfra` и `cuBool/cubool/libcubool.so` вместе под `$out/baseline`. Команды из корня проекта в WSL.

```bash
exp=experiments/2026-12-11-cfra-architecture
out=data/flpq-all/architecture-2026-12-11/cuda-intermediate-waits
build=src/cfra/build-gpu-cuda124
lib=$build/cuBool/cubool/libcubool.so
bash scripts/build-wsl-gpu.sh
python3 scripts/check-gpu-mxm-boundaries.py "$lib" "$out/mxm-boundaries.json"
python3 scripts/check-cubool-mxm-pairs.py "$lib" --gpu
python3 experiments/2026-12-01-java-profile/check-large-mxm-duplicates.py "$lib" "$out/mxm-large.json"
python3 scripts/probe-matrix-primitives.py "$lib" --gpu --difference-boundaries --disjoint-union
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge"
python3 "$exp/compare-unified-catalog.py" --baseline "$out/baseline/cfra" --candidate "$build/cfra" \
    --graphs avrora jsonpath apache jiaozi atom airflow luindex unigraph_3 xz xz_field_sensitive_alias arch django generations leela nab_field_sensitive_alias unigraph_1 gson \
    --out "$out/paired"
python3 "$exp/run-cfra.py" profile --candidate-only --library-dir "$out/candidate-library" \
    --graphs jiaozi avrora --out "$out/profile"
```

Файл библиотеки для второго вызова раннера сохранён до отмены правки. Исходная проверка точных координат кандидата прервалась после завершения парного каталога. Для решения об отмене использованы полный каталог, матричные тесты и отдельные трассы.
