# CFRA · CFL-достижимость на GPU

CUDA-реализация контекстно-свободной достижимости на CFRA и cuBool. Сравнение с FastMatrix на 40 графах FLPQ.

[CUDA-сборка](https://github.com/alken1t15/cfpq-gpu-research/releases/tag/cfra-cuda124-f7b618ad) · [PDF-отчёт](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cfra-unified-gpu/reports/cfpq-flpq-table-five-runs.pdf) · [Скрипт запуска](https://github.com/alken1t15/cfpq-gpu-research/blob/research/cfra-unified-gpu/scripts/run-flpq.py)

## Быстрый запуск

Нужны Linux x86_64, NVIDIA с драйвером для CUDA 12.4, Python 3, curl, Git, CMake 3.23+, GCC с OpenMP и Make.

```bash
git clone --branch research/cfra-unified-gpu https://github.com/alken1t15/cfpq-gpu-research.git
cd cfpq-gpu-research
python3 scripts/run-flpq.py all --graph atom --out data/run-atom
```

Команда скачивает сборку и граф, при необходимости собирает FastMatrix, запускает тесты и делает по пять замеров CPU и GPU. Результаты сохраняются в `data/run-atom/summary.csv`. Для всех 40 графов уберите `--graph atom`.

Окружение и остальные команды описаны в [README актуальной версии](https://github.com/alken1t15/cfpq-gpu-research/tree/research/cfra-unified-gpu#readme).
