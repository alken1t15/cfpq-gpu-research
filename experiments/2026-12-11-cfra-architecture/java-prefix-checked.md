# Переиспользование Java-префиксов на проверенной CUDA-сборке

11 декабря 2026 года. На `gson`, `avrora` и `luindex` обе пары показали сокращение времени анализа. Полные ответы совпали с координатами опубликованных матриц FLPQ_Data 6.0.0.

## Изменение

Кандидат `25d19dd` переносит оптимизацию правил на исходники проверенной CUDA-сборки `1387d94`. Булево произведение ассоциативно. `Al × (middle × right)` можно вычислить как `(Al × middle) × right`, когда отношение `Al × middle` уже заведено в грамматике и целиком соответствует этому префиксу. Проверка учитывает все определения, дополнительные исходные рёбра, потребителей промежуточного отношения и наблюдаемый стартовый символ. Правка включается при вычислении стартового отношения Incremental. [Прежние проверки и обратный порядок](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cfra-shared-java-prefix/experiments/2026-12-11-cfra-architecture/java-prefix.md).

## Парные замеры

Один и тот же файл CUDA-only cuBool в обоих вариантах. RTX 3060 Laptop, WSL2, CUDA 12.4, Release. На каждом графе выполнены две пары с противоположным порядком запуска. Время анализа взято из `AnalysisTime`, координаты выгружены после таймера. В парных запусках медиана времени анализа сократилась на 27,3% для `gson`, 23,1% для `avrora` и 14,8% для `luindex`. Все 12 выгрузок совпали с `results.mtx`. [Результаты](java-prefix-checked-relations.jsonl) · [SHA](java-prefix-checked-paired-builds.json) · [Сверка с эталоном](java-prefix-checked-equivalence.json).

| Граф | Пар | База → кандидат, с, первый порядок | База → кандидат, с, обратный порядок |
|---|---:|---:|---:|
| gson | 56 325 | 35,149 → 24,874 | 35,012 → 26,157 |
| avrora | 21 532 | 32,015 → 23,947 | 29,533 → 23,410 |
| luindex | 9 677 | 17,026 → 13,884 | 15,412 → 13,750 |

## Контрольная сборка

В полном каталоге совпали эталонные количества пар на 16 из 16 входов с проверкой SHA графов и грамматик. Пройдены 60 проверок Base, Incremental и Lazy. В каталоге полное время `jsonpath` составило 44,855 с, `avrora` 15,31 с и `luindex` 7,99 с. Каталог выполнен один раз и служит проверкой сборки. Таблица выше даёт сопоставимые времена для трёх графов. Локальный исполняемый файл находится в `build/gpu-cfra-java-prefix-checked/cfra`. [Результаты 16 графов](java-prefix-checked-catalog.jsonl) · [SHA сборки](java-prefix-checked-catalog-builds.json).
## Воспроизведение

Команды выполнялись из рабочего дерева WSL с каталогом входных данных и проверенной базовой сборкой, доступными в `data` и `build`.

```bash
exp=experiments/2026-12-11-cfra-architecture
data=data/flpq-all/architecture-2026-12-11
build=build/gpu-cfra-java-prefix-checked
python3 "$exp/run-cfra.py" build --out "$build"
python3 scripts/check-edge-cases.py --gpu-build "$build" --out "$data/java-prefix-checked-edge"
python3 "$exp/run-cfra.py" compare --baseline ../cubool-checked-axes-src --graphs gson avrora luindex --pairs 2 --out "$data/java-prefix-checked-relations"
python3 "$exp/run-cfra.py" catalog --binary "$build/cfra" --out "$data/java-prefix-checked-catalog"
```
