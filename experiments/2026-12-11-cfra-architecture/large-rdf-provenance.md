# Крупные графы RDF и происхождения данных

15 декабря 2026 года, исходный коммит `f7b3a08`, ветка `research/flpq-large-rdf-provenance`. Расширение [сравнения на 36 графах](more-pairs.md) на штатной сборке. Измеряется полное время решения задачи с той же семантикой на FastMatrix и CFRA.

## Выбор задач

Проверены [реестр](https://cfpq-data.storage.yandexcloud.net/6.0.0/registry.json) и [каталог эталонов](https://cfpq-data.storage.yandexcloud.net/6.0.0/reachable_pairs.csv) FLPQ_Data 6.0.0. SHA256 реестра `64dfc4552b0b92ad53e1d03f71c99774f0db34c4cafcc1f6126f807eead18e94`, для CSV `831a8fd8d0532a82fb82cccc4efbc5d219a75343ed4b65d556ba1fba8f4a86db`. Новые архивы проверены по SHA256 реестра.

Для RDF выбраны два самых больших графа по числу рёбер с прежней грамматикой `nested_parentheses_subClassOf_type.cnf` и две задачи с наибольшим эталоном во всей категории. Для последних используется их опубликованная грамматика `nested_parentheses_broaderTransitive.cnf`. Для происхождения данных выбраны три крупнейших ещё не включённых графа по числу рёбер, все с `prov_derivation.cnf`. Лидер категории по размеру графа `airflow` и лидер по размеру ответа `django` уже входят в сравнение. Кроме `django` с 615 946 парами, ни у одной из 18 задач этой категории в FLPQ_Data 6.0.0 нет 500 000 эталонных пар.

## Методика

Оборудование, подготовка входов, версии программ и граница таймера соответствуют [прошлой серии](more-pairs.md). FastMatrix запущен с `-t -a CFL_adv -efbl`, CFRA с `--algo incremental`. Таймер измеряет полное время процесса и исключает внешнюю подготовку и выгрузку координат. На каждый процесс отведено 300 с, лимит адресного пространства FastMatrix 6 400 МиБ. Один прогрев и две пары замеров с чередующимся порядком. В таблице приведены медианы двух замеров, прошедших проверку количества пар. Время остановки при ошибке не включается. Проверены [SHA256 штатной сборки](compact-indexed-installed.sha256) и привязка CPU и GPU к прежним библиотекам. Исходники вычислительных программ и сборки не менялись.

## Результаты

| Граф | Грамматика | Вершины | Рёбра в каталоге | Эталон, пар | CPU, с | GPU, с |
|---|---|---:|---:|---:|---:|---:|
| superset | prov_derivation.cnf | 76 348 | 222 575 | 97 460 | 1,194 (0,975–1,413) | 0,940 (0,845–1,036) |
| zulip | prov_derivation.cnf | 59 854 | 177 068 | 209 908 | 0,420 (0,406–0,434) | 0,710 (0,708–0,712) |
| pandas | prov_derivation.cnf | 13 696 | 42 255 | 154 646 | 0,053 (0,053–0,053) | 0,651 (0,642–0,660) |
| geospecies | nested_parentheses_broaderTransitive.cnf | 450 609 | 2 201 518 | 226 669 749 | 19,231 (18,845–19,617) | 2,831 (2,461–3,201) |
| taxonomy_hierarchy | nested_parentheses_subClassOf_type.cnf | 2 112 625 | 32 876 289 | 5 351 657 | 22,668 (22,335–23,001) | 20,067 (19,992–20,142) |
| enzyme | nested_parentheses_broaderTransitive.cnf | 48 815 | 86 543 | 14 267 542 | 0,695 (0,690–0,699) | 0,712 (0,633–0,790) |
| taxonomy | nested_parentheses_subClassOf_type.cnf | 5 728 398 | 14 922 125 | 151 706 | 7,901 (7,825–7,977) | 9,326 (8,968–9,683) |

В каждой ячейке времени приведены медиана и диапазон двух замеров. На всех 42 запусках, включая прогревы, совпали количества пар. Проверены SHA256 всех stdout и stderr. Число вершин и рёбер исходного графа сверено с реестром, а SHA256 подготовленных входов совпали при повторениях.

На `geospecies` отношение медиан CPU/GPU равно 6,79. На `taxonomy_hierarchy` оно равно 1,13. В последнем случае медиана внутреннего `AnalysisTime` CFRA равна 3,403 с при медиане полного запуска 20,067 с. Разница показывает время за пределами внутреннего таймера. Отдельно вклад чтения входа не измерялся. На `enzyme` разница медиан 0,017 с укладывается в наблюдаемый диапазон времени GPU.

Журналы и конфигурации для [происхождения данных](large-rdf-provenance-provenance.jsonl) ([SHA](large-rdf-provenance-provenance-builds.json)), [geospecies](large-rdf-provenance-geospecies.jsonl) ([SHA](large-rdf-provenance-geospecies-builds.json)), [taxonomy_hierarchy](large-rdf-provenance-hierarchy.jsonl) ([SHA](large-rdf-provenance-hierarchy-builds.json)), [enzyme](large-rdf-provenance-enzyme.jsonl) ([SHA](large-rdf-provenance-enzyme-builds.json)) и [taxonomy](large-rdf-provenance-taxonomy.jsonl) ([SHA](large-rdf-provenance-taxonomy-builds.json)). Полные stdout и stderr остались в локальном каталоге запуска.

## Проверка координат


Скрипт [проверки](check-large-java-name.py) повторно создал входы и сверил их хеши, затем выгрузил результат CPU и GPU. На трёх задачах происхождения данных и на `enzyme`, `taxonomy_hierarchy` обе выгрузки полностью совпали с координатами FLPQ_Data. [Происхождение данных](large-rdf-provenance-exact-provenance.jsonl) · [Манифест](large-rdf-provenance-exact-provenance-builds.json) · [RDF](large-rdf-provenance-exact-rdf.jsonl) · [Манифест](large-rdf-provenance-exact-rdf-builds.json)

На `taxonomy` общий проверяющий процесс завершился с кодом 3. CSV указывает 151 706 пар, а заголовок матрицы результата в архиве — `5728398 5728398 0`. Проверка бинарных выгрузок показала побайтовое равенство всех 151 706 пар, корректные границы и отсутствие повторов. В PDF использовано число из CSV с примечанием о пустой матрице. Совпадение координат с эталоном FLPQ_Data для этой задачи не подтверждено. [SHA архивной матрицы и выгрузок](large-rdf-provenance-taxonomy-coordinate-audit.json)


На `geospecies` отдельный прогон подтвердил совпадение всех 226 669 749 координат обеих выгрузок с эталоном FLPQ_Data. [Журнал](large-rdf-provenance-exact-geospecies.jsonl) · [Манифест](large-rdf-provenance-exact-geospecies-builds.json)

## Воспроизведение

[Обёртка](run-large-rdf-provenance.py) выбирает грамматику из каталога и передаёт запуск прежним скриптам. Команды Linux из корня проекта. Серии выполнялись под общей блокировкой CPU/GPU. При повторе выберите свободное имя каталога `d`.

```bash
set -euo pipefail
e=experiments/2026-12-11-cfra-architecture
d=data/flpq-all/architecture-2026-12-11/large-rdf-provenance
mkdir -p "$d"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$e/compact-indexed-installed.sha256"
args=(--cfg /root/cfpq-homka/CFG_bench --lib /root/cfpq-homka/local/lib --timeout 300 --cpu-as-mib 6400)
run() {
  local mode=$1 stage=$2
  shift 2
  python3 -u "$e/run-large-rdf-provenance.py" "$mode" "${args[@]}" --out "$d/$stage" "$@" > "$d/$stage.log" 2>&1 || { tail -20 "$d/$stage.log"; return 1; }
  sha256sum -c "$e/compact-indexed-installed.sha256"
}
run pair provenance --graphs superset zulip pandas
run pair geospecies --graphs geospecies
run pair hierarchy --graphs taxonomy_hierarchy
run exact exact-provenance --timings "$d/provenance"
run pair enzyme --graphs enzyme
run pair taxonomy --graphs taxonomy
run exact exact-rdf --timings "$d/hierarchy" "$d/enzyme" "$d/taxonomy" "$d/geospecies" || grep -Fq "Reference check failed for taxonomy: exit 3" "$d/exact-rdf.log"
run exact exact-geospecies --timings "$d/geospecies"
```

Эталонные архивы `superset`, `zulip`, `pandas`, `enzyme` и `taxonomy` загружены из `https://cfpq-data.storage.yandexcloud.net/6.0.0/graph/<имя>.tar.gz` с проверкой SHA256 реестра. Два других архива уже были на диске. После проверки taxonomy первые две записи этапа exact-rdf сохранены. Для geospecies выполнен отдельный прогон проверки. Журналы результатов и конфигурации скопированы побайтно.

```powershell
python -X utf8 experiments/2026-12-11-cfra-architecture/make-large-rdf-provenance-report.py
pdftoppm -singlefile -scale-to 1200 -png output/pdf/cfpq-flpq-table-large-rdf-provenance.pdf tmp/pdfs/flpq-large-rdf-provenance
```

В PDF одна страница, 43 строки и прежние пять столбцов, сохранены значения всех предыдущих 36 строк. Семь новых строк сверены с медианами из журналов и с каталогом эталонов. SHA256 PDF с Arial в Windows `3c194949cd5cbd41f3a0daada8e7638fa87edb0cbfbd24bc7af304d71c5fe1e0`.
