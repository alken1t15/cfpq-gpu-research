# CFPQ GPU Research

Исследование корректности и производительности GPU-алгоритма контекстно-свободной достижимости (CFPQ) на основе [CFRA](https://github.com/vano105/cfra).

## Рабочая CUDA-сборка

Сборка в WSL из корня проекта.

```bash
bash scripts/build-wsl-gpu.sh
```

Запуск общего исполняемого файла для любого входного графа.

```bash
src/cfra/build-gpu-cuda124/cfra --algo incremental --grammar path/to/grammar.cnf --graph path/to/graph.txt
```

CFRA выбирает оптимизированный путь по грамматике. [Исходники, проверка и замеры](experiments/2026-12-11-cfra-architecture/unified-gpu.md).

cuBool использует компактный обход строк при разреженном левом операнде и доступном рабочем буфере CUDA. [Последний каталог замеров и проверка пар](experiments/2026-12-11-cfra-architecture/cuda-sparse-left-mxm.md).

## Результаты

- Исправлено раскрытие индексированных шаблонов грамматики. На luindex после адаптации меток ответ изменился с 7472 на эталонные 9677 пар во всех трёх алгоритмах. [Протокол](experiments/2026-11-03-java/README.md).
- Изолированная CPU-оптимизация accumulated MxM дала 1.606× на incremental/luindex. Результат относится только к этой конфигурации. [Измерения и ограничения](experiments/2026-11-03-empty-union-trial/README.md).
- В CUDA-only сборку интегрирована маска редукции GPU MxM; C++ 2/2, примитивы 24/24, матричные границы 138/138, внешний каталог 13/13, включая luindex = 9677. Остаётся отдельная проблема nonaccumulate alias. [Интеграционная проверка](experiments/2026-11-06-row-mask-integration/README.md), [ограничения](docs/BUGS.md).

## Восстановление исходников

Все исходники CFRA, cuBool и GoogleTest уже включены в репозиторий. Достаточно обычного git clone. [Происхождение и версии](docs/SOURCE_ORIGINS.md).

CPU-сборка и штатные проверки: `wsl -d Ubuntu -- bash /mnt/d/semen_task_avtomat/scripts/wsl-cpu-smoke.sh`. GPU-сборка: scripts/build-wsl-gpu.sh. Скрипты экспериментов пока используют локальный путь `/mnt/d/semen_task_avtomat`; при размещении в другом каталоге его требуется адаптировать. Окружение, версии и фактические команды сохранены в протоколах experiments/.

## Материалы

- [Внешние источники](docs/LINKS.md).
- [План исследования](docs/BACKLOG.md) и [принятые решения](docs/DECISIONS.md).
- `scripts/` — сборка, проверки и эксперименты.
- `experiments/` — протоколы, сырые результаты, патчи и ограничения.
- `patches/` — коммиты исправлений CFRA в формате git format-patch.
- `reports/` — заготовка краткого отчёта.

Данные, бинарники и сборки хранятся локально. Маска редукции GPU MxM включена в исходники. Опытные CPU fast path, GPU alias и tile-кандидаты хранятся отдельно в экспериментах.
