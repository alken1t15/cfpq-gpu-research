# nab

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

`aa.cnf` · Эталонных пар 739646. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 2,065539297 | 2,175065961 | 1,890900148 | 1,923820344 | 1,934060595 | 1,997877269 | 0,119347270 | +0,00 | -764,22 | ok | exact |
| 1 | 0,557387579 | 0,628380778 | 0,522598499 | 0,552671770 | 0,489731231 | 0,550153971 | 0,051449755 | +72,46 | -137,98 | ok | exact |
| 2 | 2,021340190 | 1,862192841 | 1,868392468 | 1,946645796 | 1,888267179 | 1,917367695 | 0,067002172 | +4,03 | -729,39 | ok | exact |
| 3 | 0,634885349 | 0,504640186 | 0,523790786 | 0,494283551 | 0,530484596 | 0,537616894 | 0,056277049 | +73,09 | -132,56 | ok | exact |
| 4 | 0,275465172 | 0,288992502 | 0,325313061 | 0,277333836 | 0,279409233 | 0,289302761 | 0,020793352 | +85,52 | -25,14 | ok | exact |
| 5 | 0,268939039 | 0,262039370 | 0,274821678 | 0,305516883 | 0,269438780 | 0,276151150 | 0,017031783 | +86,18 | -19,45 | ok | exact |
| 6 | 0,293834545 | 0,268382094 | 0,272725413 | 0,284889219 | 0,256582972 | 0,275282849 | 0,014493913 | +86,22 | -19,08 | ok | exact |
| 7 | 0,316344491 | 0,275228441 | 0,275469453 | 0,281586779 | 0,297785466 | 0,289282926 | 0,017693168 | +85,52 | -25,13 | ok | exact |
| 8 | 1,561499920 | 1,434259600 | 1,469933292 | 1,365450055 | 1,320484550 | 1,430325483 | 0,093628041 | +28,41 | -518,71 | ok | exact |
| 9 | 0,436997873 | 0,465860940 | 0,441300095 | 0,438715985 | 0,435743260 | 0,443723631 | 0,012549229 | +77,79 | -91,94 | ok | exact |
| 10 | 1,352673336 | 1,529817181 | 1,344129161 | 1,509196641 | 1,330399493 | 1,413243162 | 0,097602631 | +29,26 | -511,32 | ok | exact |
| 11 | 0,486728592 | 0,415320244 | 0,460224142 | 0,505751114 | 0,424823885 | 0,458569595 | 0,038829891 | +77,05 | -98,36 | ok | exact |
| 12 | 0,241032040 | 0,222224409 | 0,237480243 | 0,232796600 | 0,228444641 | 0,232395587 | 0,007410562 | +88,37 | -0,53 | ok | exact |
| 13 | 0,275340903 | 0,273969607 | 0,238102758 | 0,219445755 | 0,253149017 | 0,252001608 | 0,023883539 | +87,39 | -9,01 | ok | exact |
| 14 | 0,290117210 | 0,231658715 | 0,231030435 | 0,229419856 | 0,277417366 | 0,251928716 | 0,029420623 | +87,39 | -8,98 | ok | exact |
| 15 | 0,235488840 | 0,230598221 | 0,225077192 | 0,219996382 | 0,232540292 | 0,228740185 | 0,006190902 | +88,55 | +1,05 | ok | exact |
| 16 | 1,757959318 | 2,001973511 | 1,735967640 | 1,898897546 | 1,726492644 | 1,824258132 | 0,121349323 | +8,69 | -689,12 | ok | exact |
| 17 | 0,483934427 | 0,406643918 | 0,425702162 | 0,477667648 | 0,454726750 | 0,449734981 | 0,033200790 | +77,49 | -94,54 | ok | exact |
| 18 | 1,867907699 | 2,025972172 | 1,725296287 | 1,766893266 | 1,881440539 | 1,853501993 | 0,116910034 | +7,23 | -701,77 | ok | exact |
| 19 | 0,464465958 | 0,404093848 | 0,422029296 | 0,511914831 | 0,408056519 | 0,442112090 | 0,045772823 | +77,87 | -91,24 | ok | exact |
| 20 | 0,232820679 | 0,236119764 | 0,223812194 | 0,233314823 | 0,215754878 | 0,228364468 | 0,008429612 | +88,57 | +1,22 | ok | exact |
| 21 | 0,271306211 | 0,274960695 | 0,238253088 | 0,262723513 | 0,258637785 | 0,261176258 | 0,014378249 | +86,93 | -12,98 | ok | exact |
| 22 | 0,233594925 | 0,268947845 | 0,251739682 | 0,260425991 | 0,226710992 | 0,248283887 | 0,017801178 | +87,57 | -7,40 | ok | exact |
| 23 | 0,323812976 | 0,232332333 | 0,239675679 | 0,219673192 | 0,231924019 | 0,249483640 | 0,042166980 | +87,51 | -7,92 | ok | exact |
| 24 | 1,253684503 | 1,235749595 | 1,323542521 | 1,027340163 | 1,309915382 | 1,230046433 | 0,119165519 | +38,43 | -432,08 | ok | exact |
| 25 | 0,334517871 | 0,387452286 | 0,378484897 | 0,451320179 | 0,393556514 | 0,389066349 | 0,041790578 | +80,53 | -68,30 | ok | exact |
| 26 | 1,339081136 | 1,221903994 | 1,451939272 | 1,274299097 | 1,253489678 | 1,308142635 | 0,091109958 | +34,52 | -465,86 | ok | exact |
| 27 | 0,332957965 | 0,363268107 | 0,358853865 | 0,358263289 | 0,345356116 | 0,351739868 | 0,012445646 | +82,39 | -52,15 | ok | exact |
| 28 | 0,245329435 | 0,242615831 | 0,211416886 | 0,211466735 | 0,222100997 | 0,226585977 | 0,016485458 | +88,66 | +1,99 | ok | exact |
| 29 | 0,232030819 | 0,210087773 | 0,221415031 | 0,200028338 | 0,193026339 | 0,211317660 | 0,015768051 | +89,42 | +8,59 | ok | exact |
| 30 | 0,198790703 | 0,202662949 | 0,236271543 | 0,227928665 | 0,182652851 | 0,209661342 | 0,022013659 | +89,51 | +9,31 | ok | exact |
| 31 | 0,190289582 | 0,257619518 | 0,196396079 | 0,253231133 | 0,209723885 | 0,221452039 | 0,031837269 | +88,92 | +4,21 | ok | exact |
| -Am | 0,228163888 | 0,236823309 | 0,230698639 | 0,225475052 | 0,234727247 | 0,231177627 | 0,004645023 | +88,43 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +72,46 | -5,62 | +0,582765346 | 16 |
| 2. Правила грамматики | +4,03 | -4,80 | +0,002254512 | 16 |
| 3. Произведения | +85,52 | +37,04 | +0,790379321 | 16 |
| 4. Дельты | +28,41 | +11,24 | +0,176938168 | 16 |
| 5. Хранение и слияние | +8,69 | +3,19 | +0,071189733 | 16 |
