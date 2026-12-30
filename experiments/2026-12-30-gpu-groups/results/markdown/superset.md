# superset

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

## Исходная грамматика

`prov_derivation.cnf` · Эталонных пар 97460. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,116206191 | 0,117438534 | 0,111913130 | 0,116277257 | 0,120954052 | 0,116557833 | 0,003235661 | +0,00 | -23,76 | ok | exact |
| 1 | 0,100718941 | 0,119116078 | 0,117563741 | 0,111414451 | 0,112443011 | 0,112251244 | 0,007229792 | +3,69 | -19,18 | ok | exact |
| 2 | 0,107395454 | 0,108763135 | 0,109563156 | 0,106263104 | 0,107739366 | 0,107944843 | 0,001270909 | +7,39 | -14,61 | ok | exact |
| 3 | 0,114212740 | 0,106000369 | 0,107762800 | 0,101069190 | 0,106630590 | 0,107135138 | 0,004712335 | +8,08 | -13,75 | ok | exact |
| 4 | 0,113630068 | 0,118173405 | 0,112985661 | 0,116950012 | 0,120769244 | 0,116501678 | 0,003233277 | +0,05 | -23,70 | ok | exact |
| 5 | 0,116808034 | 0,106767507 | 0,113086687 | 0,095164826 | 0,107308327 | 0,107827076 | 0,008216530 | +7,49 | -14,49 | ok | exact |
| 6 | 0,110426203 | 0,102356258 | 0,097156302 | 0,102802435 | 0,082291131 | 0,099006466 | 0,010474569 | +15,06 | -5,12 | ok | exact |
| 7 | 0,102876843 | 0,106878782 | 0,110605075 | 0,104563233 | 0,105700026 | 0,106124792 | 0,002907297 | +8,95 | -12,68 | ok | exact |
| 8 | 0,104131393 | 0,105047518 | 0,106874685 | 0,104717886 | 0,101440923 | 0,104442481 | 0,001966193 | +10,39 | -10,89 | ok | exact |
| 9 | 0,106182759 | 0,096392575 | 0,108329459 | 0,099560657 | 0,100598383 | 0,102212767 | 0,004916536 | +12,31 | -8,53 | ok | exact |
| 10 | 0,091396724 | 0,100947503 | 0,097244840 | 0,098371725 | 0,089172786 | 0,095426716 | 0,004944952 | +18,13 | -1,32 | ok | exact |
| 11 | 0,099775302 | 0,097042997 | 0,099782037 | 0,093372627 | 0,098941613 | 0,097782915 | 0,002706788 | +16,11 | -3,82 | ok | exact |
| 12 | 0,093683944 | 0,099809138 | 0,104260673 | 0,103332455 | 0,100909606 | 0,100399163 | 0,004159877 | +13,86 | -6,60 | ok | exact |
| 13 | 0,100349318 | 0,097123606 | 0,105211942 | 0,106330227 | 0,109824662 | 0,103767951 | 0,005029127 | +10,97 | -10,18 | ok | exact |
| 14 | 0,090910319 | 0,077070772 | 0,092343360 | 0,099521835 | 0,098179991 | 0,091605255 | 0,008918777 | +21,41 | +2,74 | ok | exact |
| 15 | 0,090037500 | 0,091806832 | 0,093389366 | 0,095911911 | 0,104894384 | 0,095207999 | 0,005829472 | +18,32 | -1,09 | ok | exact |
| 16 | 0,109275686 | 0,127864976 | 0,108418848 | 0,093640337 | 0,106167729 | 0,109073515 | 0,012249643 | +6,42 | -15,81 | ok | exact |
| 17 | 0,102955773 | 0,106840747 | 0,103585351 | 0,104269254 | 0,113459879 | 0,106222201 | 0,004307061 | +8,87 | -12,78 | ok | exact |
| 18 | 0,100517452 | 0,111389237 | 0,104749224 | 0,104814569 | 0,102169291 | 0,104727955 | 0,004142938 | +10,15 | -11,20 | ok | exact |
| 19 | 0,101424794 | 0,103563198 | 0,118261246 | 0,106849058 | 0,105617302 | 0,107143120 | 0,006548710 | +8,08 | -13,76 | ok | exact |
| 20 | 0,107181086 | 0,106439272 | 0,108737310 | 0,105390824 | 0,108350711 | 0,107219841 | 0,001372741 | +8,01 | -13,84 | ok | exact |
| 21 | 0,108014330 | 0,088288107 | 0,102332380 | 0,089629583 | 0,111903211 | 0,100033522 | 0,010677831 | +14,18 | -6,21 | ok | exact |
| 22 | 0,094099750 | 0,100815590 | 0,102513662 | 0,105455616 | 0,103368094 | 0,101250542 | 0,004332585 | +13,13 | -7,50 | ok | exact |
| 23 | 0,081460457 | 0,105049456 | 0,098698870 | 0,094218180 | 0,103206268 | 0,096526646 | 0,009411340 | +17,19 | -2,49 | ok | exact |
| 24 | 0,104952846 | 0,093864753 | 0,095246827 | 0,097946291 | 0,096549461 | 0,097712036 | 0,004321881 | +16,17 | -3,75 | ok | exact |
| 25 | 0,097134360 | 0,080939536 | 0,100385551 | 0,097201088 | 0,102124088 | 0,095556925 | 0,008445456 | +18,02 | -1,46 | ok | exact |
| 26 | 0,093765069 | 0,085433832 | 0,068690857 | 0,089307578 | 0,085702095 | 0,084579886 | 0,009502217 | +27,44 | +10,20 | ok | exact |
| 27 | 0,098111641 | 0,085629125 | 0,097596507 | 0,093606291 | 0,068519707 | 0,088692654 | 0,012333620 | +23,91 | +5,83 | ok | exact |
| 28 | 0,093618331 | 0,095959659 | 0,095456182 | 0,093675802 | 0,095958245 | 0,094933644 | 0,001192453 | +18,55 | -0,80 | ok | exact |
| 29 | 0,096465054 | 0,096818122 | 0,109128622 | 0,097868267 | 0,090844407 | 0,098224894 | 0,006681431 | +15,73 | -4,29 | ok | exact |
| 30 | 0,083983346 | 0,094865736 | 0,090729893 | 0,089639668 | 0,092348587 | 0,090313446 | 0,004048540 | +22,52 | +4,11 | ok | exact |
| 31 | 0,097264781 | 0,080546366 | 0,088179817 | 0,092769383 | 0,083104656 | 0,088373001 | 0,006845453 | +24,18 | +6,17 | ok | exact |
| -Am | 0,092622261 | 0,098714568 | 0,104865116 | 0,096057940 | 0,078656642 | 0,094183305 | 0,009768083 | +19,20 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +3,69 | +2,15 | +0,000538278 | 16 |
| 2. Правила грамматики | +7,39 | +10,03 | +0,006943462 | 16 |
| 3. Произведения | +0,05 | +0,36 | +0,002509144 | 16 |
| 4. Дельты | +10,39 | +8,45 | +0,011019667 | 16 |
| 5. Хранение и слияние | +6,42 | +7,18 | +0,005850656 | 16 |
