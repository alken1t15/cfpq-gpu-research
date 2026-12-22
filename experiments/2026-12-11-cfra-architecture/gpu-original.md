# GPU с исходными грамматиками FLPQ

22 декабря 2026 года. Проверяем, какие задачи выполняются на GPU при отключении внешнего переписывания грамматики. Выборка включает все десять задач, где в [прошлой серии](gpu-solver-timing.md) CFG_bench подставлял другую грамматику. Остальные 30 графов уже измерялись с исходными грамматиками.

## Условия

База проекта `62e9210`. Использованы исходные `java_points_to.cnf` и `c_alias.cnf` из FLPQ_Data 6.0.0. Встроенное планирование CFRA и оптимизации cuBool включены. Контрольные суммы CFRA, cuBool, CFG_bench, остальных библиотек и подготовленных графов совпадают с предыдущей серией. [Манифест](gpu-original-five-builds.json)

Intel Core i7-11370H, 16 ГБ ОЗУ, RTX 3060 Laptop 6 ГБ, CUDA 12.4. По пять отдельных запусков через CFG_bench, без отдельного прогрева и профилирования. Лимит 300 с на процесс. Время решателя `SolverTime` включает построение плана и вычисления до завершения операций CUDA. Загрузка входных матриц и проверка результата выполняются за границей таймера. После прерывания первого запуска до записи результата серия начата заново в новом каталоге.

## Воспроизведение

Из корня проекта с собранным адаптером и локальными архивами выполнены команды

```bash
set -eu
e=experiments/2026-12-11-cfra-architecture
d=data/flpq-all/gpu-original-five-r2
export LD_LIBRARY_PATH="$PWD/src/cfra/build-gpu-cuda124/cuBool/cubool"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$e/compact-indexed-installed.sha256"
python3 -u "$e/run-gpu-solver-five.py" --cfg build/cfg-bench-cfra-gpu \
  --cfra src/cfra/build-gpu-solver-timing/cfra --out "$d" --original-grammar \
  --graph apache --graph arch --graph avrora --graph luindex --graph tradebeans \
  --graph tradesoap --graph jython --graph gson --graph jackson --graph junit5 > "$d.log" 2>&1
sha256sum -c "$e/compact-indexed-installed.sha256"
d=data/flpq-all/gpu-original-exact
python3 -u "$e/check-gpu-solver-exact.py" --cfg build/cfg-bench-cfra-gpu \
  --build src/cfra/build-gpu-solver-timing --lib src/cfra/build-gpu-cuda124/cuBool/cubool \
  --out "$d" --original-grammar > "$d.log" 2>&1
```

## Результаты

В [новой серии](gpu-original-five.jsonl) все 50 процессов вернули ожидаемое количество пар. Сверены SHA256 stdout и stderr каждого повтора. Время в секундах, среднее арифметическое пяти повторов и выборочное стандартное отклонение. Последний столбец взят из [предыдущей серии](gpu-solver-five.jsonl). OOM означает нехватку видеопамяти во всех пяти запусках.

| Граф | Пар | Исходная | Ст. отклонение | Переписанная |
|---|---:|---:|---:|---:|
| apache | 92 806 768 | 16,983 | 0,138 | 2,999 |
| arch | 5 339 563 | 3,357 | 0,036 | 1,786 |
| avrora | 21 532 | 0,336 | 0,020 | 5,197 |
| luindex | 9 677 | 0,253 | 0,028 | 3,544 |
| tradebeans | 696 316 | 4,709 | 0,106 | OOM |
| tradesoap | 698 567 | 5,573 | 0,977 | OOM |
| jython | 561 720 | 7,771 | 0,263 | 122,601 |
| gson | 56 325 | 0,716 | 0,083 | 5,235 |
| jackson | 3 108 775 | 168,990 | 4,977 | OOM |
| junit5 | 129 598 | 2,211 | 0,124 | 30,571 |

В отдельном диагностическом запуске на каждом из десяти графов сверены SHA256 отсортированных координат с ранее проверенными выгрузками. Все десять множеств пар совпали. [Журнал проверки](gpu-original-exact.jsonl)

## Вывод

На восьми задачах Java points-to исходная грамматика позволила получить все ответы. Там, где обе формы завершились, среднее время на исходной форме оказалось ниже. На обеих задачах анализа алиасов C быстрее была переписанная форма. Варианты измерялись в разных сериях. Для количественной оценки эффекта нужен парный эксперимент с чередованием порядка. Сравнение с CPU на исходных грамматиках требует соответствующих запусков FastMatrix.

## Сводный отчёт

[Таблица CPU и двух вариантов GPU](../../reports/cfpq-flpq-grammars.pdf) собрана командой `python -X utf8 experiments/2026-12-11-cfra-architecture/make-grammar-report.py`. В ней объединены [CPU](cpu-solver-five.jsonl), [GPU с теми же грамматиками](gpu-solver-five.jsonl) и [GPU с исходными грамматиками](gpu-original-five.jsonl). На 30 задачах без переписывания два столбца GPU используют одну серию. Сверены все 40 строк PDF с исходными журналами.
