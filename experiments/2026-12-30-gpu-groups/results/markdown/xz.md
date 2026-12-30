# xz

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

`aa.cnf` · Эталонных пар 358834. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 4,495220242 | 4,648442773 | 4,618428966 | 3,426916450 | 3,872735995 | 4,212348885 | 0,540216656 | +0,00 | -2394,02 | ok | exact |
| 1 | 1,054119496 | 1,032598185 | 0,882904449 | 1,023689710 | 1,018155829 | 1,002293534 | 0,068131242 | +76,21 | -493,43 | ok | exact |
| 2 | 4,995824445 | 3,834880333 | 4,565614672 | 4,055158832 | 3,791831594 | 4,248661975 | 0,518667398 | -0,86 | -2415,52 | ok | exact |
| 3 | 1,151108535 | 1,077529044 | 1,057263019 | 1,054294614 | 1,016014788 | 1,071242000 | 0,049877001 | +74,57 | -534,25 | ok | exact |
| 4 | 0,220418647 | 0,226072486 | 0,208507541 | 0,213025259 | 0,199466325 | 0,213498052 | 0,010344432 | +94,93 | -26,41 | ok | exact |
| 5 | 0,188341076 | 0,209020056 | 0,207358044 | 0,210341354 | 0,243280826 | 0,211668271 | 0,019817060 | +94,98 | -25,32 | ok | exact |
| 6 | 0,219861475 | 0,205745055 | 0,215036395 | 0,212351158 | 0,192537231 | 0,209106263 | 0,010573563 | +95,04 | -23,81 | ok | exact |
| 7 | 0,188909928 | 0,206238517 | 0,195554803 | 0,224455103 | 0,198377572 | 0,202707185 | 0,013653833 | +95,19 | -20,02 | ok | exact |
| 8 | 3,924715015 | 2,730764576 | 3,710978630 | 3,968394488 | 3,645020247 | 3,595974591 | 0,502739152 | +14,63 | -2029,08 | ok | exact |
| 9 | 1,036767055 | 0,918795644 | 0,934685502 | 0,844292813 | 0,823015326 | 0,911511268 | 0,084600490 | +78,36 | -439,68 | ok | exact |
| 10 | 3,650908921 | 3,558562667 | 2,731354552 | 3,598471199 | 3,673377067 | 3,442534881 | 0,400082460 | +18,28 | -1938,23 | ok | exact |
| 11 | 0,928875938 | 0,882168740 | 0,870393486 | 0,977317264 | 1,119904048 | 0,955731895 | 0,101036934 | +77,31 | -465,86 | ok | exact |
| 12 | 0,163656784 | 0,172666188 | 0,163900643 | 0,176232335 | 0,164806108 | 0,168252412 | 0,005811525 | +96,01 | +0,38 | ok | exact |
| 13 | 0,158201316 | 0,156869938 | 0,180056274 | 0,153766583 | 0,159637606 | 0,161706343 | 0,010484697 | +96,16 | +4,26 | ok | exact |
| 14 | 0,174629047 | 0,158393423 | 0,190593186 | 0,161112582 | 0,166873650 | 0,170320378 | 0,012927365 | +95,96 | -0,84 | ok | exact |
| 15 | 0,171092468 | 0,177585177 | 0,156780712 | 0,171957692 | 0,162568372 | 0,167996884 | 0,008253443 | +96,01 | +0,53 | ok | exact |
| 16 | 4,758944995 | 4,450337447 | 4,500675726 | 4,709554506 | 3,759000713 | 4,435702677 | 0,400575100 | -5,30 | -2526,26 | ok | exact |
| 17 | 1,030667148 | 0,880861864 | 0,957976593 | 0,758253802 | 0,893242174 | 0,904200316 | 0,101058024 | +78,53 | -435,35 | ok | exact |
| 18 | 4,544827070 | 4,542632714 | 4,244095659 | 4,462598440 | 3,662096652 | 4,291250107 | 0,372462198 | -1,87 | -2440,74 | ok | exact |
| 19 | 0,866099742 | 0,925085936 | 0,937532088 | 0,872036877 | 0,911969489 | 0,902544826 | 0,031937492 | +78,57 | -434,37 | ok | exact |
| 20 | 0,172348413 | 0,177599267 | 0,203625421 | 0,176425043 | 0,217569489 | 0,189513527 | 0,019963603 | +95,50 | -12,21 | ok | exact |
| 21 | 0,237325504 | 0,180752214 | 0,220826715 | 0,186758959 | 0,205283571 | 0,206189393 | 0,023500643 | +95,11 | -22,08 | ok | exact |
| 22 | 0,213705667 | 0,178892162 | 0,196856872 | 0,201091199 | 0,226115706 | 0,203332321 | 0,017825294 | +95,17 | -20,39 | ok | exact |
| 23 | 0,185708040 | 0,240738672 | 0,234802855 | 0,199532191 | 0,197215648 | 0,211599481 | 0,024547759 | +94,98 | -25,28 | ok | exact |
| 24 | 3,654389866 | 3,641298369 | 3,841384664 | 3,736394243 | 3,470447257 | 3,668782880 | 0,136621968 | +12,90 | -2072,19 | ok | exact |
| 25 | 0,626421383 | 0,743397821 | 0,674626186 | 0,795074599 | 0,694933983 | 0,706890794 | 0,064746511 | +83,22 | -318,53 | ok | exact |
| 26 | 3,620456700 | 3,654312131 | 3,600196115 | 3,705817962 | 3,764781041 | 3,669112790 | 0,066775120 | +12,90 | -2072,38 | ok | exact |
| 27 | 0,755413387 | 0,860899618 | 0,736689019 | 0,708000507 | 0,712366316 | 0,754673769 | 0,062402410 | +82,08 | -346,82 | ok | exact |
| 28 | 0,164110158 | 0,157811667 | 0,169858021 | 0,193884395 | 0,186853947 | 0,174503638 | 0,015300098 | +95,86 | -3,32 | ok | exact |
| 29 | 0,177252359 | 0,166788942 | 0,163754414 | 0,164875559 | 0,168734510 | 0,168281157 | 0,005362001 | +96,01 | +0,37 | ok | exact |
| 30 | 0,174791144 | 0,176312807 | 0,181802545 | 0,156306690 | 0,164533720 | 0,170749381 | 0,010206441 | +95,95 | -1,10 | ok | exact |
| 31 | 0,193764103 | 0,154819231 | 0,177558740 | 0,158494727 | 0,158803649 | 0,168688090 | 0,016594027 | +96,00 | +0,12 | ok | exact |
| -Am | 0,175141169 | 0,170106740 | 0,169950103 | 0,169103387 | 0,160188138 | 0,168897907 | 0,005418695 | +95,99 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +76,21 | +1,21 | +1,522232472 | 16 |
| 2. Правила грамматики | -0,86 | -0,24 | +0,005691594 | 16 |
| 3. Произведения | +94,93 | +77,65 | +2,235959026 | 16 |
| 4. Дельты | +14,63 | +20,28 | +0,228759229 | 16 |
| 5. Хранение и слияние | -5,30 | -0,41 | +0,007471229 | 16 |
