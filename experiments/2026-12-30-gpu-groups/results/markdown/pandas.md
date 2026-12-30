# pandas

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

`prov_derivation.cnf` · Эталонных пар 154646. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,052330488 | 0,054661299 | 0,061288919 | 0,060026687 | 0,064865744 | 0,058634627 | 0,005082800 | +0,00 | -8,27 | ok | exact |
| 1 | 0,063481198 | 0,058522533 | 0,051163254 | 0,058760589 | 0,057116135 | 0,057808742 | 0,004422513 | +1,41 | -6,75 | ok | exact |
| 2 | 0,043699578 | 0,051520326 | 0,047881995 | 0,052226452 | 0,040814176 | 0,047228505 | 0,004935159 | +19,45 | +12,79 | ok | exact |
| 3 | 0,052504410 | 0,054684382 | 0,049800684 | 0,032085739 | 0,053098361 | 0,048434715 | 0,009307594 | +17,40 | +10,56 | ok | exact |
| 4 | 0,059260202 | 0,059602568 | 0,061691945 | 0,036919241 | 0,054575976 | 0,054409986 | 0,010117660 | +7,21 | -0,47 | ok | exact |
| 5 | 0,055141640 | 0,052799379 | 0,052148880 | 0,051644401 | 0,051744189 | 0,052695698 | 0,001440745 | +10,13 | +2,70 | ok | exact |
| 6 | 0,052568890 | 0,057750843 | 0,050813767 | 0,051509836 | 0,051435995 | 0,052815866 | 0,002829892 | +9,92 | +2,47 | ok | exact |
| 7 | 0,052583256 | 0,061404851 | 0,055889659 | 0,032682549 | 0,054607656 | 0,051433594 | 0,010980444 | +12,28 | +5,03 | ok | exact |
| 8 | 0,056447489 | 0,050560089 | 0,058350752 | 0,056874199 | 0,060185542 | 0,056483614 | 0,003620514 | +3,67 | -4,30 | ok | exact |
| 9 | 0,057026608 | 0,065124693 | 0,052626353 | 0,049363882 | 0,052341311 | 0,055296569 | 0,006136885 | +5,69 | -2,11 | ok | exact |
| 10 | 0,049308187 | 0,051302343 | 0,045679759 | 0,055075622 | 0,056133577 | 0,051499898 | 0,004271224 | +12,17 | +4,90 | ok | exact |
| 11 | 0,050680483 | 0,045129365 | 0,054530824 | 0,063713606 | 0,047193449 | 0,052249545 | 0,007337437 | +10,89 | +3,52 | ok | exact |
| 12 | 0,054464862 | 0,058883222 | 0,050095445 | 0,057109165 | 0,054273963 | 0,054965331 | 0,003331296 | +6,26 | -1,49 | ok | exact |
| 13 | 0,048635535 | 0,063465961 | 0,050021755 | 0,068691860 | 0,057314079 | 0,057625838 | 0,008592274 | +1,72 | -6,41 | ok | exact |
| 14 | 0,049067720 | 0,035791789 | 0,034742732 | 0,049792400 | 0,054922690 | 0,044863466 | 0,009053766 | +23,49 | +17,16 | ok | exact |
| 15 | 0,046290953 | 0,050246856 | 0,064058999 | 0,055397843 | 0,033849651 | 0,049968860 | 0,011196417 | +14,78 | +7,73 | ok | exact |
| 16 | 0,032916720 | 0,067410853 | 0,054405959 | 0,050723184 | 0,057082014 | 0,052507746 | 0,012585932 | +10,45 | +3,04 | ok | exact |
| 17 | 0,050799785 | 0,059734352 | 0,058986825 | 0,053907758 | 0,055940251 | 0,055873794 | 0,003681377 | +4,71 | -3,17 | ok | exact |
| 18 | 0,051646143 | 0,056570842 | 0,052258645 | 0,052933264 | 0,052038379 | 0,053089455 | 0,002001412 | +9,46 | +1,97 | ok | exact |
| 19 | 0,054373658 | 0,050373529 | 0,059002809 | 0,041564196 | 0,057360959 | 0,052535030 | 0,006955818 | +10,40 | +2,99 | ok | exact |
| 20 | 0,061049263 | 0,047023672 | 0,052888810 | 0,054532097 | 0,058571855 | 0,054813139 | 0,005419294 | +6,52 | -1,21 | ok | exact |
| 21 | 0,065193847 | 0,045738983 | 0,056077954 | 0,035967101 | 0,055430896 | 0,051681756 | 0,011160490 | +11,86 | +4,57 | ok | exact |
| 22 | 0,057273852 | 0,055408231 | 0,049148196 | 0,053631397 | 0,054655060 | 0,054023347 | 0,003033293 | +7,86 | +0,24 | ok | exact |
| 23 | 0,060517607 | 0,045788172 | 0,057577065 | 0,045324353 | 0,053464568 | 0,052534353 | 0,006846927 | +10,40 | +2,99 | ok | exact |
| 24 | 0,045006527 | 0,049591578 | 0,051089254 | 0,053159513 | 0,052105469 | 0,050190468 | 0,003182852 | +14,40 | +7,32 | ok | exact |
| 25 | 0,056712661 | 0,055693108 | 0,035206812 | 0,053778913 | 0,059644849 | 0,052207269 | 0,009737207 | +10,96 | +3,60 | ok | exact |
| 26 | 0,052606690 | 0,043780912 | 0,041976503 | 0,044850792 | 0,055831077 | 0,047809195 | 0,006049092 | +18,46 | +11,72 | ok | exact |
| 27 | 0,054802569 | 0,044703832 | 0,056114775 | 0,053801486 | 0,043501155 | 0,050584763 | 0,005989179 | +13,73 | +6,59 | ok | exact |
| 28 | 0,037929496 | 0,045698266 | 0,056731387 | 0,056030345 | 0,058712232 | 0,051020345 | 0,008896292 | +12,99 | +5,79 | ok | exact |
| 29 | 0,056392975 | 0,057605557 | 0,048792333 | 0,055669454 | 0,036518488 | 0,050995761 | 0,008790752 | +13,03 | +5,84 | ok | exact |
| 30 | 0,051972430 | 0,054849213 | 0,033489149 | 0,051506286 | 0,044584383 | 0,047280292 | 0,008582355 | +19,36 | +12,70 | ok | exact |
| 31 | 0,056977131 | 0,053614373 | 0,049726079 | 0,035147391 | 0,051752564 | 0,049443508 | 0,008425291 | +15,68 | +8,70 | ok | exact |
| -Am | 0,050443287 | 0,053516602 | 0,067166777 | 0,053784820 | 0,045867404 | 0,054155778 | 0,007942166 | +7,64 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +1,41 | -4,58 | -0,000608407 | 16 |
| 2. Правила грамматики | +19,45 | +3,04 | +0,003838518 | 16 |
| 3. Произведения | +7,21 | +2,26 | +0,000741425 | 16 |
| 4. Дельты | +3,67 | +5,88 | +0,001752227 | 16 |
| 5. Хранение и слияние | +10,45 | +1,05 | +0,001239040 | 16 |
