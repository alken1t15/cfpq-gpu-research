# Одно чтение метаданных корзин при CUDA-слиянии

## Гипотеза и методика

Базовый SHA `b921cec`, CUDA-бинарник исходной сборки `gpu-cfra-all-filters` соответствует `cbe9721`. Кандидат меняет только `nsparse-um/detail/merge.h`. Размеры и смещения трёх корзин хранятся в одном буфере и читаются на CPU после формирования перестановки. Два запуска слияния используют одну копию. Последний CSR offset по-прежнему читается отдельно для выделения выходного буфера.

CUDA Release под WSL Ubuntu, GCC 13, CUDA 12.4, архитектура 86, NVIDIA GeForce RTX 3060 Laptop GPU. На luindex три парных запуска с чередующимся порядком, без отдельных прогревов, с одинаковой выгрузкой полного ответа. Nsight используется отдельно для подсчёта событий. Трасса baseline из [текущего профиля](CURRENT_LUINDEX_PROFILE.md) снята на той же сборке и входе до изменения.

```bash
bash experiments/2026-12-01-java-profile/validate-large-row-fix.sh gpu-mxm-merge-metadata
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/check-relations.py data/flpq-all/merge-metadata-luindex-relations --merge-metadata
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/profile-current-luindex.py --merge-trace
python3 experiments/2026-12-01-java-profile/summarize-current-cuda.py data/flpq-all/merge-metadata-luindex-profile/cuda.sqlite
```

## Корректность и время

CUDA Release прошла 8/8 целевых, 864/864 MxM, 24/24 проверок примитивов и 138/138 границ. Полные 9 677 пар совпали в 3/3 сравнениях без дублей. Исходные времена 48,000 / 49,634 / 51,925 с. Времена кандидата 52,578 / 47,520 / 47,309 с. Медиана 49,634 → 47,520 с (−4,3%), быстрее 2/3. Выигрыш нестабилен в малой выборке. [Сырые данные](merge-metadata-luindex-results.jsonl).

## Атрибуция копирований

| Метрика | Baseline | Кандидат |
|---|---:|---:|
| D2H 4 байта | 215 019 | 48 849 |
| Все D2H | 279 117 | 127 224 |
| cudaStreamSynchronize | 852 551 | 686 381 |
| CUDA-ядра | 765 569 | 751 292 |

Убрано 166 170 чтений по 4 байта (77,3%). Число запусков merge_path_count и merge_path_fill совпало, по 20 127. Число новых 24-байтовых чтений выросло на 14 277. Это согласуется с исходником: шесть проверок размеров и четыре дополнительных чтения размера и смещения на каждую непустую корзину дают 6 × 14 277 + 4 × 20 127 = 166 170. Число синхронизаций упало на те же 166 170, их сумма времени изменилась с 23,67 до 23,03 с. Время CUDA API и прогона под профилировщиком не используется как парный benchmark. [CUDA-агрегаты](merge-metadata-cuda-profile.json).
## Повтор на avrora

Используются те же два бинарника, что на luindex. Три парных запуска с чередующимся порядком, без отдельного прогрева или профилировщика. Сверяем полные множества и эталонные 21 532 пары. Две отдельные трассы Nsight используются для сопоставления передач и ожиданий.

```bash
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/check-relations.py data/flpq-all/merge-metadata-avrora-relations --merge-metadata-avrora
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/profile-current-luindex.py --avrora
flock -n data/flpq-all/overnight-count-host-bins.lock python3 experiments/2026-12-01-java-profile/profile-current-luindex.py --avrora --merge-trace
```

Все шесть процессов завершились кодом 0, полные множества из 21 532 пар совпали без дублей. Исходные времена 100,322 / 101,712 / 108,078 с. Времена кандидата 95,787 / 83,307 / 94,818 с. Медиана 101,712 → 94,818 с (−6,8%), быстрее 3/3. [Сырые данные](merge-metadata-avrora-results.jsonl).

| Метрика трассы | Baseline | Кандидат |
|---|---:|---:|
| D2H 4 байта | 347 954 | 89 684 |
| Все D2H | 461 794 | 224 231 |
| cudaStreamSynchronize | 1 443 691 | 1 185 421 |
| Сумма времени cudaStreamSynchronize, с | 39,58 | 44,57 |
| Сумма времени cudaMemcpyAsync, с | 25,09 | 12,72 |

Убрано 258 270 чтений по 4 байта (74,2%) и столько же вызовов синхронизации. По 33 507 запусков ядер подсчёта и заполнения слияния в обеих версиях. Новых 24-байтовых чтений 20 707. Как и на luindex, выбывшие чтения равны 6 × 20 707 + 4 × 33 507. Суммарная длительность оставшихся синхронизаций выросла в этой диагностической паре. Парные времена без профилировщика измерялись отдельно. [Baseline CUDA](merge-metadata-avrora-baseline-trace.json) · [Кандидат CUDA](merge-metadata-avrora-trial-trace.json).
