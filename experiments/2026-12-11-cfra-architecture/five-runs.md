# Пять повторов на каждом графе FLPQ

В отчёте 40 задач из восьми категорий. По просьбе пользователя из [предыдущей таблицы](large-rdf-provenance.md) исключены `guava`, `shattered_pixel_dungeon` и `libgdx`. [Перечень задач](five-runs-cases.csv) сохраняет прежние грамматики и количества пар FLPQ_Data 6.0.0. На `taxonomy` количество взято из CSV. Обе реализации ранее вернули одинаковые координаты, а архивный эталон пуст. [Проверка taxonomy](large-rdf-provenance-taxonomy-coordinate-audit.json)

## Методика

На каждой задаче выполнено по пять полных запусков FastMatrix `CFL_adv -t -efbl` и CFRA `--algo incremental` со штатной cuBool. Порядок CPU и GPU менялся между повторами и между задачами. Все пять запусков, включая первый, входят в серию. Подготовка входа и внешняя проверка отделены от таймера. Для каждой реализации медиана считается при пяти успешных запусках с количеством пар из CSV. Лимит процесса 300 с, лимит адресного пространства FastMatrix 6400 МиБ. Для замеров использованы Intel Core i7-11370H, 16 ГБ ОЗУ и NVIDIA GeForce RTX 3060 Laptop 6144 МиБ в Linux с CUDA 12.4. Сверены SHA256 двоичных файлов, библиотек и подготовленных входов. [Проверка штатной сборки](compact-indexed-installed.sha256) · [Манифест](five-runs-builds.json) · [Журнал 200 пар запусков](five-runs.jsonl)

После остановки на третьем повторе `jackson` сохранились 127 полных пар запусков. Серия продолжена с того же номера. Повторены обе стороны прерванной пары. Частичные журналы сохранены отдельно и не использованы при расчёте. Между первой и второй частью была пауза. Для `jackson` две пары относятся к первой части, три к продолжению. [Манифест продолжения](five-runs-resume-127.json)

## Результаты

Журнал содержит 400 запусков. Из них 390 завершились с числом пар из CSV. Все 200 запусков GPU успешны. На CPU пять запусков `apache` завершились с кодом −7, а пять запусков `jackson` с кодом 1. В журналах CPU есть сообщения GraphBLAS −102. Медианы GPU для этих графов равны 19,335 и 164,807 с соответственно. Для остальных 38 графов есть медианы обеих реализаций. Измерения подтверждают количество пар. Сверка координат выполнялась в [предыдущих сериях](large-rdf-provenance.md).

Сверены контрольные суммы stdout и stderr всех 400 запусков. В PDF проверены 40 строк, прежние пять столбцов, медианы по исходному журналу и отсутствие удалённых строк и пояснений. SHA256 файла PDF `8420fd53836bce8ce5ab849a400e875ba3df9c52a3c97da8f79765bdd871fe8e`.

## Воспроизведение

Команды Linux из корня проекта. Для новой серии нужен свободный путь `d`.

```bash
set -euo pipefail
e=experiments/2026-12-11-cfra-architecture
d=data/flpq-all/architecture-2026-12-11/five-runs
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$e/compact-indexed-installed.sha256"
python3 -u "$e/run-five-runs.py" --out "$d" > "$d.log" 2>&1 || { tail -20 "$d.resume.log"; exit 1; }
sha256sum -c "$e/compact-indexed-installed.sha256"
```

При продолжении прерванной серии использован тот же вызов с `--resume` и вывод перенаправлен в `"$d.resume.log"`. Скопированы без изменений `manifest.json`, `resume-127.json` и `results.jsonl` из каталога вывода в `five-runs-builds.json`, `five-runs-resume-127.json` и `five-runs.jsonl` рядом со скриптами. Для воспроизведения PDF выполнено:

```powershell
python -X utf8 experiments/2026-12-11-cfra-architecture/make-five-runs-report.py
```

Отчёт сохраняется в `output/pdf/cfpq-flpq-table-five-runs.pdf`. Требуется ReportLab и Arial либо Liberation Sans.
