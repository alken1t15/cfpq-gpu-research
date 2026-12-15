# Проверка CUDA-бэкенда и работы на CPU внутри cuBool

11 декабря 2026 года. Проверена единая Release-сборка CFRA на RTX 3060 Laptop в Linux с CUDA 12.4. Исходники перед проверкой `708ddda`. Исполняемый файл `src/cfra/build-gpu-cuda124/cfra` имеет SHA256 `ea801ad5341e8da40b341403f7ae20e3c1050f3affcf2f6e58ea86f67a9d83ed`, библиотека `cdd8f135b8a5d3e247b58db75ffc5544d9804cfe748467899073325429b360d7`. Две трассы используют этот же файл библиотеки. [Счётчики трасс и входов](cuda-backend-audit.json).

## Как выбирается бэкенд

В рабочем каталоге CMake заданы `CUBOOL_WITH_CUDA=ON` и `CUBOOL_WITH_SEQUENTIAL=OFF`. `ldd` разрешил `libcubool.so` из `src/cfra/build-gpu-cuda124/cuBool/cubool`. В таблице символов есть `CudaBackend::createMatrix` и `CudaMatrix::multiply`. Выбор между CUDA и Sequential в исходниках происходит на стадии `Library::initialize`. Вариант Sequential компилируется только при `CUBOOL_WITH_SEQUENTIAL`. После выбора `CudaBackend` создаёт `CudaMatrix`, а обвязка `Matrix` передаёт вызовы этому объекту. Для `MxM` он запускает CUDA SpGEMM, для объединения и разности используются CUDA-ядра. [Инициализация](../../src/cfra/cuBool/cubool/sources/core/library.cpp) · [Создание матрицы](../../src/cfra/cuBool/cubool/sources/cuda/cuda_backend.cu) · [Обвязка матриц](../../src/cfra/cuBool/cubool/sources/core/matrix.cpp).

Контроль на входе `name_projection_nested` дал одну эталонную пару в обычном режиме. С теми же входами `--cpu` завершился ошибкой инициализации с кодом выхода 1. При `CUDA_VISIBLE_DEVICES=-1` и обычных аргументах наблюдалась та же ошибка. Рабочая сборка без CUDA завершает запуск на инициализации.

## Что делает CPU

- CFRA читает граф и разворачивает грамматику до начала `AnalysisTime`. Внутри этого таймера выполняются сборка входных отношений, управление итерациями, проверка правил, условие остановки и вызовы cuBool. [Точка входа](../../src/cfra/src/main.cpp) · [Вычисление замыкания](../../src/cfra/src/incremental_algo/incremental_algo.cpp).
- `CudaMatrix::build` строит CSR из входных координат на CPU. При необходимости сортировка столбцов и удаление повторов выполняются в `DataUtils::buildFromData`. Готовый CSR копируется на GPU. `Matrix::commitCache` может вызвать этот же путь перед матричной операцией, если есть накопленные `SetElement`. [Построение и передача](../../src/cfra/cuBool/cubool/sources/cuda/cuda_matrix.cu) · [Сортировка и уплотнение](../../src/cfra/cuBool/cubool/sources/utils/data_utils.cpp).
- `CudaMatrix::extract` переносит смещения CSR и столбцы на хост, затем там восстанавливает пары координат. На `avrora` этот вызов используется внутренними фильтрами CFRA. [Извлечение](../../src/cfra/cuBool/cubool/sources/cuda/cuda_matrix.cu) · [Фильтры](../../src/cfra/src/incremental_algo/incremental_algo.cpp).
- При SpGEMM CUDA вычисляет оценки размеров строк и счётчики групп. CPU читает девять 32-битных счётчиков, вычисляет смещения групп и выбирает запуски ядер. После префиксной суммы CPU читает размер выходного CSR для выделения столбцов. В трассах число чтений по 36 байт совпадает с числом MxM. [Подсчёт строк](../../src/cfra/cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h) · [Выделение результата](../../src/cfra/cuBool/deps/nsparse-um/include/nsparse/detail/fill_nz.h).

## Трассы

Обе трассы Nsight Systems используют инструментированный `Incremental`, с диагностикой CUDA API и NVTX. Они предназначены для атрибуции затрат. В обоих случаях получено эталонное число стартовых пар. В базе SQLite зарегистрированы CUDA-ядра подсчёта и записи произведения, разности и объединения непересекающихся отношений.

| Измерение | jiaozi | avrora |
|---|---:|---:|
| Стартовых пар | 14 435 | 21 532 |
| Вызовов MxM | 12 531 | 61 404 |
| Чтений GPU → CPU по 36 байт | 12 531 | 61 404 |
| Всех копирований GPU → CPU | 29 527 | 82 432 |
| Активность копирования GPU → CPU, с | 0,058 | 0,356 |
| Вызовов cudaStreamSynchronize | 106 075 | 240 571 |
| Сумма интервалов cudaStreamSynchronize, с | 2,350 | 4,181 |
| Вызовов Matrix_Build | 1 181 | 3 140 |
| Сумма интервалов Matrix_Build, с | 0,618 | 0,985 |
| Вызовов Matrix_ExtractPairs | 0 | 46 |
| Сумма интервалов Matrix_ExtractPairs, с | 0 | 0,063 |

Интервалы API могут включать ожидание ранее запущенных ядер, а копирования и вызовы API учитываются на разных уровнях трассы. Эти значения не дают разложения общего времени на независимые затраты. Отдельная доля собственно вычислений CPU в `Matrix_Build` пока не измерена. Следующий измеримый резерв — разделить время формирования CSR на CPU, выделений и передачи, а внутри MxM измерить каждую точку ожидания метаданных. Переход на CPU-бэкенд исключён для проверенного файла библиотеки.

## Воспроизведение

```bash
build=src/cfra/build-gpu-cuda124
input=data/flpq-all/architecture-2026-12-11/bounded-spgemm-workspace/final/edge/name_projection_nested
exp=experiments/2026-12-11-cfra-architecture
unset LD_LIBRARY_PATH LD_PRELOAD
ldd "$build/cfra"
"$build/cfra" --graph "$input/graph.txt" --grammar "$input/grammar.cnf" --algo incremental
"$build/cfra" --cpu --graph "$input/graph.txt" --grammar "$input/grammar.cnf" --algo incremental
CUDA_VISIBLE_DEVICES=-1 "$build/cfra" --graph "$input/graph.txt" --grammar "$input/grammar.cnf" --algo incremental
python3 "$exp/run-cfra.py" profile --candidate-only --library-dir "$build/cuBool/cubool" --graphs avrora --out data/flpq-all/architecture-2026-12-11/cuda-backend-audit/avrora
```
