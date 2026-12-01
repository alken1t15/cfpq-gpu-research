# Подсчёт кандидатов в CUDA SpGEMM

## Изменения

Базовый SHA `6b14c78`. В ядре подсчёта для средних строк один поток обнуляет счётчик перед существующим барьером. Размер буфера для больших строк проверяется 64-битным суммированием до 32-битного scan и выделения памяти. При превышении предела сегментной сортировки cuBool возвращает ошибку. Путь разбиения такого произведения на части пока отсутствует.

Ядро оценки строк запускает четыре варпа на блок. Каждый варп обрабатывает свою строку. На `luindex` с 18 532 строками это 4 633 блока вместо 18 532. Формула оценки и границы корзин прежние.

## Проверки

WSL Ubuntu, CUDA 12.4, GCC 13, Release, CUDA-only, RTX 3060 Laptop GPU. Команды выполняются из корня репозитория.

```bash
bash experiments/2026-12-01-java-profile/validate-large-row-fix.sh gpu-mxm-count-safety
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/check-mxm-candidate-limit.py build/gpu-mxm-count-safety/cuBool/cubool/libcubool.so
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/check-relations.py data/flpq-all/gpu-mxm-count-safety-relations --count-safety
```

Прошли 8/8 целевых, 864/864 MxM, 24/24 проверок примитивов и 138/138 границ. Пробы на 2 150 000 000 и 4 300 000 000 кандидатов вернули ошибку. В обоих случаях размер накопленной матрицы сохранился. Журналы сборки и матричных проверок находятся в `data/flpq-all/gpu-mxm-count-safety`.

На luindex полные множества из 9 677 пар совпали без дублей. Оба процесса завершились кодом 0. Одна контрольная пара без профилировщика заняла 100,14 с на baseline и 102,41 с с правками. Время охватывает процесс и экспорт пар. Из этой проверки нельзя выделить эффект упаковки варпов или сделать вывод об устойчивом ускорении. [Сырые данные](count-safety-results.jsonl).
