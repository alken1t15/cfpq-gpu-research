# atom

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

`nested_parentheses_subClassOf_type.cnf` · Эталонных пар 6. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,034098932 | 0,036191086 | 0,029060170 | 0,024818991 | 0,032340064 | 0,031301849 | 0,004468187 | +0,00 | -9,91 | ok | exact |
| 1 | 0,036612831 | 0,033668151 | 0,033626989 | 0,034311573 | 0,037902408 | 0,035224390 | 0,001930437 | -12,53 | -23,68 | ok | exact |
| 2 | 0,032117334 | 0,034953422 | 0,033880277 | 0,015236925 | 0,017647891 | 0,026767170 | 0,009517656 | +14,49 | +6,01 | ok | exact |
| 3 | 0,011113862 | 0,026053896 | 0,044205031 | 0,033889350 | 0,032864778 | 0,029625383 | 0,012213447 | +5,36 | -4,02 | ok | exact |
| 4 | 0,012418786 | 0,011005437 | 0,030110340 | 0,030602825 | 0,032587509 | 0,023344979 | 0,010671420 | +25,42 | +18,03 | ok | exact |
| 5 | 0,020849397 | 0,033504919 | 0,034399370 | 0,032732649 | 0,026597837 | 0,029616834 | 0,005781013 | +5,38 | -3,99 | ok | exact |
| 6 | 0,028438774 | 0,036079404 | 0,035619661 | 0,032924625 | 0,031770564 | 0,032966606 | 0,003108929 | -5,32 | -15,76 | ok | exact |
| 7 | 0,042642004 | 0,033309700 | 0,035128453 | 0,029445008 | 0,033786078 | 0,034862249 | 0,004835041 | -11,37 | -22,41 | ok | exact |
| 8 | 0,038714592 | 0,014303875 | 0,023564738 | 0,034772345 | 0,034931171 | 0,029257344 | 0,010100236 | +6,53 | -2,73 | ok | exact |
| 9 | 0,011991295 | 0,037310745 | 0,032023090 | 0,034422163 | 0,030727725 | 0,029295004 | 0,009993165 | +6,41 | -2,86 | ok | exact |
| 10 | 0,028773736 | 0,023501089 | 0,038771355 | 0,023885169 | 0,027522117 | 0,028490693 | 0,006180964 | +8,98 | -0,04 | ok | exact |
| 11 | 0,030876527 | 0,022587970 | 0,031282512 | 0,033670242 | 0,033919280 | 0,030467306 | 0,004612236 | +2,67 | -6,98 | ok | exact |
| 12 | 0,030367676 | 0,032443527 | 0,032456364 | 0,029491878 | 0,034878917 | 0,031927672 | 0,002098937 | -2,00 | -12,11 | ok | exact |
| 13 | 0,028092892 | 0,024242012 | 0,033186499 | 0,027041982 | 0,030906989 | 0,028694075 | 0,003463761 | +8,33 | -0,75 | ok | exact |
| 14 | 0,031714203 | 0,033717759 | 0,036749043 | 0,033819739 | 0,031907427 | 0,033581634 | 0,002024720 | -7,28 | -17,92 | ok | exact |
| 15 | 0,033644938 | 0,034722119 | 0,034049292 | 0,031437030 | 0,033555493 | 0,033481774 | 0,001232230 | -6,96 | -17,56 | ok | exact |
| 16 | 0,033567795 | 0,025109788 | 0,024319373 | 0,038888819 | 0,032848049 | 0,030946765 | 0,006155354 | +1,13 | -8,66 | ok | exact |
| 17 | 0,036668364 | 0,040813167 | 0,033070917 | 0,032417637 | 0,012112493 | 0,031016516 | 0,011084489 | +0,91 | -8,91 | ok | exact |
| 18 | 0,026363134 | 0,026341942 | 0,030651117 | 0,030983893 | 0,032983608 | 0,029464739 | 0,002977817 | +5,87 | -3,46 | ok | exact |
| 19 | 0,032615905 | 0,032201798 | 0,029516014 | 0,039651004 | 0,012958568 | 0,029388658 | 0,009919787 | +6,11 | -3,19 | ok | exact |
| 20 | 0,010687196 | 0,037872956 | 0,012268390 | 0,032036978 | 0,035565219 | 0,025686148 | 0,013147739 | +17,94 | +9,81 | ok | exact |
| 21 | 0,033014045 | 0,028136944 | 0,036644505 | 0,028432921 | 0,033718100 | 0,031989303 | 0,003646857 | -2,20 | -12,32 | ok | exact |
| 22 | 0,027623315 | 0,034172342 | 0,035028586 | 0,031009024 | 0,033969027 | 0,032360459 | 0,003051894 | -3,38 | -13,63 | ok | exact |
| 23 | 0,032849740 | 0,026741683 | 0,030602507 | 0,035843544 | 0,036575730 | 0,032522641 | 0,004020862 | -3,90 | -14,20 | ok | exact |
| 24 | 0,027281641 | 0,031251925 | 0,033751172 | 0,043515001 | 0,023499624 | 0,031859873 | 0,007593461 | -1,78 | -11,87 | ok | exact |
| 25 | 0,034043657 | 0,032666759 | 0,033244321 | 0,039761087 | 0,035401446 | 0,035023454 | 0,002840219 | -11,89 | -22,98 | ok | exact |
| 26 | 0,031040254 | 0,032721611 | 0,029665925 | 0,030383394 | 0,033420960 | 0,031446429 | 0,001580354 | -0,46 | -10,42 | ok | exact |
| 27 | 0,031841963 | 0,031291502 | 0,025904019 | 0,028307473 | 0,029617937 | 0,029392579 | 0,002398108 | +6,10 | -3,21 | ok | exact |
| 28 | 0,011076250 | 0,029864783 | 0,023751221 | 0,030581823 | 0,035212971 | 0,026097410 | 0,009334564 | +16,63 | +8,36 | ok | exact |
| 29 | 0,032075876 | 0,038298112 | 0,027836105 | 0,029582911 | 0,030506448 | 0,031659890 | 0,004015739 | -1,14 | -11,17 | ok | exact |
| 30 | 0,031790708 | 0,045460763 | 0,026237556 | 0,029994980 | 0,043734428 | 0,035443687 | 0,008614867 | -13,23 | -24,45 | ok | exact |
| 31 | 0,027918650 | 0,030164633 | 0,032931083 | 0,031250977 | 0,031384536 | 0,030729976 | 0,001855258 | +1,83 | -7,90 | ok | exact |
| -Am | 0,032579066 | 0,030752473 | 0,032412053 | 0,016663148 | 0,029990359 | 0,028479420 | 0,006696019 | +9,02 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -12,53 | +13,30 | -0,001377911 | 16 |
| 2. Правила грамматики | +14,49 | +2,94 | -0,001128155 | 16 |
| 3. Произведения | +25,42 | -4,55 | -0,000374824 | 16 |
| 4. Дельты | +6,53 | +5,51 | -0,000610257 | 16 |
| 5. Хранение и слияние | +1,13 | +8,22 | -0,000382723 | 16 |
