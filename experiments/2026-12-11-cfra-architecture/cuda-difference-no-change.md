# Ранний возврат из CUDA-разности без префиксной суммы

База от 11 декабря 2026 года, исходники `dda531f`. Кандидат `0a709aa`. CUDA 12.4, RTX 3060 Laptop, WSL2, Release.

## Гипотеза

При `A ← A \ B` исходный CSR уже сохраняется, если разность не удаляет пары. База узнаёт это после подсчёта размеров строк, префиксной суммы смещений и считывания итогового размера. В диагностике `jsonpath` 5,388 из 5,459 с внутри вызовов разности пришлось на вызовы с непустой маской без удалений. [Замеры исходного поведения](delta-overlap.md).

Кандидат в том же CUDA-проходе записывает размеры строк и складывает число удалённых пар в дополнительную ячейку массива смещений. Атомарное сложение выполняется один раз на строку с удалениями. После одного чтения счётчика ноль позволяет вернуть исходный CSR. При изменении из исходного размера вычитается число удалений, дополнительная ячейка исключается из массива префиксной суммы. Если удалены все пары, размеры строк уже нулевые. Для отдельного выхода используется прежний путь. [Реализация кандидата](https://github.com/alken1t15/cfpq-gpu-research/blob/0a709aa/src/cfra/cuBool/cubool/sources/cuda/kernels/spewisemultinverted.cuh) · [Атомарные операции CUDA 12.4](https://docs.nvidia.com/cuda/archive/12.4.0/cuda-c-programming-guide/index.html#arithmetic-functions).

## Методика

Перед сборкой сохранены базовые `cfra` и `libcubool.so`. Бинарники базы и кандидата побайтово совпадают. Раннер проверяет путь загрузки библиотек и переключает порядок запусков. Время анализа берётся из обычного CFRA без Nsight. Пара профилей `jsonpath` снимается отдельно, одним диагностическим бинарником.

## Корректность

Пройдены 54 теста примитивов на каждой стороне, включая непересекающиеся матрицы, частичное пересечение, удаление всех пар, частичный последний блок и запись в операнд. Кандидат правильно обработал прямоугольные матрицы и отклонил несовместимые размеры. Пройдены 60 сценариев CFRA.

## Парные замеры

На всех 16 входах и дополнительном `gson` совпали хеши входов и эталонные количества. Шесть выгрузок на `jsonpath`, `jiaozi` и `avrora` совпали с координатами опубликованных матриц FLPQ_Data. Медианы отражают по два замера с обратным порядком запуска. Сумма медиан 16 задач составила 161,43 → 153,62 с (−4,84%). [Полные замеры](cuda-difference-no-change-paired.jsonl) · [SHA](cuda-difference-no-change-builds.json) · [Точные пары](cuda-difference-no-change-equivalence.json).

| Граф | Эталонных пар | Медиана базы, с | Медиана кандидата, с |
|---|---:|---:|---:|
| jsonpath | 59 764 | 39,513 | 31,336 |
| avrora | 21 532 | 15,779 | 17,194 |
| jiaozi | 14 435 | 9,524 | 8,184 |
| unigraph_3 | 52 471 840 | 10,612 | 10,561 |
| apache | 92 806 768 | 46,807 | 46,464 |
| arch | 5 339 563 | 6,740 | 6,475 |
| luindex | 9 677 | 12,495 | 12,471 |
| gson | 56 325 | 22,124 | 22,617 |
| atom | 6 | 0,311 | 0,383 |
| airflow | 91 350 | 0,347 | 0,472 |
| xz | 358 834 | 7,104 | 6,854 |
| xz_field_sensitive_alias | 205 164 | 2,465 | 2,841 |
| django | 615 946 | 0,344 | 0,339 |
| generations | 12 | 0,243 | 0,255 |
| leela | 662 466 | 6,649 | 7,371 |
| nab_field_sensitive_alias | 262 566 | 2,235 | 2,170 |
| unigraph_1 | 376 578 | 0,263 | 0,248 |

## Что подтверждает трасса

На `jsonpath` обе версии сделали 18 666 вызовов разности, по 17 592 запуска ядра подсчёта и 46 запусков заполнения. Число сканирований за анализ уменьшилось с 53 862 до 36 316. Разница 17 546 совпадает с числом вызовов без удалений при непустой маске в независимом замере. Исключено 35 092 запуска ядер сканирования, по 17 546 выделений и освобождений и 17 546 вызовов `cudaStreamSynchronize`. Количество и объём копирований GPU → CPU совпали. Время вызовов разности под Nsight снизилось с 5,837 до 4,455 с. В той же трассе время вызовов MxM выросло. Для оценки времени всего запроса использованы парные запуски без профилирования. [Счётчики трасс](cuda-difference-no-change-traces.json) · [Независимые замеры пересечений](delta-overlap.md).

## Микробенчмарк разности с записью в левый операнд

Порядок сеансов база, кандидат, кандидат, база. В каждой ячейке медиана 22 измерений. Из времени исключены подготовка и копирование входа. Таймер ждёт завершения CUDA после операции. Сверены все выходные координаты. [Скрипт](bench-inplace-difference.py) · [Сырые замеры](cuda-difference-no-change-micro.json).

| Структура входа | Пересечение | База, мс | Кандидат, мс |
|---|---|---:|---:|
| 185 421 строка, 4 пары в каждой 32-й строке | Нет | 0,2020 | 0,1100 |
| 185 421 строка, 4 пары в каждой 32-й строке | Половина пар | 0,8962 | 0,7058 |
| 185 421 строка, 4 пары в каждой 32-й строке | Все пары | 0,1986 | 0,1227 |
| 32 768 строк, 16 пар в каждой строке | Нет | 0,2044 | 0,1240 |
| 32 768 строк, 16 пар в каждой строке | Половина пар | 1,1471 | 0,8101 |
| 32 768 строк, 16 пар в каждой строке | Все пары | 0,3888 | 0,3771 |

## Контрольные повторы и выбор рабочей сборки

В отдельной серии медиана `jsonpath` составила 46,860 → 46,119 с, `jiaozi` 10,375 → 10,104 с. На `jsonpath` скорость выросла в трёх из четырёх обычных пар, на `jiaozi` во всех четырёх. На `leela` и `xz_field_sensitive_alias` замедление первой серии по медиане не повторилось. [Полные повторные замеры](cuda-difference-no-change-repeats.json).

На `avrora` повторная медиана выросла с 21,786 до 23,928 с. Все 9 038 вызовов разности этой задачи используют отдельный выход, поэтому изменённый проход подсчёта удалений здесь не включается. Две пары с одной и той же исходной библиотекой дали 23,868 → 22,753 и 21,906 → 23,645 с. Эти повторы показывают разброс времени, причину замедления всей программы они не устанавливают. [Проверка совпадения указателей](check-difference-alias-profile.py).

На `airflow` время анализа выросло в четырёх обычных парах. Изменение медианы составило +0,125 с в каталоге и +0,083 с в повторной серии. В отдельной серии с таймерами вызовов медиана разности увеличилась с 9,60 до 11,72 мс, а медиана всего анализа составила 0,340 → 0,324 с. В проверке с одной библиотекой времена разошлись на 0,014 и 0,052 с. Влияние правки на время запроса `airflow` требует дополнительной проверки.

Кандидат оставлен в едином штатном каталоге `src/cfra/build-gpu-cuda124`. Решение основано на сокращении работы в Nsight, выигрышах микробенчмарка и сумме медиан полного каталога. Подтверждены SHA `cfra` и `libcubool.so`, путь загрузки через `ldd` и контрольное отношение.

## Воспроизведение

Из корня проекта в WSL. До обновления в `$out/baseline` сохранены бинарник и библиотека в обычной структуре сборки.

```bash
exp=experiments/2026-12-11-cfra-architecture
out=data/flpq-all/architecture-2026-12-11/cuda-difference-no-change
build=src/cfra/build-gpu-cuda124
lib=$build/cuBool/cubool
base_lib=$out/baseline/cuBool/cubool
bash scripts/build-wsl-gpu.sh
python3 scripts/probe-matrix-primitives.py "$base_lib/libcubool.so" --gpu --difference-boundaries --disjoint-union
python3 scripts/probe-matrix-primitives.py "$lib/libcubool.so" --gpu --difference-boundaries --disjoint-union
python3 "$exp/check-difference-dimensions.py" "$lib/libcubool.so"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge"
python3 "$exp/compare-unified-catalog.py" --baseline "$out/baseline/cfra" --candidate "$build/cfra" \
    --graphs jsonpath avrora jiaozi unigraph_3 apache arch luindex gson atom airflow xz xz_field_sensitive_alias django generations leela nab_field_sensitive_alias unigraph_1 \
    --out "$out/paired"
python3 "$exp/run-cfra.py" compare --baseline . --baseline-library-dir "$base_lib" \
    --library-dir "$lib" --graphs jsonpath jiaozi avrora --pairs 1 --out "$out/exact-relations"
python3 "$exp/run-cfra.py" profile --baseline . --baseline-library-dir "$base_lib" \
    --library-dir "$lib" --graphs jsonpath --pairs 1 --out "$out/profile"
python3 "$exp/bench-inplace-difference.py" "$base_lib/libcubool.so" "$out/micro-base1.jsonl"
python3 "$exp/bench-inplace-difference.py" "$lib/libcubool.so" "$out/micro-trial1.jsonl"
python3 "$exp/bench-inplace-difference.py" "$lib/libcubool.so" "$out/micro-trial2.jsonl"
python3 "$exp/bench-inplace-difference.py" "$base_lib/libcubool.so" "$out/micro-base2.jsonl"
python3 "$exp/compare-unified-catalog.py" --baseline "$out/baseline/cfra" --candidate "$build/cfra" \
    --graphs avrora jsonpath jiaozi --out "$out/repeat"
python3 "$exp/compare-unified-catalog.py" --baseline "$out/baseline/cfra" --candidate "$out/baseline/cfra" \
    --graphs avrora --out "$out/aa-avrora"
python3 "$exp/compare-unified-catalog.py" --baseline "$out/baseline/cfra" --candidate "$build/cfra" \
    --candidate-library-dir "$out/candidate" --graphs leela xz_field_sensitive_alias airflow --out "$out/repeat-mixed"
python3 "$exp/compare-unified-catalog.py" --baseline "$out/baseline/cfra" --candidate "$out/baseline/cfra" \
    --graphs airflow --out "$out/aa-airflow"
python3 "$exp/check-difference-alias-profile.py"
python3 "$exp/check-airflow-difference-time.py"
```

Для повторов с сохранённой библиотекой файл кандидата находится в `$out/candidate/libcubool.so` с тем же SHA. Замер `airflow` использует таймер `$out/profile/cubool-timer.so`, который собрал раннер Nsight.
