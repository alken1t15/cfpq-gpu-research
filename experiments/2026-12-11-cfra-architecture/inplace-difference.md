# Структурная разность с передачей исходного CSR

Эксперимент 11 декабря 2026 года, CUDA-only cuBool 1.0.0, RTX 3060 Laptop в WSL2, CUDA 12.4, Release. Сравнение использовало две версии CFRA и один файл cuBool. В базе выход структурной разности выделялся отдельно. В кандидате матрица результата совпадает с левым операндом. SHA исходников и объектов записаны в манифестах. [Сборка библиотеки](inplace-difference-library-builds.json) · [SHA сравнения](inplace-difference-paired-builds.json).

## Основание и корректность

На трассе `jsonpath` в 18 620 из 18 666 вызовов структурной разности ни одна пара не удалялась. Поскольку `C = A ∖ B` является подмножеством `A`, равенство `nnz(C) = nnz(A)` доказывает совпадение координат. cuBool переиспользует этот факт после подсчёта строк. Если выход совпадает с `A`, размер результата равен размеру исходной структуры и можно сразу вернуть её. Для нового результата и прочих случаев сохраняется вычисление CSR. CFRA передаёт владение от временной матрицы к дельте после успешной разности. Это устраняет создание отдельной матрицы результата и не даёт одному дескриптору оказаться в двух хранилищах. [Счётчики трассы](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cfra-name-pop-delta/experiments/2026-12-11-cfra-architecture/name-pop-delta-difference.json).

На обеих версиях библиотеки прошли 48/48 проверок примитивов. Есть непересекающиеся непустые операнды, частичное и полное удаление, алиасы обоих входов и прямоугольные матрицы. Пройдены 54 проверки CFRA для Base, Incremental и Lazy. Ограничения размеров прямоугольных матриц и сохранение выхода при ошибке проверены отдельно.

## Результаты

В таблице время анализа нового процесса без профилировщика. В каждой из двух пар порядок вариантов менялся. Экспорт координат выполнялся после таймера. На `jsonpath` и `apache` выигрыш получен в обеих парах. На `avrora` результаты разнонаправленные. Все 12 выгрузок, включая 92 806 768 пар на `apache`, совпали с координатами опубликованных матриц FLPQ_Data 6.0.0. Для `apache` использовался потоковый валидатор `verify-large-cfra-relation.py` с NumPy, который проверяет порядок и уникальность официальных координат и сравнивает SHA256 бинарных последовательностей. [Замеры](inplace-difference-relations.jsonl) · [Сверка jsonpath и avrora](inplace-difference-equivalence.json) · [Сверка apache](inplace-difference-apache-equivalence.json).

| Граф | Пар | База → кандидат, с, первый порядок | База → кандидат, с, обратный порядок |
|---|---:|---:|---:|
| jsonpath | 59 764 | 43,628 → 38,769 | 42,784 → 41,370 |
| apache | 92 806 768 | 39,607 → 33,678 | 37,350 → 35,821 |
| avrora | 21 532 | 24,933 → 30,832 | 25,006 → 19,767 |

Один контрольный проход всей сборки подтвердил эталонные количества пар на 16 из 16 входов с проверкой SHA графов и грамматик. Вариант ускоряет `jsonpath` и `apache` в двух проведённых парах. Результаты `avrora` в разных порядках ограничивают вывод об общем ускорении. [Каталог](inplace-difference-catalog.jsonl) · [SHA сборки каталога](inplace-difference-catalog-builds.json).
Локальный запуск `bash build/gpu-cfra-inplace-difference/run-cfra --algo incremental --grammar ... --graph ...` подключает проверенную библиотеку этой ветки.
## Проверка механизма на трассе

На `jsonpath` в обеих трассах зарегистрировано 18 666 вызовов API разности и 17 592 вызова ядра подсчёта строк. Число запусков ядра заполнения CSR сократилось с 17 592 до 46. Оно учитывалось по имени `SpVectorEWiseMultInverted::launch<true>` в `CUPTI_ACTIVITY_KIND_KERNEL`. Число `cudaMalloc` и `cudaFree` сократилось на 19 694 каждого вида. Суммарный хостовый интервал API разности сократился с 11,784 до 6,260 с с инструментированием. Замеры времени всего анализа с профилировщиком варьировались. Для оценки времени запроса использованы парные запуски выше. [Счётчики трасс](inplace-difference-trace.json) · [Манифест кандидата](inplace-difference-trace-builds.json) · [Результат профиля](inplace-difference-profile.jsonl).
## Воспроизведение

```bash
exp=experiments/2026-12-11-cfra-architecture
data=data/flpq-all/architecture-2026-12-11/inplace-difference
base=build/gpu-cubool-checked-axes/cuBool/cubool
trial=build/gpu-cubool-inplace-difference
solver=build/gpu-cfra-inplace-difference
python3 "$exp/rebuild-primitive.py" ewisemult_inverted --baseline-dir "$base" "$trial"
python3 scripts/probe-matrix-primitives.py "$trial/libcubool.so" --gpu --difference-boundaries --disjoint-union
python3 "$exp/check-difference-dimensions.py" "$trial/libcubool.so"
python3 "$exp/run-cfra.py" build --out "$solver"
python3 scripts/check-edge-cases.py --gpu-build "$solver" --library-dir "$trial" --out "$data/edge"
python3 "$exp/run-cfra.py" compare --baseline ../cubool-checked-axes-src --library-dir "$trial" --graphs jsonpath apache avrora --pairs 2 --out "$data/relations"
python3 "$exp/run-cfra.py" catalog --binary "$solver/cfra" --library-dir "$trial" --out "$data/catalog"
python3 "$exp/run-cfra.py" profile --candidate-only --library-dir "$trial" --graphs jsonpath --out "$data/profile"
```
