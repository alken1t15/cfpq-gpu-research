# jackson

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
| 6 | 27,062540 | 17,024892 | +37,09 |
| 7 | 28,154445 | 16,737342 | +40,55 |
| 8 | - | - | - |
| 9 | - | - | - |
| 10 | - | - | - |
| 11 | - | - | - |
| 12 | - | - | - |
| 13 | - | - | - |
| 14 | 20,794200 | 14,175039 | +31,83 |
| 15 | 21,839146 | 13,862672 | +36,52 |
| 16 | - | - | - |
| 17 | - | - | - |
| 18 | - | - | - |
| 19 | - | - | - |
| 20 | - | - | - |
| 21 | - | - | - |
| 22 | 19,669497 | 14,254136 | +27,53 |
| 23 | 20,693301 | 13,918862 | +32,74 |
| 24 | - | - | - |
| 25 | - | - | - |
| 26 | - | - | - |
| 27 | - | - | - |
| 28 | - | - | - |
| 29 | - | - | - |
| 30 | 18,196555 | 13,505510 | +25,78 |
| 31 | 19,271488 | 13,254061 | +31,22 |
| -Am | 21,864740 | 13,881699 | +36,51 |

## Исходная грамматика

`java_points_to.cnf` · Эталонных пар 3108775. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 1 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 2 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 3 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 4 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 5 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 6 | 27,063740547 | 27,027278103 | 26,986077833 | 27,051185351 | 27,184417815 | 27,062539930 | 0,074287340 | - | -23,77 | ok | exact |
| 7 | 28,303966985 | 28,168257766 | 28,031052825 | 28,124458428 | 28,144490298 | 28,154445260 | 0,098452445 | - | -28,77 | ok | exact |
| 8 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 9 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 10 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 11 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 12 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 13 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 14 | 20,780649931 | 20,813303315 | 20,769012200 | 20,690088706 | 20,917945521 | 20,794199935 | 0,082666622 | - | +4,90 | ok | exact |
| 15 | 21,791282389 | 21,948390751 | 21,830372811 | 21,758434991 | 21,867251272 | 21,839146443 | 0,073495719 | - | +0,12 | ok | exact |
| 16 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 17 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 18 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 19 | - | - | - | - | - | - | - | - | - | timeout | skipped |
| 20 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 21 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 22 | 19,515791578 | 19,953112534 | 19,772385126 | 19,451018564 | 19,655177584 | 19,669497077 | 0,201610371 | - | +10,04 | ok | exact |
| 23 | 20,658759279 | 20,739106198 | 20,718350833 | 20,557611605 | 20,792674696 | 20,693300522 | 0,089729432 | - | +5,36 | ok | exact |
| 24 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 25 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 26 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 27 | - | - | - | - | - | - | - | - | - | timeout | skipped |
| 28 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 29 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 30 | 18,431712280 | 18,185240528 | 18,110256302 | 18,216308548 | 18,039257847 | 18,196555101 | 0,148329891 | - | +16,78 | ok | exact |
| 31 | 19,296108805 | 19,207070724 | 19,533978161 | 19,145898401 | 19,174383755 | 19,271487969 | 0,157209125 | - | +11,86 | ok | exact |
| -Am | 21,864983417 | 21,970816927 | 22,005379999 | 21,576059109 | 21,906461895 | 21,864740269 | 0,170374115 | - | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | - | -5,91 | -1,058897038 | 4 |
| 2. Правила грамматики | - | - | - | 0 |
| 3. Произведения | - | - | - | 0 |
| 4. Дельты | - | +6,87 | +3,869598336 | 4 |
| 5. Хранение и слияние | - | +11,76 | +5,004872724 | 4 |

## Переписанная грамматика

`java_points_to_muravev2024.cnf` · Эталонных пар 3108775. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 1 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 2 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 3 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 4 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 5 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 6 | 17,028855291 | 17,049772575 | 17,066375589 | 16,915278940 | 17,064178625 | 17,024892204 | 0,063075551 | - | -22,64 | ok | exact |
| 7 | 16,711886255 | 16,793249403 | 16,760233373 | 16,733204601 | 16,688135989 | 16,737341924 | 0,041036561 | - | -20,57 | ok | exact |
| 8 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 9 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 10 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 11 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 12 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 13 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 14 | 14,130060941 | 14,130519699 | 14,273087624 | 14,146150352 | 14,195376840 | 14,175039091 | 0,060964556 | - | -2,11 | ok | exact |
| 15 | 13,847192805 | 13,860326790 | 13,812227619 | 13,880881123 | 13,912730416 | 13,862671751 | 0,037507193 | - | +0,14 | ok | exact |
| 16 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 17 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 18 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 19 | - | - | - | - | - | - | - | - | - | timeout | skipped |
| 20 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 21 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 22 | 14,402481234 | 14,380036600 | 14,165281185 | 14,173189316 | 14,149689705 | 14,254135608 | 0,125711815 | - | -2,68 | ok | exact |
| 23 | 14,132208311 | 13,949269795 | 13,819265331 | 13,742685482 | 13,950880946 | 13,918861973 | 0,148680999 | - | -0,27 | ok | exact |
| 24 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 25 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 26 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 27 | - | - | - | - | - | - | - | - | - | timeout | skipped |
| 28 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 29 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 30 | 13,459381846 | 13,499168565 | 13,482329808 | 13,556088757 | 13,530582784 | 13,505510352 | 0,038380323 | - | +2,71 | ok | exact |
| 31 | 13,285483775 | 13,216155382 | 13,289005514 | 13,207973841 | 13,271684900 | 13,254060682 | 0,038987093 | - | +4,52 | ok | exact |
| -Am | 13,772161289 | 13,765921398 | 13,811948306 | 14,195157188 | 13,863308398 | 13,881699316 | 0,179487028 | - | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | - | +1,86 | +0,296660231 | 4 |
| 2. Правила грамматики | - | - | - | 0 |
| 3. Произведения | - | - | - | 0 |
| 4. Дельты | - | +4,78 | +1,784487458 | 4 |
| 5. Хранение и слияние | - | +4,39 | +1,716844089 | 4 |
