# Единая рабочая CUDA-сборка CFRA

11 декабря 2026 года. Одна сборка в штатном каталоге `src/cfra/build-gpu-cuda124`. В ней объединены переиспользование промежуточного произведения для грамматики Java и обновление дельты на месте. Режим `--algo incremental` автоматически выбирает способ вычисления дельты. При применении перестановки скобок в Java-грамматике сохраняется уже измеренный путь с отдельной матрицей результата. В остальных случаях cuBool может сохранить CSR левого операнда, если структурная разность оставила то же число пар. Выбор зависит от фактически применённого преобразования грамматики. [Измерения Java](java-prefix-checked.md) · [Измерения разности](inplace-difference.md).

Штатная сборка также использует ограниченный буфер перестановки строк CUDA SpGEMM. Последующие проверки и замеры в том же каталоге сборки описаны в отдельном эксперименте. [Повторное использование буфера](bounded-spgemm-workspace.md).

## Результаты

Исполняемый файл прошёл 60 проверок CFRA, 48 проб примитивов cuBool и проверку размерностей разности. На 16 задачах каталога и дополнительном `gson` обе стороны в каждом запуске вернули эталонное число пар. После прерывания сессии серия продолжилась с оставшихся графов. SHA исполняемых файлов и библиотек совпадают между обеими частями серии. [Проверки](unified-gpu-tests.json) · [Сырые замеры](unified-gpu-paired-catalog.jsonl) · [SHA](unified-gpu-builds.json).

Сумма медиан времени анализа по 16 задачам каталога составила 194,24 с у прежней рабочей сборки и 181,42 с у единой сборки, что на 6,6% меньше. Эффект по отдельным графам различается.

| Граф | Эталонных пар | Медиана базы, с | Медиана единой сборки, с |
|---|---:|---:|---:|
| atom | 6 | 0,357 | 0,351 |
| airflow | 91 350 | 0,577 | 0,523 |
| apache | 92 806 768 | 38,930 | 42,167 |
| luindex | 9 677 | 7,292 | 9,537 |
| unigraph_3 | 52 471 840 | 9,367 | 9,298 |
| xz | 358 834 | 3,677 | 3,311 |
| xz_field_sensitive_alias | 205 164 | 1,058 | 1,042 |
| arch | 5 339 563 | 4,833 | 4,891 |
| avrora | 21 532 | 28,647 | 23,916 |
| django | 615 946 | 0,466 | 0,464 |
| generations | 12 | 0,257 | 0,330 |
| jiaozi | 14 435 | 15,900 | 15,567 |
| jsonpath | 59 764 | 70,751 | 58,998 |
| leela | 662 466 | 8,767 | 7,808 |
| nab_field_sensitive_alias | 262 566 | 3,057 | 2,875 |
| unigraph_1 | 376 578 | 0,301 | 0,337 |
| gson | 56 325 | 35,123 | 31,879 |

### Повторные замеры

В первой серии `luindex` замедлился в двух парах. В повторной серии времена анализа составили 17,544 → 17,625 с и 9,208 → 7,807 с. Для `apache` первоначальные результаты отличались по знаку. В повторе получены 56,959 → 46,572 с и 57,246 → 54,532 с. Широкий разброс времён между сериями ограничивает выводы о размере ускорения. [Повторные замеры](unified-gpu-repeat.jsonl) · [SHA](unified-gpu-repeat-builds.json).

На одном и том же бинарнике единой сборки замена прежней cuBool на новую дала для `luindex` 16,044 → 16,417 с и 17,420 → 12,345 с. Контроль не подтвердил устойчивого замедления из-за новой библиотеки. [Контроль](unified-gpu-library-control.jsonl) · [SHA](unified-gpu-library-control-builds.json).

## Сборка и методика проверки

RTX 3060 Laptop, WSL2, CUDA 12.4, Release, CUDA-only cuBool. Для проверки итогового бинарника используется прежняя проверенная Java-сборка. На 16 задачах каталога и дополнительно на `gson` обе стороны запускаются в новых процессах. Для каждой задачи две пары с обратным порядком запуска, одни и те же нормализованные входы и опубликованное число пар FLPQ_Data 6.0.0. Измеряется `AnalysisTime` без профилировщика и выгрузки координат. Выгрузка и точное сравнение координат выполняются отдельно.

```bash
exp=experiments/2026-12-11-cfra-architecture
data=data/flpq-all/architecture-2026-12-11/unified-gpu
build=src/cfra/build-gpu-cuda124
bash scripts/build-wsl-gpu.sh
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$data/edge"
python3 scripts/probe-matrix-primitives.py "$build/cuBool/cubool/libcubool.so" --gpu --difference-boundaries --disjoint-union
python3 "$exp/check-difference-dimensions.py" "$build/cuBool/cubool/libcubool.so"
python3 "$exp/compare-unified-catalog.py" --baseline build/gpu-cfra-java-prefix-checked/cfra --candidate "$build/cfra" --out "$data/paired-catalog"
python3 "$exp/run-cfra.py" compare --baseline build/cfra-java-prefix-checked-src --library-dir "$build/cuBool/cubool" --graphs jsonpath gson avrora --pairs 1 --out "$data/exact-relations"
```
