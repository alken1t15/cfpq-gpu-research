# tradebeans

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
| 6 | 4,459786 | 3,074714 | +31,06 |
| 7 | 3,458216 | 2,317241 | +32,99 |
| 8 | - | - | - |
| 9 | - | - | - |
| 10 | - | - | - |
| 11 | - | - | - |
| 12 | - | - | - |
| 13 | - | - | - |
| 14 | 3,452707 | 2,670760 | +22,65 |
| 15 | 2,464132 | 1,862848 | +24,40 |
| 16 | - | - | - |
| 17 | - | - | - |
| 18 | - | - | - |
| 19 | - | - | - |
| 20 | - | - | - |
| 21 | - | - | - |
| 22 | 4,234189 | 3,049452 | +27,98 |
| 23 | 3,085075 | 2,257893 | +26,81 |
| 24 | - | - | - |
| 25 | - | - | - |
| 26 | - | - | - |
| 27 | - | - | - |
| 28 | - | - | - |
| 29 | - | - | - |
| 30 | 3,851140 | 2,980349 | +22,61 |
| 31 | 2,816223 | 2,104106 | +25,29 |
| -Am | 2,459594 | 1,875131 | +23,76 |

## Исходная грамматика

`java_points_to.cnf` · Эталонных пар 696316. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 1 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 2 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 3 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 4 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 5 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 6 | 4,697462029 | 4,422651181 | 4,467139096 | 4,323323249 | 4,388355249 | 4,459786161 | 0,142870039 | - | -81,32 | ok | exact |
| 7 | 3,491018767 | 3,456631874 | 3,423281560 | 3,495101823 | 3,425044444 | 3,458215694 | 0,034495877 | - | -40,60 | ok | exact |
| 8 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 9 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 10 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 11 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 12 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 13 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 14 | 3,426098849 | 3,452385699 | 3,486206449 | 3,417755074 | 3,481090186 | 3,452707251 | 0,031054599 | - | -40,38 | ok | exact |
| 15 | 2,520073359 | 2,449115988 | 2,442218857 | 2,437917217 | 2,471334637 | 2,464132012 | 0,033816397 | - | -0,18 | ok | exact |
| 16 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 17 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 18 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 19 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 20 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 21 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 22 | 4,182287012 | 4,343947975 | 4,169452264 | 4,292752940 | 4,182506541 | 4,234189346 | 0,079108321 | - | -72,15 | ok | exact |
| 23 | 3,038832501 | 3,036645785 | 3,166189353 | 3,095782357 | 3,087927468 | 3,085075493 | 0,052882133 | - | -25,43 | ok | exact |
| 24 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 25 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 26 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 27 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 28 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 29 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 30 | 3,802107285 | 3,878471166 | 3,797719411 | 3,927989496 | 3,849411541 | 3,851139780 | 0,054575159 | - | -56,58 | ok | exact |
| 31 | 2,749886988 | 2,851760877 | 2,871962268 | 2,891931615 | 2,715573152 | 2,816222980 | 0,078473657 | - | -14,50 | ok | exact |
| -Am | 2,504374074 | 2,416605662 | 2,452178857 | 2,479732651 | 2,445077233 | 2,459593695 | 0,033632344 | - | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | - | +26,87 | +1,043544090 | 4 |
| 2. Правила грамматики | - | - | - | 0 |
| 3. Произведения | - | - | - | 0 |
| 4. Дельты | - | +8,71 | +0,663266168 | 4 |
| 5. Хранение и слияние | - | -14,29 | -0,037946620 | 4 |

## Переписанная грамматика

`java_points_to_muravev2024.cnf` · Эталонных пар 696316. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 1 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 2 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 3 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 4 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 5 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 6 | 3,022263106 | 3,029842008 | 3,185711060 | 3,032352735 | 3,103401415 | 3,074714065 | 0,070182590 | - | -63,97 | ok | exact |
| 7 | 2,300805630 | 2,323495771 | 2,291304747 | 2,354109346 | 2,316489594 | 2,317241018 | 0,024195931 | - | -23,58 | ok | exact |
| 8 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 9 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 10 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 11 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 12 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 13 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 14 | 2,551187097 | 2,596917259 | 2,768459386 | 2,819656043 | 2,617580344 | 2,670760026 | 0,116505050 | - | -42,43 | ok | exact |
| 15 | 1,829688379 | 1,872097803 | 1,851275077 | 1,872712586 | 1,888468282 | 1,862848425 | 0,022763791 | - | +0,66 | ok | exact |
| 16 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 17 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 18 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 19 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 20 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 21 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 22 | 3,163515619 | 3,039843861 | 3,019113101 | 3,010997931 | 3,013788566 | 3,049451816 | 0,064756989 | - | -62,63 | ok | exact |
| 23 | 2,256656719 | 2,221096760 | 2,279166559 | 2,212613908 | 2,319930955 | 2,257892980 | 0,043894647 | - | -20,41 | ok | exact |
| 24 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 25 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 26 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 27 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 28 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 29 | - | - | - | - | - | - | - | - | - | memory_error | skipped |
| 30 | 2,917783581 | 2,932581189 | 3,141256570 | 2,911679413 | 2,998444267 | 2,980349004 | 0,096346241 | - | -58,94 | ok | exact |
| 31 | 2,093281355 | 2,104766466 | 2,091130093 | 2,137419258 | 2,093931023 | 2,104105639 | 0,019360311 | - | -12,21 | ok | exact |
| -Am | 1,885443837 | 1,842268271 | 1,882341290 | 1,930855055 | 1,834746836 | 1,875131058 | 0,038646969 | - | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | - | +29,40 | +0,808296712 | 4 |
| 2. Правила грамматики | - | - | - | 0 |
| 3. Произведения | - | - | - | 0 |
| 4. Дельты | - | +6,81 | +0,270309196 | 4 |
| 5. Хранение и слияние | - | -12,95 | -0,116558976 | 4 |
