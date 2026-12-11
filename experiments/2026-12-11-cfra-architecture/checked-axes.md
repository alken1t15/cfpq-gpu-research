# Контроль cuBool после исправлений размеров и пустых входов

11 декабря 2026 года. Ветка `research/cubool-checked-axes`, исходники `7e334b0`. Использована проверенная CUDA-сборка из ветки `research/cubool-validated-primitives` как база. Обе правки воспроизведены и проверены раздельно, затем объединены.

- У разности теперь проверяется совместимость числа столбцов с левым операндом. [Минимальный пример и отдельный контроль каталога](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-difference-dimensions/experiments/2026-12-11-cfra-architecture/difference-dimensions.md).
- При извлечении строки или столбца проверяется длина вектора. Пустая матрица даёт пустой результат требуемой длины. [Минимальные примеры для CUDA и Sequential](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-extract-axis/experiments/2026-12-11-cfra-architecture/extract-axis.md).

## Условия эксперимента

В WSL2 созданы две библиотеки из проверенных объектных файлов. CUDA использует базу `gpu-cubool-validated-primitives`, Sequential — `/tmp/cfra-transpose-sequential-1211`. При линковке заменены `core/matrix.cpp.o`, `core/vector.cpp.o` и реализация вектора соответствующего бэкенда. Группы тестов GoogleTest проверялись параллельно на обоих бэкендах, таймеры включают генерацию случайных данных и проверку эталонов. Для проверки полного запроса CFRA отдельно собирается с нуля на CUDA 12.4, RTX 3060 Laptop GPU, Release, `sm_86`, Sequential отключён.

```bash
CFRA_BUILD_DIR=/mnt/d/semen_task_avtomat/build/gpu-cubool-checked-axes bash scripts/build-wsl-gpu.sh
```

Для извлечения отдельно проверены выходные векторы с ожидающей записью и уже материализованным элементом. В случае ошибки существующее значение сохраняется. При чтении из пустой матрицы имеющееся значение должно исчезнуть. [Тест размеров разности](check-difference-dimensions.py) · [Тест извлечения](check-extract-axis.py).

## Штатные тесты

Оригинальные тесты из `src/cfra/cuBool/cubool/tests` собраны под WSL с `g++-13 -O2 -pthread` и GoogleTest из проекта. Каждая группа запускалась отдельно с пределом 600 с, а загрузка каждой библиотеки проверялась через `ldd`. Использовались фильтры `*-*Fallback:*Managed` для CUDA и `*Fallback` для Sequential. В каждом случае прошли 33 из 33 тестов. [Статусы, имена тестов и SHA256](checked-axes-library-tests.json).

Проверены редукция, подматрица, извлечение строк и столбцов, произведение Кронекера, матричные объединение и пересечение, MxV, VxM, объединение и пересечение векторов и извлечение подвектора. В каждой группе три размера входов. При первом запуске с лимитом 40 с на группу на предыдущей версии четыре группы на каждом бэкенде завершались по таймауту. В повторной серии на объединённой библиотеке прошли и эти группы. Из-за случайных входов и накладных расходов генератора длительности тестов нельзя интерпретировать как время операций CUDA.

## Чистая сборка и графы

Для контрольного каталога применялся `run-cfra.py catalog --binary build/gpu-cubool-checked-axes/cfra --library-dir build/gpu-cubool-checked-axes/cuBool/cubool --out data/flpq-all/architecture-2026-12-11/checked-axes/catalog`. На 16 из 16 входов совпало эталонное число пар, SHA256 нормализованных графов и грамматик совпали с базовым запуском. На `jsonpath` зарегистрировано 45,437 с анализа и 46,202 с полного запуска. Это один контрольный запуск. [Каталог](checked-axes-catalog.jsonl) · [SHA256 сборки](checked-axes-builds.json).

В чистой сборке пройдены 864 сравнения булева умножения, 142 граничных конфигурации, 62 проверки транспонирования, 12 проверок пустого CSR и 54 проверки сценариев Base, Incremental и Lazy. Скрипт `scripts/probe-matrix-primitives.py --gpu --difference-boundaries --disjoint-union` из основного дерева включает три дополнительные проверки разреженного объединения и прошёл 47/47.

Также прошли 8/8 тестов длинных строк SpGEMM и 33/33 расширенных теста с полным охватом столбцов прямоугольных матриц. [Результаты расширенной серии](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cubool-primitive-tests/experiments/2026-12-11-cfra-architecture/primitive-test-coverage.md).

В отдельной паре `compare-libraries.py` из ветки `research/cubool-private-pool` запускал один диагностический бинарник CFRA с двумя версиями cuBool, пул выключен. Для `jsonpath` обе стороны сошлись за 90 итераций. Обе выгрузки совпали побайтово и сверены по всем 59 764 координатам с опубликованной матрицей FLPQ_Data 6.0.0. Время анализа в паре база → исправленная библиотека составило 50,756 → 49,952 с. Исправленная версия запускалась первой. По этой одной паре нельзя установить устойчивое ускорение. [Пара](checked-axes-jsonpath.jsonl) · [Манифест](checked-axes-jsonpath-builds.json) · [Сверка с results.mtx](checked-axes-jsonpath-equivalence.json).
