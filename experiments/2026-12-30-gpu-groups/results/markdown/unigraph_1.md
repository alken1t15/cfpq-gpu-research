# unigraph_1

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

`unigraph_1.cnf` · Эталонных пар 376578. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,031892967 | 0,034694676 | 0,051868492 | 0,048947437 | 0,062389268 | 0,045958568 | 0,012634722 | +0,00 | +19,35 | ok | exact |
| 1 | 0,062443917 | 0,066187976 | 0,055031858 | 0,062144652 | 0,049634182 | 0,059088517 | 0,006649096 | -28,57 | -3,70 | ok | exact |
| 2 | 0,031495326 | 0,058939164 | 0,057254336 | 0,057045264 | 0,042703530 | 0,049487524 | 0,012005395 | -7,68 | +13,15 | ok | exact |
| 3 | 0,050537040 | 0,060669215 | 0,054990943 | 0,059078817 | 0,050405906 | 0,055136384 | 0,004735703 | -19,97 | +3,24 | ok | exact |
| 4 | 0,035748205 | 0,048814412 | 0,047932601 | 0,052195420 | 0,051702475 | 0,047278623 | 0,006698549 | -2,87 | +17,03 | ok | exact |
| 5 | 0,050281610 | 0,064085643 | 0,059836374 | 0,047741397 | 0,052067787 | 0,054802562 | 0,006879188 | -19,24 | +3,82 | ok | exact |
| 6 | 0,054535192 | 0,051091847 | 0,063644694 | 0,052141062 | 0,053435664 | 0,054969692 | 0,005020869 | -19,61 | +3,53 | ok | exact |
| 7 | 0,045518471 | 0,045650620 | 0,059213773 | 0,061058675 | 0,052560121 | 0,052800332 | 0,007306402 | -14,89 | +7,34 | ok | exact |
| 8 | 0,054461081 | 0,059746894 | 0,064922937 | 0,053546396 | 0,056267349 | 0,057788931 | 0,004639950 | -25,74 | -1,42 | ok | exact |
| 9 | 0,058417216 | 0,068144713 | 0,064782131 | 0,065270702 | 0,051700870 | 0,061663126 | 0,006605608 | -34,17 | -8,22 | ok | exact |
| 10 | 0,061429248 | 0,048711825 | 0,047660121 | 0,056432247 | 0,042693470 | 0,051385382 | 0,007465335 | -11,81 | +9,82 | ok | exact |
| 11 | 0,061959268 | 0,046373623 | 0,049133978 | 0,049581629 | 0,029957870 | 0,047401274 | 0,011456655 | -3,14 | +16,81 | ok | exact |
| 12 | 0,053913534 | 0,037264694 | 0,049401676 | 0,042752839 | 0,059040324 | 0,048474613 | 0,008667130 | -5,47 | +14,93 | ok | exact |
| 13 | 0,033249581 | 0,055983505 | 0,050621070 | 0,057581417 | 0,053380169 | 0,050163148 | 0,009817522 | -9,15 | +11,97 | ok | exact |
| 14 | 0,054126143 | 0,044319241 | 0,053854789 | 0,056887773 | 0,046937290 | 0,051225047 | 0,005326194 | -11,46 | +10,10 | ok | exact |
| 15 | 0,061073054 | 0,055088251 | 0,049808869 | 0,053286784 | 0,051456929 | 0,054142777 | 0,004348906 | -17,81 | +4,98 | ok | exact |
| 16 | 0,030113555 | 0,057685563 | 0,049075641 | 0,050372348 | 0,049754557 | 0,047400333 | 0,010268892 | -3,14 | +16,81 | ok | exact |
| 17 | 0,057648853 | 0,066703440 | 0,030704319 | 0,057165812 | 0,045478119 | 0,051540109 | 0,013872362 | -12,14 | +9,55 | ok | exact |
| 18 | 0,051223238 | 0,071962006 | 0,062258870 | 0,052984861 | 0,052894145 | 0,058264624 | 0,008801581 | -26,78 | -2,25 | ok | exact |
| 19 | 0,035838381 | 0,052072164 | 0,050876660 | 0,046340532 | 0,031410022 | 0,043307552 | 0,009228333 | +5,77 | +24,00 | ok | exact |
| 20 | 0,061361010 | 0,055012400 | 0,049984939 | 0,054485074 | 0,050718452 | 0,054312375 | 0,004523442 | -18,18 | +4,68 | ok | exact |
| 21 | 0,050986625 | 0,049497309 | 0,052786053 | 0,049695370 | 0,052614771 | 0,051116026 | 0,001556477 | -11,22 | +10,29 | ok | exact |
| 22 | 0,046460490 | 0,055417707 | 0,057697663 | 0,052348390 | 0,053777604 | 0,053140371 | 0,004231113 | -15,63 | +6,74 | ok | exact |
| 23 | 0,065194401 | 0,051613543 | 0,058345204 | 0,041640654 | 0,050300821 | 0,053418925 | 0,008869043 | -16,23 | +6,25 | ok | exact |
| 24 | 0,052758733 | 0,060267411 | 0,055230751 | 0,049205080 | 0,049901812 | 0,053472757 | 0,004492561 | -16,35 | +6,16 | ok | exact |
| 25 | 0,050655170 | 0,044229665 | 0,045834492 | 0,030431399 | 0,059032493 | 0,046036644 | 0,010452901 | -0,17 | +19,21 | ok | exact |
| 26 | 0,054920094 | 0,066435117 | 0,036546016 | 0,053198498 | 0,045432171 | 0,051306379 | 0,011156751 | -11,64 | +9,96 | ok | exact |
| 27 | 0,055110121 | 0,045925989 | 0,051180685 | 0,052052890 | 0,056209466 | 0,052095830 | 0,004028468 | -13,35 | +8,57 | ok | exact |
| 28 | 0,051887522 | 0,060912966 | 0,040992158 | 0,043572795 | 0,066245766 | 0,052722241 | 0,010862524 | -14,72 | +7,48 | ok | exact |
| 29 | 0,050734470 | 0,050866827 | 0,052984423 | 0,053007141 | 0,051279776 | 0,051774527 | 0,001132873 | -12,65 | +9,14 | ok | exact |
| 30 | 0,060911326 | 0,063908152 | 0,053746145 | 0,055018074 | 0,047277100 | 0,056172159 | 0,006493166 | -22,22 | +1,42 | ok | exact |
| 31 | 0,059289658 | 0,047951471 | 0,061486618 | 0,057698487 | 0,032503699 | 0,051785987 | 0,011956955 | -12,68 | +9,12 | ok | exact |
| -Am | 0,069144184 | 0,062113290 | 0,048188879 | 0,053690757 | 0,051771378 | 0,056981698 | 0,008508095 | -23,98 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -28,57 | +7,81 | -0,000182131 | 16 |
| 2. Правила грамматики | -7,68 | -0,02 | -0,000152946 | 16 |
| 3. Произведения | -2,87 | +0,59 | -0,000435342 | 16 |
| 4. Дельты | -25,74 | +3,06 | -0,000349269 | 16 |
| 5. Хранение и слияние | -3,14 | +4,35 | +0,000868729 | 16 |
