# Контрольная точка CFRA CUDA 12.4 от 12 декабря 2026 года

Тег `checkpoint/cfra-cuda124-2026-12-12` указывает на `080c01863c3ccaa7eb5885e59dbb13c1b7694732` в истории `research/cfra-unified-gpu`. Сохранена штатная Release-сборка для SM 86 с пакетным чтением счётчиков cuBool. [Замеры и проверки пар](cuda-shared-right-batch.md) и [хеши штатных файлов](cuda-shared-right-batch-installed.sha256) относятся к этой версии.

## Запуск копии

Каталог `build/checkpoints/cfra-cuda124-2026-12-12-080c018` хранится локально. В Linux из корня проекта можно проверить копию и запустить вложенный тест. Ожидается одна пара.

```bash
cpdir=build/checkpoints/cfra-cuda124-2026-12-12-080c018
(cd "$cpdir" && sha256sum -c SHA256SUMS)
bash "$cpdir/run.sh" --algo incremental \
  --graph "$cpdir/tests/name_projection_nested/graph.txt" \
  --grammar "$cpdir/tests/name_projection_nested/grammar.cnf"
```

Используйте `run.sh` и для других входов. В самом `cfra` указан абсолютный RUNPATH к рабочему каталогу. Скрипт проверяет SHA256 обоих файлов, снимает `LD_PRELOAD` и задаёт `LD_LIBRARY_PATH` на сохранённый каталог cuBool. Загрузку именно этой библиотеки подтвердили `ldd` и `LD_DEBUG=libs`. При сохранении копия прошла 60 из 60 сценариев `scripts/check-edge-cases.py` по количеству пар. Журнал находится в `tests/results.json`. Повторных замеров скорости при сохранении не проводили.

## Восстановление

В Git доступны исходники по тегу и контрольные суммы. Бинарные файлы и архивы остаются на диске. Архив `build-gpu-cuda124.tar.gz` содержит весь каталог `src/cfra/build-gpu-cuda124`. При создании `tar -d` подтвердил совпадение с оригиналом. Архив `sources-080c018.tar.gz` содержит версию `src/cfra` из Git и скрипты сборки и проверки малых графов.

Чтобы извлечь сборку отдельно от действующей, в той же оболочке Linux выполните команды ниже. Сохранённые пути CMake привязаны к исходному расположению проекта. Для новой сборки из исходников используйте чистый каталог.

```bash
restore=$(mktemp -d)
tar -xzf "$cpdir/build-gpu-cuda124.tar.gz" -C "$restore"
manifest="$PWD/$cpdir/cuda-shared-right-batch-installed.sha256"
(cd "$restore" && sha256sum -c "$manifest")
```

SHA256 архива сборки `9fb2bd0241f45180292160aaf6700b31b1aa2109faa44c1d1788e46573a2017b` также записан в аннотации тега. Повторная компиляция может изменить хеши ELF. Для побайтового сравнения нужна сохранённая копия.
