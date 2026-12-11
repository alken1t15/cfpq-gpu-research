# Загрузка разреженных матриц и векторов в cuBool без предварительного заполнения

Эксперимент от 11 декабря 2026 года. База `5de42fe`, кандидат `2735dfb`. Вариант измерялся отдельно от эксперимента с асинхронными стадиями и отменён в общей сборке коммитом `b0a2364`.

## Гипотеза

`CudaMatrix::transferToDevice` создавал два вектора по размеру, затем полностью перезаписывал их готовыми смещениями и столбцами CSR. `CudaVector::build` делал то же с индексами. Конструирование по диапазону загружает готовые данные в новое выделение, пропуская отдельную инициализацию на CUDA. Объём передачи, сортировка координат, удаление дублей, аллокатор и интерфейсы матриц сохраняются. Ожидается два сэкономленных запуска CUDA на непустую матрицу и один на непустой вектор. Долю в полном запросе измеряем отдельно. [Реализация матрицы](../../src/cfra/cuBool/cubool/sources/cuda/cuda_matrix.cu) · [Реализация вектора](../../src/cfra/cuBool/cubool/sources/cuda/cuda_vector.cu).

## Сборка и методика

RTX 3060 Laptop, Intel i7-11370H, WSL2, CUDA 12.4, Release. Обычный CFRA-бинарник на штатном пути собран `scripts/build-wsl-gpu.sh`, SHA идентичен базовому. Раннер проверяет загружаемую библиотеку. Микробенчмарки `check-ordered-build.py` сравнивают `Matrix_Build` и материализацию отложенной вставки на пяти наборах координат. На каждый случай один прогрев и 11 измерений в каждом из четырёх запусков в порядке база, кандидат, кандидат, база. Проверка координат выполняется вне таймера.

На каталоге FLPQ_Data 6.0.0 и дополнительном `gson` две пары в обратных порядках без профилирования. `AnalysisTime` включает построение входных отношений, работу алгоритма и вызовы cuBool. Время подготовки файлов раннером и профилирование из сравнения исключены. Nsight Systems используется отдельно для сравнения вызовов и запусков CUDA.

## Корректность

По 10 точных пересборок векторов на каждой стороне с обычной и managed памятью, включая очистку, дубли и неупорядоченные индексы. Пройдены четыре запуска проверок построения и материализации CSR, проверки пустого CSR, 62 проверки транспонирования, 864 проверки MxM, 148 граничных конфигураций, 8 произведений с длинными строками, 48 проб примитивов и 60 случаев CFRA. [Проверка загрузки векторов](check-vector-upload.py).

В двух порядках совпали эталонные количества и хеши входов всех 16 задач и `gson`. Для `jsonpath`, `jiaozi` и `avrora` по две выгрузки свёрены с опубликованными координатами FLPQ_Data 6.0.0. [Точные пары](cuda-csr-upload-equivalence.json).

## Микробенчмарк

В ячейках медиана 22 измерений в миллисекундах, без прогрева. Упорядоченный, разреженный по строкам вход выиграл в обоих режимах. На двух входах с повторениями и разным порядком исходных пар кандидат в этой серии медленнее. Наблюдавшийся разброс и фоновая нагрузка на хосте ограничивают интерпретацию абсолютного времени. [Сырые замеры](cuda-csr-upload-microbench.json).

| Вход | Build, база → кандидат, мс | Материализация, база → кандидат, мс |
|---|---:|---:|
| Один элемент | 1,334 → 1,134 | 1,386 → 0,896 |
| Упорядоченные координаты | 1,286 → 0,918 | 1,589 → 1,174 |
| Диагональ | 2,709 → 2,320 | 3,820 → 3,128 |
| Повторы | 1,475 → 2,619 | 1,834 → 2,121 |
| Неупорядоченные координаты | 1,906 → 2,537 | 1,915 → 2,342 |

## Парные замеры каталога

| Граф | Эталонных пар | Медиана базы, с | Медиана кандидата, с |
|---|---:|---:|---:|
| atom | 6 | 0,331 | 0,458 |
| airflow | 91 350 | 0,713 | 0,490 |
| apache | 92 806 768 | 59,099 | 58,217 |
| luindex | 9 677 | 16,766 | 17,633 |
| unigraph_3 | 52 471 840 | 11,277 | 11,150 |
| xz | 358 834 | 7,317 | 6,078 |
| xz_field_sensitive_alias | 205 164 | 2,265 | 2,205 |
| arch | 5 339 563 | 8,799 | 7,417 |
| avrora | 21 532 | 17,380 | 14,994 |
| django | 615 946 | 0,225 | 0,213 |
| generations | 12 | 0,152 | 0,159 |
| jiaozi | 14 435 | 6,835 | 8,420 |
| jsonpath | 59 764 | 63,157 | 67,866 |
| leela | 662 466 | 7,321 | 6,247 |
| nab_field_sensitive_alias | 262 566 | 2,228 | 2,055 |
| unigraph_1 | 376 578 | 0,246 | 0,250 |
| gson | 56 325 | 29,503 | 28,517 |

Сумма медиан 16 задач составила 204,11 → 203,85 с (−0,13%). `arch`, `avrora` и `leela` быстрее в обеих парах. На `jsonpath` 54,993 → 67,466 и 71,322 → 68,266 с. Времена сильно зависят от повтора, поэтому этот эксперимент не подтверждает общего ускорения. [Сырые парные результаты](cuda-csr-upload-paired.jsonl) · [SHA файлов](cuda-csr-upload-builds.json).

## Трассы

Число запусков CUDA на `jiaozi` снизилось с 135 567 до 133 203, на `avrora` с 273 194 до 266 914. Разницу в 2 364 и 6 280 запусков полностью объясняют ядра предварительной инициализации. Число вызовов `cudaStreamSynchronize` уменьшилось на столько же. Число операций MxM и все объёмы копирований совпали. В частности, осталось 12 531 и 61 404 чтения по 36 байт соответственно. Цифры относятся ко всему процессу в Nsight. Парные оценки времени получены без Nsight. [Счётчики трасс](cuda-csr-upload-traces.json).

Правка убирает лишнюю работу в `Build`. На полном каталоге этот эффект не дал устойчивого общего выигрыша. Исходники CFRA и cuBool после отмены совпадают с `5de42fe`. При штатной пересборке совпал SHA `cfra`, а SHA `libcubool.so` отличался. В штатный каталог возвращена исходная измеренная библиотека `cdd8f135…`, её побайтовое совпадение проверено через `cmp`.

## Воспроизведение

Запуски из корня проекта в WSL. До обновления штатной сборки базовые бинарник и библиотека сохранены в каталоге первого эксперимента. Файл проверки векторов выполнялся в локальной копии и сохранён вместе с протоколом.

```bash
exp=experiments/2026-12-11-cfra-architecture
base=data/flpq-all/architecture-2026-12-11/cuda-intermediate-waits/baseline
out=data/flpq-all/architecture-2026-12-11/cuda-csr-upload
build=src/cfra/build-gpu-cuda124
base_lib=$base/cuBool/cubool/libcubool.so
trial_lib=$build/cuBool/cubool/libcubool.so
bash scripts/build-wsl-gpu.sh
python3 "$exp/check-vector-upload.py" "$base_lib"
python3 "$exp/check-vector-upload.py" "$trial_lib"
python3 "$exp/check-ordered-build.py" "$out" "$base_lib" materialization-base1.jsonl
python3 "$exp/check-ordered-build.py" "$out" "$trial_lib" materialization-trial1.jsonl
python3 "$exp/check-ordered-build.py" "$out" "$trial_lib" materialization-trial2.jsonl
python3 "$exp/check-ordered-build.py" "$out" "$base_lib" materialization-base2.jsonl
python3 "$exp/check-empty-csr.py" "$trial_lib"
python3 "$exp/check-transpose.py" "$trial_lib"
python3 scripts/check-gpu-mxm-boundaries.py "$trial_lib" "$out/mxm-boundaries.json"
python3 scripts/check-cubool-mxm-pairs.py "$trial_lib" --gpu
python3 experiments/2026-12-01-java-profile/check-large-mxm-duplicates.py "$trial_lib" "$out/mxm-large.json"
python3 scripts/probe-matrix-primitives.py "$trial_lib" --gpu --difference-boundaries --disjoint-union
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$out/edge"
python3 "$exp/compare-unified-catalog.py" --baseline "$base/cfra" --candidate "$build/cfra" --out "$out/paired"
python3 "$exp/run-cfra.py" compare --baseline . --baseline-library-dir "$(dirname "$base_lib")" \
    --library-dir "$(dirname "$trial_lib")" --graphs jsonpath jiaozi avrora --pairs 1 --out "$out/exact-relations"
python3 "$exp/run-cfra.py" profile --candidate-only --library-dir "$(dirname "$trial_lib")" \
    --graphs jiaozi avrora --out "$out/profile"
```
