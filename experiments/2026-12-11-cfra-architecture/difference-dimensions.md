# Проверка размеров структурной разности cuBool

11 декабря 2026 года. База CUDA — `gpu-cubool-validated-primitives`, cuBool SHA256 `90d57d55e335e37b3d466be6c4914e40b0d288d15a1f427d95a23c816d1906af`. База Sequential — локальная сборка `/tmp/cfra-transpose-sequential-1211`. Кандидаты заменяют только объект `sources/core/matrix.cpp.o`. [Команды сборки CUDA](difference-dimensions-builds.json).

## Воспроизведение

В публичный `cuBool_Matrix_EWiseMulInverted` передали пустые входы `2×3` и `2×5`, выход `2×5`. Обе базовые библиотеки вернули успех. Общая обвязка брала число столбцов из маски и сравнивала его с числом столбцов той же маски. Исправление берёт ширину левого операнда и проверяет оба входа и выход до материализации отложенных вставок.

Кандидаты возвращают общий код ошибки 1, предусмотренный действующим поведением C API. Внутренний тип ошибки — `InvalidArgument`. Общая обвязка C API ловит `cubool::Error`, а `InvalidArgument` попадает в обработчик `std::exception`. Систему кодов возврата этот эксперимент не меняет.

```bash
exp=experiments/2026-12-11-cfra-architecture
base=build/gpu-cubool-validated-primitives/cuBool/cubool
trial=build/gpu-cubool-difference-dimensions
python3 "$exp/check-difference-dimensions.py" "$base/libcubool.so" --reproduce
python3 "$exp/rebuild-primitive.py" transpose --core-only --baseline-dir "$base" "$trial"
python3 "$exp/check-difference-dimensions.py" "$trial/libcubool.so"
python3 scripts/probe-matrix-primitives.py "$trial/libcubool.so" --gpu --difference-boundaries --disjoint-union
```

Для Sequential использован тот же тест с `--cpu` и соответствующей библиотекой. На обоих бэкендах проверено отклонение несовместимых строк, столбцов и выхода, сохранение отложенной вставки в выходе после ошибки и точные координаты разности на допустимых прямоугольных матрицах. CUDA дополнительно прошла 44/44 проверки матричных примитивов. Проверка каталога через `run-cfra.py catalog --binary build/gpu-cubool-validated-primitives/cfra --library-dir build/gpu-cubool-difference-dimensions` прошла 16/16. SHA256 исполняемого файла, графов и грамматик совпали с каталогом базы. [Команды сборки Sequential](difference-dimensions-sequential-builds.json) · [Результаты каталога](difference-dimensions-catalog.jsonl) · [Манифест](difference-dimensions-catalog-builds.json).

## Остальные операции

По 12 контрольных сценариев на CUDA и Sequential прошли по точным координатам: MxV, VxM, извлечение строки, столбца, подматрицы и под-вектора, обычная и транспонированная редукция в вектор, редукция в матрицу, объединение и пересечение векторов, произведение Кронекера. Это малые прямоугольные входы с ожидающими вставками. Полный набор библиотечных тестов и исчерпывающая проверка граничных размеров для всех векторных примитивов остаются за пределами этого прогона.

Дополнительно на каждом бэкенде прошли 4 проверки на разреженном прямоугольном входе 2 000 × 4 000 с точным сравнением индексов. Первый запуск тестов библиотеки с лимитом 40 с на группу завершил 7 из 11 групп на каждом бэкенде. Для редукций, извлечения строк и столбцов, объединения и пересечения матриц потребовалось больше времени. [Статусы первого запуска](difference-dimensions-library-tests.tsv).
