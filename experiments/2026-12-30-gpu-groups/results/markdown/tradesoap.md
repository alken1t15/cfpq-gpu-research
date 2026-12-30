# tradesoap

[Все графы](README.md)

Флаги обозначают разрешённые оптимизации. Знак плюс в столбцах экономии означает ускорение. Все значения времени указаны в секундах.

## Конфигурации

| № | Группы | Ключ | Включённые флаги |
|---|---|---|---|
| 0 | нет | `-n` | none |
| 1 | 1 | `-eSwP` | empty, support, witness, project |
| 2 | 2 | `-psFm` | prefix, share, factor, middle |
| 3 | 1+2 | `-eSwPpsFm` | empty, support, witness, project, prefix, share, factor, middle |
| 4 | 3 | `-Bcbf` | batch, compact, block, format |
| 5 | 1+3 | `-eSwPBcbf` | empty, support, witness, project, batch, compact, block, format |
| 6 | 2+3 | `-psFmBcbf` | prefix, share, factor, middle, batch, compact, block, format |
| 7 | 1+2+3 | `-eSwPpsFmBcbf` | empty, support, witness, project, prefix, share, factor, middle, batch, compact, block, format |
| 8 | 4 | `-drD` | delta, reuse, disjoint |
| 9 | 1+4 | `-eSwPdrD` | empty, support, witness, project, delta, reuse, disjoint |
| 10 | 2+4 | `-psFmdrD` | prefix, share, factor, middle, delta, reuse, disjoint |
| 11 | 1+2+4 | `-eSwPpsFmdrD` | empty, support, witness, project, prefix, share, factor, middle, delta, reuse, disjoint |
| 12 | 3+4 | `-BcbfdrD` | batch, compact, block, format, delta, reuse, disjoint |
| 13 | 1+3+4 | `-eSwPBcbfdrD` | empty, support, witness, project, batch, compact, block, format, delta, reuse, disjoint |
| 14 | 2+3+4 | `-psFmBcbfdrD` | prefix, share, factor, middle, batch, compact, block, format, delta, reuse, disjoint |
| 15 | 1+2+3+4 | `-eSwPpsFmBcbfdrD` | empty, support, witness, project, prefix, share, factor, middle, batch, compact, block, format, delta, reuse, disjoint |
| 16 | 5 | `-lR` | lazy, borrow |
| 17 | 1+5 | `-eSwPlR` | empty, support, witness, project, lazy, borrow |
| 18 | 2+5 | `-psFmlR` | prefix, share, factor, middle, lazy, borrow |
| 19 | 1+2+5 | `-eSwPpsFmlR` | empty, support, witness, project, prefix, share, factor, middle, lazy, borrow |
| 20 | 3+5 | `-BcbflR` | batch, compact, block, format, lazy, borrow |
| 21 | 1+3+5 | `-eSwPBcbflR` | empty, support, witness, project, batch, compact, block, format, lazy, borrow |
| 22 | 2+3+5 | `-psFmBcbflR` | prefix, share, factor, middle, batch, compact, block, format, lazy, borrow |
| 23 | 1+2+3+5 | `-eSwPpsFmBcbflR` | empty, support, witness, project, prefix, share, factor, middle, batch, compact, block, format, lazy, borrow |
| 24 | 4+5 | `-drDlR` | delta, reuse, disjoint, lazy, borrow |
| 25 | 1+4+5 | `-eSwPdrDlR` | empty, support, witness, project, delta, reuse, disjoint, lazy, borrow |
| 26 | 2+4+5 | `-psFmdrDlR` | prefix, share, factor, middle, delta, reuse, disjoint, lazy, borrow |
| 27 | 1+2+4+5 | `-eSwPpsFmdrDlR` | empty, support, witness, project, prefix, share, factor, middle, delta, reuse, disjoint, lazy, borrow |
| 28 | 3+4+5 | `-BcbfdrDlR` | batch, compact, block, format, delta, reuse, disjoint, lazy, borrow |
| 29 | 1+3+4+5 | `-eSwPBcbfdrDlR` | empty, support, witness, project, batch, compact, block, format, delta, reuse, disjoint, lazy, borrow |
| 30 | 2+3+4+5 | `-psFmBcbfdrDlR` | prefix, share, factor, middle, batch, compact, block, format, delta, reuse, disjoint, lazy, borrow |
| 31 | 1+2+3+4+5 | `-eSwPpsFmBcbfdrDlR` | empty, support, witness, project, prefix, share, factor, middle, batch, compact, block, format, delta, reuse, disjoint, lazy, borrow |
| -Am | контроль | `-Am` | empty, batch, prefix, share, factor, compact, delta, reuse, project, support, witness, disjoint, middle |

## Замена грамматики

| № | Исходная, с | Переписанная, с | Экономия, % |
|---|---:|---:|---:|
| 0 | - | - | - |
| 1 | - | - | - |
| 2 | - | - | - |
| 3 | - | - | - |
| 4 | - | - | - |
| 5 | - | - | - |
| 6 | 4,484377 | 3,068219 | +31,58 |
| 7 | 3,439838 | 2,377957 | +30,87 |
| 8 | - | - | - |
| 9 | - | - | - |
| 10 | - | - | - |
| 11 | - | - | - |
| 12 | - | - | - |
| 13 | - | - | - |
| 14 | 3,550379 | 2,601424 | +26,73 |
| 15 | 2,519900 | 1,882346 | +25,30 |
| 16 | - | - | - |
| 17 | - | - | - |
| 18 | - | - | - |
| 19 | - | - | - |
| 20 | - | - | - |
| 21 | - | - | - |
| 22 | 4,223680 | 3,164064 | +25,09 |
| 23 | 3,179122 | 2,274998 | +28,44 |
| 24 | - | - | - |
| 25 | - | - | - |
| 26 | - | - | - |
| 27 | - | - | - |
| 28 | - | - | - |
| 29 | - | - | - |
| 30 | 3,865320 | 2,902668 | +24,90 |
| 31 | 2,814913 | 2,146049 | +23,76 |
| -Am | 2,505049 | 1,902546 | +24,05 |

## Исходная грамматика

`java_points_to.cnf` · Эталонных пар 698567. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 1 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 2 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 3 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 4 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 5 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 6 | 4,426292138 | 4,458862331 | 4,509448891 | 4,406268952 | 4,621014915 | 4,484377445 | 0,085767471 | - | -79,01 | ok | exact |
| 7 | 3,454330792 | 3,439399689 | 3,472317071 | 3,407524305 | 3,425617202 | 3,439837812 | 0,025057580 | - | -37,32 | ok | exact |
| 8 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 9 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 10 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 11 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 12 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 13 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 14 | 3,502065634 | 3,665147813 | 3,419154889 | 3,629322693 | 3,536202702 | 3,550378746 | 0,098943043 | - | -41,73 | ok | exact |
| 15 | 2,597011217 | 2,456138157 | 2,576805904 | 2,467747354 | 2,501798875 | 2,519900301 | 0,063830916 | - | -0,59 | ok | exact |
| 16 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 17 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 18 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 19 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 20 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 21 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 22 | 4,424258325 | 4,101743737 | 4,143226603 | 4,200834724 | 4,248338247 | 4,223680327 | 0,125202637 | - | -68,61 | ok | exact |
| 23 | 3,102589083 | 3,117429048 | 3,533763341 | 3,084309790 | 3,057520964 | 3,179122445 | 0,199505611 | - | -26,91 | ok | exact |
| 24 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 25 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 26 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 27 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 28 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 29 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 30 | 3,838272846 | 3,824030496 | 3,792435443 | 3,999404575 | 3,872455613 | 3,865319795 | 0,080277831 | - | -54,30 | ok | exact |
| 31 | 2,733448125 | 2,792377966 | 2,873217700 | 2,912806061 | 2,762716741 | 2,814913319 | 0,075583220 | - | -12,37 | ok | exact |
| -Am | 2,596084518 | 2,497242600 | 2,499801905 | 2,462308026 | 2,469806118 | 2,505048633 | 0,053490160 | - | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | - | +27,18 | +1,042495609 | 4 |
| 2. Правила грамматики | - | - | - | 0 |
| 3. Произведения | - | - | - | 0 |
| 4. Дельты | - | +11,46 | +0,644126467 | 4 |
| 5. Хранение и слияние | - | -11,71 | -0,022135395 | 4 |

## Переписанная грамматика

`java_points_to_muravev2024.cnf` · Эталонных пар 698567. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 1 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 2 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 3 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 4 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 5 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 6 | 3,231441569 | 3,045590133 | 2,980632382 | 3,034865026 | 3,048566805 | 3,068219183 | 0,095293999 | - | -61,27 | ok | exact |
| 7 | 2,294073904 | 2,329007690 | 2,379049654 | 2,509977226 | 2,377678403 | 2,377957375 | 0,081949711 | - | -24,99 | ok | exact |
| 8 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 9 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 10 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 11 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 12 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 13 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 14 | 2,637377617 | 2,575112440 | 2,582265343 | 2,620816364 | 2,591546468 | 2,601423646 | 0,026578395 | - | -36,73 | ok | exact |
| 15 | 1,842771810 | 1,865047195 | 1,875035669 | 2,002009536 | 1,826863987 | 1,882345639 | 0,069491765 | - | +1,06 | ok | exact |
| 16 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 17 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 18 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 19 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 20 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 21 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 22 | 3,019406248 | 3,340670155 | 3,154994538 | 3,264211833 | 3,041038894 | 3,164064334 | 0,139070683 | - | -66,31 | ok | exact |
| 23 | 2,347442148 | 2,264197099 | 2,249726174 | 2,240210839 | 2,273411797 | 2,274997611 | 0,042473939 | - | -19,58 | ok | exact |
| 24 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 25 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 26 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 27 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 28 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 29 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 30 | 2,859545279 | 2,941595423 | 2,871711847 | 2,984699088 | 2,855788222 | 2,902667972 | 0,057576058 | - | -52,57 | ok | exact |
| 31 | 2,158801429 | 2,109706303 | 2,141470392 | 2,207753501 | 2,112514454 | 2,146049216 | 0,040113560 | - | -12,80 | ok | exact |
| -Am | 1,920594256 | 1,850389838 | 1,998672527 | 1,885504160 | 1,857570086 | 1,902546173 | 0,060414343 | - | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | - | +26,07 | +0,763756323 | 4 |
| 2. Правила грамматики | - | - | - | 0 |
| 3. Произведения | - | - | - | 0 |
| 4. Дельты | - | +5,67 | +0,338188008 | 4 |
| 5. Хранение и слияние | - | -14,01 | -0,139458322 | 4 |
