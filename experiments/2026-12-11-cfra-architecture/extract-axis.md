# Извлечение строки и столбца cuBool

Проверены публичные `cuBool_Matrix_ExtractRow` и `cuBool_Matrix_ExtractCol` на матрицах `2×3`. По контракту длины выходных векторов равны соответственно 3 и 2. При длине выхода 1 базовая Sequential-библиотека возвращала успех и заменяла длину выходного вектора на 3 или 2. Для новой пустой матрицы той же формы базовая Sequential завершалась сигналом `SIGSEGV` при извлечении строки или столбца. Смещения CSR новой матрицы ещё отсутствуют.

Длину выхода проверяет общий уровень `Vector` до чтения матрицы и применения отложенных вставок. CUDA и Sequential возвращают пустой вектор прежней длины при отсутствии элементов в исходной матрице. У кандидата проверено, что ранее записанный или отложенный элемент выхода удаляется в этом случае. При несовместимой длине ранее отложенный элемент выхода сохраняется.

Базовая библиотека CUDA — `build/gpu-cubool-validated-primitives/cuBool/cubool/libcubool.so`. База Sequential — `/tmp/cfra-transpose-sequential-1211`. Кандидаты используют прежние объекты сборки с заменой общей реализации `Vector` и соответствующего бэкенда. [Команды сборки CUDA](extract-axis-cuda-builds.json) · [Команды сборки Sequential](extract-axis-sequential-builds.json).

Из каталога рабочего дерева в WSL.

```bash
exp=experiments/2026-12-11-cfra-architecture
base=build/gpu-cubool-validated-primitives/cuBool/cubool
trial=build/gpu-cubool-extract-axis
python3 "$exp/rebuild-primitive.py" extract-axis --baseline-dir "$base" "$trial"
for testcase in dimensions empty-row empty-col; do
    python3 "$exp/check-extract-axis.py" "$base/libcubool.so" --case "$testcase" --reproduce
    python3 "$exp/check-extract-axis.py" "$trial/libcubool.so" --case "$testcase"
done
```

В старой CUDA при попытке извлечь строку новой пустой матрицы API возвращал ошибку, а для столбца — успех и вектор длины 0. Оба бэкенда принимали выход длины 1 и меняли его размер при чтении непустого входа. На исправленных версиях пустая строка даёт вектор длины 3, пустой столбец — длины 2, а несовместимые выходы отклоняются с сохранением ожидающего элемента. На каждом бэкенде прошли 12 малых проверок примитивов и 4 проверки точных координат редукций и извлечения на разреженной матрице 2 000 × 4 000.

В ходе воспроизведения исходная Sequential завершалась с кодом 139 в двух отдельных процессах. Для проверки исправленной Sequential использовалась опция `--cpu`. Последний вспомогательный запуск общего набора тестов CUDA сначала получил лишний символ возврата каретки в пути библиотеки. Прямой повтор `python3 tmp/cubool-other-primitives.py build/gpu-cubool-extract-axis/libcubool.so` прошёл успешно.
