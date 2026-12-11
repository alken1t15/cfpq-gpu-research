# Коды ошибок C API cuBool

12 декабря 2026 года. Ошибка обнаружена при проверке ширины пакета, воспроизведена на сборке контрольной точки и исправлена отдельно от оптимизаций.

Для неверного аргумента [заголовок](../../src/cfra/cuBool/cubool/include/cubool/cubool.h) задаёт `CUBOOL_STATUS_INVALID_ARGUMENT = 5`. На нулевой высоте матрицы, запросе числа элементов через пустой указатель и ширине пакета 17 при максимуме 16 библиотека возвращала общий код 1. После отказа можно было создать и прочитать корректную матрицу. Проверка верхней границы в `cuBool_MxM.cpp` выполнялась до обхода входных массивов. Воспроизведён именно неверный код отказа.

В [core/error.hpp](../../src/cfra/cuBool/cubool/sources/core/error.hpp) типы Error и InvalidArgument являются разными специализациями TException с общей базой Exception. Прежний обработчик ловил только Error, поэтому исключение InvalidArgument попадало в ветку std::exception с безусловным возвратом 1. В [общем обработчике C API](../../src/cfra/cuBool/cubool/sources/cuBool_Common.hpp) перехватывается базовый тип cubool::Exception и возвращается записанный в нём статус. Неизвестные ошибки std::exception сохраняют прежнее поведение. Проверены три случая InvalidArgument. Остальные специализированные коды отдельно не инициировались.

## Воспроизведение и контроль

WSL2, RTX 3060 Laptop, CUDA 12.4, Release SM 86. Тест использует C API через ctypes. Исправление `16a2a9f`, перенесено в `02a6f5b`. Вариант до правки на двух библиотеках возвращал 1 во всех трёх случаях. После правки на всех трёх входах возвращается 5. [Машиночитаемые результаты](cubool-status-codes.jsonl). При запуске на старой версии ожидается ненулевой выход теста.

```bash
suite=experiments/2026-12-11-cfra-architecture
python3 "$suite/check-status-codes.py" build/checkpoints/cfra-cuda124-2026-12-12-080c018/cuBool/cubool/libcubool.so
CFRA_BUILD_DIR="$PWD/build/gpu-cubool-status" bash build/cubool-status-src/scripts/build-wsl-gpu.sh
python3 "$suite/check-status-codes.py" build/gpu-cubool-status/cuBool/cubool/libcubool.so
```

Прошли 166 проверок матричных границ, 21 проверка полного результата пакетного интерфейса и 60 сценариев CFRA. Отдельная диагностическая перелинковка одного кода CFRA с двумя библиотеками сверила все координаты ответов с FLPQ_Data v6.0.0 на jiaozi, avrora и jsonpath. [Ответы и входы](cubool-status-exact.jsonl) · [SHA](cubool-status-exact-builds.json). Изменение касается отказов API. Ускорение ему не приписывается.

В штатный каталог скопирован проверенный libcubool.so с SHA256 `1bb8fd43…`, CFRA остался `0338efb7…`. Проверены ldd без подмены путей, три отказа, 21 точное отношение пакетного API, name_projection_nested и [контрольные суммы](cubool-status-installed.sha256).
