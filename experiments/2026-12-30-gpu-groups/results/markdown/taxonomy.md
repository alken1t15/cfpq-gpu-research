# taxonomy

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

`nested_parentheses_subClassOf_type.cnf` · Эталонных пар 151706. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,616731180 | 0,617438972 | 0,629935169 | 0,615889066 | 0,625453620 | 0,621089601 | 0,006258139 | +0,00 | +1,01 | ok | exact |
| 1 | 0,632731497 | 0,617269211 | 0,642539247 | 0,638738859 | 0,653797348 | 0,637015232 | 0,013447870 | -2,56 | -1,53 | ok | exact |
| 2 | 0,629071557 | 0,646569041 | 0,631617925 | 0,625311732 | 0,634687092 | 0,633451469 | 0,008099356 | -1,99 | -0,96 | ok | exact |
| 3 | 0,616101336 | 0,617545839 | 0,644791850 | 0,617888246 | 0,626453739 | 0,624556202 | 0,012022621 | -0,56 | +0,46 | ok | exact |
| 4 | 0,616080514 | 0,621052986 | 0,621753943 | 0,635630972 | 0,611183444 | 0,621140372 | 0,009152925 | -0,01 | +1,00 | ok | exact |
| 5 | 0,613392955 | 0,627866135 | 0,632362922 | 0,620447068 | 0,627708859 | 0,624355588 | 0,007468963 | -0,53 | +0,49 | ok | exact |
| 6 | 0,613000311 | 0,631346940 | 0,620362627 | 0,610415973 | 0,644615818 | 0,623948334 | 0,014122018 | -0,46 | +0,56 | ok | exact |
| 7 | 0,616236058 | 0,627408059 | 0,643412585 | 0,631874428 | 0,641978727 | 0,632181971 | 0,011172064 | -1,79 | -0,76 | ok | exact |
| 8 | 0,631288054 | 0,614244842 | 0,615868699 | 0,633824775 | 0,633562779 | 0,625757830 | 0,009835141 | -0,75 | +0,27 | ok | exact |
| 9 | 0,622252560 | 0,638558506 | 0,640962164 | 0,607210365 | 0,613179484 | 0,624432616 | 0,015006318 | -0,54 | +0,48 | ok | exact |
| 10 | 0,628116880 | 0,637515540 | 0,616185907 | 0,614231998 | 0,620790302 | 0,623368125 | 0,009544609 | -0,37 | +0,65 | ok | exact |
| 11 | 0,630412266 | 0,642080167 | 0,622584505 | 0,618210600 | 0,634913633 | 0,629640234 | 0,009533842 | -1,38 | -0,35 | ok | exact |
| 12 | 0,622620581 | 0,615675567 | 0,639447581 | 0,645810204 | 0,648398005 | 0,634390388 | 0,014499773 | -2,14 | -1,11 | ok | exact |
| 13 | 0,648254431 | 0,629370310 | 0,614798623 | 0,617302065 | 0,636094730 | 0,629164032 | 0,013780346 | -1,30 | -0,28 | ok | exact |
| 14 | 0,631134010 | 0,647434091 | 0,620118651 | 0,617158585 | 0,641056509 | 0,631380369 | 0,013043157 | -1,66 | -0,63 | ok | exact |
| 15 | 0,632339478 | 0,630437511 | 0,627658303 | 0,638815301 | 0,640099072 | 0,633869933 | 0,005384399 | -2,06 | -1,03 | ok | exact |
| 16 | 0,609939000 | 0,597949317 | 0,612778526 | 0,602343293 | 0,610011554 | 0,606604338 | 0,006203136 | +2,33 | +3,32 | ok | exact |
| 17 | 0,614056696 | 0,596339987 | 0,621008121 | 0,610044546 | 0,619216645 | 0,612133199 | 0,009828877 | +1,44 | +2,44 | ok | exact |
| 18 | 0,629346707 | 0,628028269 | 0,629914841 | 0,626997568 | 0,615642998 | 0,625986077 | 0,005892834 | -0,79 | +0,23 | ok | exact |
| 19 | 0,629087350 | 0,613885213 | 0,607741962 | 0,609629233 | 0,625045950 | 0,617077942 | 0,009494108 | +0,65 | +1,65 | ok | exact |
| 20 | 0,611502791 | 0,609286558 | 0,615752262 | 0,624914934 | 0,605218957 | 0,613335100 | 0,007509245 | +1,25 | +2,25 | ok | exact |
| 21 | 0,626031125 | 0,609724454 | 0,603966672 | 0,605472056 | 0,612956340 | 0,611630129 | 0,008795305 | +1,52 | +2,52 | ok | exact |
| 22 | 0,617695528 | 0,620443447 | 0,597288246 | 0,612657343 | 0,613924314 | 0,612401776 | 0,008992977 | +1,40 | +2,40 | ok | exact |
| 23 | 0,615420459 | 0,615946328 | 0,623694660 | 0,608649203 | 0,612414451 | 0,615225020 | 0,005555042 | +0,94 | +1,95 | ok | exact |
| 24 | 0,614154859 | 0,619512173 | 0,589152693 | 0,608430350 | 0,613489211 | 0,608947857 | 0,011741570 | +1,95 | +2,95 | ok | exact |
| 25 | 0,606796330 | 0,618103741 | 0,616105950 | 0,603326487 | 0,612767902 | 0,611420082 | 0,006231586 | +1,56 | +2,55 | ok | exact |
| 26 | 0,611813769 | 0,617658951 | 0,598983964 | 0,614512784 | 0,612179171 | 0,611029728 | 0,007125915 | +1,62 | +2,61 | ok | exact |
| 27 | 0,620738680 | 0,608756347 | 0,599512118 | 0,623298824 | 0,636136429 | 0,617688480 | 0,014064758 | +0,55 | +1,55 | ok | exact |
| 28 | 0,602836911 | 0,628657114 | 0,617844071 | 0,616224573 | 0,609158137 | 0,614944161 | 0,009723137 | +0,99 | +1,99 | ok | exact |
| 29 | 0,612953028 | 0,609005025 | 0,624285073 | 0,622917765 | 0,619563908 | 0,617744960 | 0,006561033 | +0,54 | +1,54 | ok | exact |
| 30 | 0,600395994 | 0,598987692 | 0,615822127 | 0,614282862 | 0,615781984 | 0,609054132 | 0,008583501 | +1,94 | +2,93 | ok | exact |
| 31 | 0,608568942 | 0,624137987 | 0,608315106 | 0,605564330 | 0,606153480 | 0,610547969 | 0,007709394 | +1,70 | +2,69 | ok | exact |
| -Am | 0,640944332 | 0,637264791 | 0,610470881 | 0,629585538 | 0,618914750 | 0,627436058 | 0,012689835 | -1,02 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -2,56 | -0,25 | -0,001990871 | 16 |
| 2. Правила грамматики | -1,99 | +1,17 | -0,002331392 | 16 |
| 3. Произведения | -0,01 | +1,16 | -0,000319701 | 16 |
| 4. Дельты | -0,75 | +0,76 | -0,000078034 | 16 |
| 5. Хранение и слияние | +2,33 | +3,68 | +0,014623209 | 16 |
