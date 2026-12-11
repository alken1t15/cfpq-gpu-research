# Переиспользование буфера перестановки строк CUDA SpGEMM

11 декабря 2026 года. Изменение в единой CUDA-сборке CFRA, исходники `e852988` и `3323652`, граничные проверки `84df9e1`. Рабочий бинарник находится в `src/cfra/build-gpu-cuda124/cfra`. Исходная проверенная сборка сохранена в локальных данных эксперимента для сравнения по SHA. В обеих сторонах парного сравнения исполняемый файл CFRA одинаковый, различается библиотека cuBool.

## Механизм

CUDA SpGEMM хранит перестановку строк и счётчики групп в одном временном буфере. Раньше каждый вызов выделял и освобождал этот буфер. Теперь экземпляр CUDA удерживает до 1 МиБ и повторно использует его для размеров, которые помещаются в лимит. При работе с управляемой памятью, на другом CUDA-устройстве, при занятом буфере или превышении лимита применяется выделение на один вызов. Число строк определяет размер рабочей области. Файлы графов и параметры запуска не участвуют в выборе.

Счётчики и используемые позиции буфера заполняются заново. После возврата вычисления ядра, которым ещё нужна область, работают в legacy stream. Вторичные потоки подсчёта завершаются перед сканированием. Следующий вызов в том же контексте записывает область после предыдущих чтений. При исключении выполняется синхронизация, чтобы незавершённый вызов не оставил работающие ядра с этим указателем. При per-thread default stream кэш отключён. [Поведение потоков CUDA 12.4](https://docs.nvidia.com/cuda/archive/12.4.0/cuda-runtime-api/stream-sync-behavior.html).

## Сборка и методика

RTX 3060 Laptop, WSL2, CUDA 12.4, Release. Сборка обновляется на штатном пути командой `bash scripts/build-wsl-gpu.sh`. Первая часть парных замеров охватывает `jsonpath`, `jiaozi` и `avrora`. Остальные графы каталога и `gson` проверяются тем же раннером и с теми же файлами. По два замера каждой стороны в обратных порядках, без профилирования. Таймер `AnalysisTime` не включает выгрузку координат. Nsight Systems отдельно сравнивает счётчики вызовов CUDA на `jiaozi`.

## Проверки корректности и профиль

Пройдены 864 сравнения булева умножения с независимым эталоном, 148 граничных конфигураций, 8 тестов длинных строк и 60 сценариев CFRA. Граничная серия включает увеличение рабочей области, переход через 1 МиБ и повторное использование после большого вызова. В каталоге совпали эталонные количества и SHA входов на всех 16 графах. Для `jsonpath`, `jiaozi` и `avrora` отдельно выгружены полные ответы под двумя версиями cuBool, обе совпали с координатами опубликованных матриц FLPQ_Data 6.0.0. [Тесты](bounded-spgemm-workspace-tests.json) · [Каталог](bounded-spgemm-workspace-paired.jsonl) · [Точные пары](bounded-spgemm-workspace-equivalence.json) · [SHA сравнения](bounded-spgemm-workspace-tested-builds.json).

В профиле `jiaozi` обе версии выполнили 12 531 вызов MxM. Число вызовов каждого из `cudaMalloc` и `cudaFree` снизилось с 79 212 до 66 682. Число синхронизаций осталось тем же. Измеренный пик выделений GPU в обоих прогонах составил 686 437 828 байт. Профиль показывает сокращение числа выделений и освобождений на 12 530 операций каждого вида. Для оценки времени всего запроса использованы парные замеры без профилирования. [Счётчики трассы и хеши](bounded-spgemm-workspace-trace.json).

## Финальные замеры

В первой серии `apache` замедлился в двух порядках с 26,844 до 29,190 с и с 27,051 до 28,270 с. Для входа из 1 721 418 вершин требование превышает 1 МиБ, поэтому повторное использование не применяется. При сопоставлении кода оказалось, что изменились порядок выделения и время освобождения отдельного буфера. В `3323652` восстановлены прежние порядок и время жизни этой памяти. Связь между порядком выделения и различием во времени требует отдельного измерения. [Первая серия](bounded-spgemm-workspace-first-pairs.jsonl).

Финальная серия прошла 16 задач каталога и дополнительный `gson`, по две пары с обратным порядком запуска. Сумма медиан времени анализа по каталогу сократилась с **133,39 до 120,17 с**, или на **9,9%**. Проверены исходные количества пар и SHA графов и грамматик. На `apache` финальные результаты составили 26,925 → 28,744 с и 26,754 → 26,778 с. Медиана этого графа выросла на 0,92 с. [Полные парные результаты](bounded-spgemm-workspace-paired.jsonl) · [SHA](bounded-spgemm-workspace-tested-builds.json).

| Граф | Эталонных пар | Медиана базы, с | Медиана новой cuBool, с |
|---|---:|---:|---:|
| apache | 92 806 768 | 26,839 | 27,761 |
| jsonpath | 59 764 | 43,019 | 34,838 |
| avrora | 21 532 | 18,004 | 13,727 |
| jiaozi | 14 435 | 7,194 | 6,187 |
| atom | 6 | 0,173 | 0,157 |
| airflow | 91 350 | 0,250 | 0,253 |
| luindex | 9 677 | 11,176 | 11,133 |
| unigraph_3 | 52 471 840 | 9,345 | 9,377 |
| xz | 358 834 | 3,836 | 3,629 |
| xz_field_sensitive_alias | 205 164 | 1,370 | 1,311 |
| arch | 5 339 563 | 5,347 | 5,403 |
| django | 615 946 | 0,232 | 0,284 |
| generations | 12 | 0,170 | 0,176 |
| leela | 662 466 | 4,500 | 3,877 |
| nab_field_sensitive_alias | 262 566 | 1,729 | 1,859 |
| unigraph_1 | 376 578 | 0,205 | 0,197 |
| gson | 56 325 | 18,947 | 17,133 |

## Воспроизведение

Базовые `cfra` и `libcubool.so` сохранены из проверенной единой сборки до перекомпиляции. Команды выполнялись из корня проекта в WSL.

```bash
exp=experiments/2026-12-11-cfra-architecture
data=data/flpq-all/architecture-2026-12-11/bounded-spgemm-workspace
build=src/cfra/build-gpu-cuda124
lib=$build/cuBool/cubool
bash scripts/build-wsl-gpu.sh
python3 scripts/check-gpu-mxm-boundaries.py "$lib/libcubool.so" "$data/final/mxm-boundaries.json"
python3 scripts/check-cubool-mxm-pairs.py "$lib/libcubool.so" --gpu
python3 experiments/2026-12-01-java-profile/check-large-mxm-duplicates.py "$lib/libcubool.so" "$data/final/mxm-large.json"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$data/final/edge"
python3 "$exp/compare-unified-catalog.py" --baseline "$data/baseline/cfra" --candidate "$build/cfra" \
    --graphs apache jsonpath avrora jiaozi atom airflow luindex unigraph_3 xz xz_field_sensitive_alias arch django generations leela nab_field_sensitive_alias unigraph_1 gson --out "$data/final/paired"
python3 "$exp/run-cfra.py" compare --baseline . --baseline-library-dir "$data/baseline/cuBool/cubool" \
    --library-dir "$lib" --graphs jsonpath jiaozi avrora --pairs 1 --out "$data/final/exact-relations"
python3 "$exp/run-cfra.py" profile --candidate-only --library-dir "$data/baseline/cuBool/cubool" --graphs jiaozi --out "$data/base-profile"
python3 "$exp/run-cfra.py" profile --candidate-only --library-dir "$lib" --graphs jiaozi --out "$data/final/profile"
```
