# FastMatrix на CPU и CFRA на GPU

[Сравнение в PDF](results/cpu-gpu.pdf) · [Полный отчёт](results/full.pdf) · [Сравнение со всеми 33 режимами GPU](results/cpu-gpu.csv) · [Повторы CPU и SHA256](results/cpu.json) · [Эксперимент GPU](README.md)

Для каждого графа и файла грамматики взяты **последние пять успешных запусков CPU из одной серии** с одинаковой методикой. Замеры CPU проходили 21–27 декабря, GPU — 28–30 декабря 2026 года. Новых запусков для этого сравнения не было.

| Сверка на CPU | Графы | CPU, с | GPU -Am, с | GPU 31, с | Где -Am быстрее CPU |
|---|---:|---:|---:|---:|---:|
| Точные координаты | 10 | 14,187 | 20,799 | 20,745 | 2 из 10 |
| Только число пар | 28 | 118,247 | 15,647 | 16,152 | 17 из 28 |
| **Все сопоставимые графы** | **38** | **132,434** | **36,445** | **36,897** | **19 из 38** |

На 38 графах отношение сумм средних CPU и GPU `-Am` составило **3,63×**. Обе реализации быстрее на 19 графах каждая. Большую часть разницы дали `unigraph_3`, `unigraph_2` и `geospecies`. В подмножестве с точными координатами обоих решателей меньше суммарное время CPU. Это подмножество включает все восемь графов Java points-to.

![Время CPU и двух режимов GPU на 40 графах](analysis/png/cpu_gpu.png)

## Как читать результаты

- В основной таблице для Java points-to и анализа алиасов C выбраны готовые грамматики `*_muravev2024.cnf` из FLPQ_Data. Остальные 30 графов используют исходные грамматики. В сравнении совпадают SHA256 графа, архива и файла грамматики, число вершин и эталонное число пар.
- Для `apache` и `arch` сохранились замеры CPU с другим файлом CNF из CFG_bench. В таблице стоит прочерк. Время GPU показано, но обе задачи исключены из сумм CPU и GPU. Для исходной грамматики `luindex` есть дополнительная пятёрка измерений, она показана отдельно.
- **Пары** означают совпадение координат с эталоном. **Число** означает совпадение количества пар во всех пяти запусках CPU. На GPU в режимах `-Am` и 31 точные координаты подтверждены для всех 50 задач.
- Для каждой строки приведено среднее арифметическое пяти времён решателя в секундах. Суммы и отношения вычислены до округления. При CPU / -Am выше 1× быстрее GPU, ниже 1× быстрее CPU. Это сравнение разных серий на одном компьютере. Сборки CFG_bench менялись. Приведённые времена CPU и GPU получены в разные дни.
- FastMatrix запускался через `CFL_adv -t -efbl`, четыре потока OpenMP, ограничение адресного пространства 6 400 МиБ. GPU использовал CFRA incremental и cuBool. У обоих лимит 300 с на процесс, без отдельного прогрева. Сравниваются [adapter.run и SolverTime](../../docs/RUN_FLPQ.md#что-входит-во-время).
- Столбец даты показывает день пятого повтора CPU по московскому времени. В [выборке CPU](results/cpu.json) сохранены названия серий, время последних записей, пять исходных значений и контрольные суммы. Диагностические запуски с прогревом `--hot` и десятью повторами в выборку не включены.

## Источники CPU

| Дата | Серия | Какие измерения использованы |
|---|---|---|
| 21.12 | [cpu-solver-five-20261221](../2026-12-11-cfra-architecture/cpu-solver-five.md) | 27 графов без более поздней подходящей пятёрки |
| 23.12 | `comparison` | `unigraph_1` и `unigraph_3`. Общая серия прервана, для обоих графов сохранены все пять запусков CPU |
| 26.12 | [final047-check](../2026-12-26-cfg/final047-check-results.jsonl) и [confirm047](../2026-12-26-cfg/confirm047-results.jsonl) | `atom` и дополнительная исходная грамматика `luindex` |
| 26.12 | [java-vs053](../2026-12-26-shared-middle/comparison/results.jsonl) | 7 графов Java points-to с грамматикой Муравьёва |
| 27.12 | `check-short-am` | `luindex` с грамматикой Муравьёва, последний комплект из пяти повторов |

<!-- tables -->

## Основные 40 графов

| Категория | Граф | Эталон, пар | Дата CPU | Сверка CPU | CPU, с | GPU -Am, с | GPU 31, с | CPU / -Am |
|---|---|---:|---|---|---:|---:|---:|---:|
| Биология (UniProt) | [unigraph_1](results/markdown/unigraph_1.md) | 376 578 | 23.12 | Пары | 0,0236 | 0,0570 | 0,0518 | 0,41× |
| Биология (UniProt) | [unigraph_3](results/markdown/unigraph_3.md) | 52 471 840 | 23.12 | Число | 35,1781 | 1,0923 | 1,0874 | 32,21× |
| Биология (UniProt) | [unigraph_2](results/markdown/unigraph_2.md) | 39 888 347 | 21.12 | Число | 26,6709 | 0,8086 | 0,8234 | 32,98× |
| Анализ алиасов C | [apache](results/markdown/apache.md) | 92 806 768 | — | — | — | 1,7004 | 1,7964 | — |
| Анализ алиасов C | [arch](results/markdown/arch.md) | 5 339 563 | — | — | — | 0,9640 | 1,1298 | — |
| Потоки данных | [leela](results/markdown/leela.md) | 662 466 | 21.12 | Число | 0,2279 | 0,2536 | 0,2480 | 0,90× |
| Потоки данных | [xz](results/markdown/xz.md) | 358 834 | 21.12 | Число | 0,1466 | 0,1689 | 0,1687 | 0,87× |
| Потоки данных | [nab](results/markdown/nab.md) | 739 646 | 21.12 | Число | 0,1749 | 0,2312 | 0,2215 | 0,76× |
| Потоки данных | [parest](results/markdown/parest.md) | 1 342 540 | 21.12 | Число | 0,3123 | 0,4240 | 0,3413 | 0,74× |
| Потоки данных | [x264](results/markdown/x264.md) | 20 259 480 | 21.12 | Число | 5,6188 | 2,5589 | 3,1588 | 2,20× |
| Происхождение данных | [airflow](results/markdown/airflow.md) | 91 350 | 21.12 | Число | 0,2227 | 0,0902 | 0,0792 | 2,47× |
| Происхождение данных | [django](results/markdown/django.md) | 615 946 | 21.12 | Число | 0,0492 | 0,0604 | 0,0665 | 0,81× |
| Происхождение данных | [scikit-learn](results/markdown/scikit-learn.md) | 217 728 | 21.12 | Число | 0,0252 | 0,0549 | 0,0469 | 0,46× |
| Происхождение данных | [sphinx](results/markdown/sphinx.md) | 304 084 | 21.12 | Число | 0,0359 | 0,0530 | 0,0535 | 0,68× |
| Происхождение данных | [superset](results/markdown/superset.md) | 97 460 | 21.12 | Число | 0,3196 | 0,0942 | 0,0884 | 3,39× |
| Происхождение данных | [zulip](results/markdown/zulip.md) | 209 908 | 21.12 | Число | 0,1549 | 0,0774 | 0,0669 | 2,00× |
| Происхождение данных | [pandas](results/markdown/pandas.md) | 154 646 | 21.12 | Число | 0,0271 | 0,0542 | 0,0494 | 0,50× |
| Алиасы с учётом полей | [nab_field_sensitive_alias](results/markdown/nab_field_sensitive_alias.md) | 262 566 | 21.12 | Число | 0,1182 | 0,3164 | 0,2966 | 0,37× |
| Алиасы с учётом полей | [xz_field_sensitive_alias](results/markdown/xz_field_sensitive_alias.md) | 205 164 | 21.12 | Число | 0,1373 | 0,3924 | 0,3420 | 0,35× |
| Алиасы с учётом полей | [leela_field_sensitive_alias](results/markdown/leela_field_sensitive_alias.md) | 3 968 276 | 21.12 | Число | 1,4225 | 0,9753 | 0,8855 | 1,46× |
| Алиасы с учётом полей | [x264_field_sensitive_alias](results/markdown/x264_field_sensitive_alias.md) | 5 246 565 | 21.12 | Число | 1,6217 | 0,7491 | 0,8241 | 2,16× |
| Алиасы с учётом полей | [povray_field_sensitive_alias](results/markdown/povray_field_sensitive_alias.md) | 27 219 043 | 21.12 | Число | 10,2810 | 2,7966 | 2,9891 | 3,68× |
| Java points-to | [avrora](results/markdown/avrora.md) | 21 532 | 26.12 | Пары | 0,1467 | 0,2148 | 0,2275 | 0,68× |
| Java points-to | [luindex](results/markdown/luindex.md) | 9 677 | 27.12 | Пары | 0,0803 | 0,1641 | 0,2009 | 0,49× |
| Java points-to | [tradebeans](results/markdown/tradebeans.md) | 696 316 | 26.12 | Пары | 3,7869 | 1,8751 | 2,1041 | 2,02× |
| Java points-to | [tradesoap](results/markdown/tradesoap.md) | 698 567 | 26.12 | Пары | 3,8256 | 1,9025 | 2,1460 | 2,01× |
| Java points-to | [jython](results/markdown/jython.md) | 561 720 | 26.12 | Пары | 0,6283 | 1,5657 | 1,4416 | 0,40× |
| Java points-to | [gson](results/markdown/gson.md) | 56 325 | 26.12 | Пары | 0,1213 | 0,3290 | 0,4109 | 0,37× |
| Java points-to | [jackson](results/markdown/jackson.md) | 3 108 775 | 26.12 | Пары | 5,1945 | 13,8817 | 13,2541 | 0,37× |
| Java points-to | [junit5](results/markdown/junit5.md) | 129 598 | 26.12 | Пары | 0,3787 | 0,7803 | 0,8795 | 0,49× |
| Разрешение имён | [jiaozi](results/markdown/jiaozi.md) | 14 435 | 21.12 | Число | 2,1382 | 0,5792 | 0,5650 | 3,69× |
| Разрешение имён | [jsonpath](results/markdown/jsonpath.md) | 59 764 | 21.12 | Число | 10,3523 | 1,1868 | 1,1669 | 8,72× |
| RDF | [atom](results/markdown/atom.md) | 6 | 26.12 | Пары | 0,0011 | 0,0287 | 0,0289 | 0,04× |
| RDF | [generations](results/markdown/generations.md) | 12 | 21.12 | Число | 0,0010 | 0,0307 | 0,0273 | 0,03× |
| RDF | [go_hierarchy](results/markdown/go_hierarchy.md) | 588 976 | 21.12 | Число | 0,0523 | 0,0515 | 0,0506 | 1,01× |
| RDF | [go](results/markdown/go.md) | 640 316 | 21.12 | Число | 0,2607 | 0,2158 | 0,2175 | 1,21× |
| RDF | [geospecies](results/markdown/geospecies.md) | 226 669 749 | 21.12 | Число | 14,2511 | 0,5190 | 0,5200 | 27,46× |
| RDF | [taxonomy_hierarchy](results/markdown/taxonomy_hierarchy.md) | 5 351 657 | 21.12 | Число | 7,3354 | 1,1209 | 1,0919 | 6,54× |
| RDF | [enzyme](results/markdown/enzyme.md) | 14 267 542 | 21.12 | Число | 0,4397 | 0,0637 | 0,0647 | 6,90× |
| RDF | [taxonomy](results/markdown/taxonomy.md) | 151 706 | 21.12 | Число | 0,6718 | 0,6274 | 0,6105 | 1,07× |

## Дополнительные исходные грамматики

Эти десять задач показаны отдельно. В основной сумме каждый граф учтён один раз.

| Категория | Граф | Эталон, пар | Дата CPU | Сверка CPU | CPU, с | GPU -Am, с | GPU 31, с | CPU / -Am |
|---|---|---:|---|---|---:|---:|---:|---:|
| Анализ алиасов C | [apache](results/markdown/apache.md) | 92 806 768 | — | — | — | 11,6283 | 6,4474 | — |
| Анализ алиасов C | [arch](results/markdown/arch.md) | 5 339 563 | — | — | — | 1,7787 | 1,7082 | — |
| Java points-to | [avrora](results/markdown/avrora.md) | 21 532 | — | — | — | 0,2906 | 0,3023 | — |
| Java points-to | [luindex](results/markdown/luindex.md) | 9 677 | 26.12 | Пары | 0,2588 | 0,2384 | 0,2436 | 1,09× |
| Java points-to | [tradebeans](results/markdown/tradebeans.md) | 696 316 | — | — | — | 2,4596 | 2,8162 | — |
| Java points-to | [tradesoap](results/markdown/tradesoap.md) | 698 567 | — | — | — | 2,5050 | 2,8149 | — |
| Java points-to | [jython](results/markdown/jython.md) | 561 720 | — | — | — | 3,5845 | 3,1778 | — |
| Java points-to | [gson](results/markdown/gson.md) | 56 325 | — | — | — | 0,5229 | 0,6828 | — |
| Java points-to | [jackson](results/markdown/jackson.md) | 3 108 775 | — | — | — | 21,8647 | 19,2715 | — |
| Java points-to | [junit5](results/markdown/junit5.md) | 129 598 | — | — | — | 1,4469 | 1,5377 | — |
