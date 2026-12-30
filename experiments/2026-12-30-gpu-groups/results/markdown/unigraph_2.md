# unigraph_2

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

`unigraph_2.cnf` · Эталонных пар 39888347. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,861083874 | 0,869400407 | 0,850217411 | 0,871420693 | 0,871104600 | 0,864645397 | 0,009097902 | +0,00 | -6,92 | ok | exact |
| 1 | 0,872231049 | 0,813488361 | 0,813570576 | 0,874564732 | 0,814727239 | 0,837716391 | 0,032586733 | +3,11 | -3,59 | ok | exact |
| 2 | 0,820671460 | 0,864264516 | 0,823507146 | 0,823454498 | 0,868343492 | 0,840048222 | 0,024038869 | +2,84 | -3,88 | ok | exact |
| 3 | 0,872333842 | 0,857056300 | 0,877013688 | 0,880727595 | 0,826661134 | 0,862758512 | 0,022098195 | +0,22 | -6,69 | ok | exact |
| 4 | 0,849234113 | 0,819644080 | 0,864883769 | 0,820317848 | 0,872043034 | 0,845224569 | 0,024477014 | +2,25 | -4,52 | ok | exact |
| 5 | 0,812368569 | 0,868083337 | 0,867125318 | 0,862280399 | 0,817949574 | 0,845561439 | 0,027910312 | +2,21 | -4,56 | ok | exact |
| 6 | 0,873234951 | 0,869825381 | 0,869430838 | 0,874793727 | 0,815782266 | 0,860613433 | 0,025163583 | +0,47 | -6,43 | ok | exact |
| 7 | 0,880048730 | 0,815515284 | 0,819886626 | 0,862947816 | 0,872238526 | 0,850127396 | 0,030253322 | +1,68 | -5,13 | ok | exact |
| 8 | 0,762904234 | 0,812562885 | 0,816432766 | 0,824518669 | 0,773751463 | 0,798034003 | 0,027725362 | +7,70 | +1,31 | ok | exact |
| 9 | 0,828522122 | 0,773215174 | 0,770531840 | 0,820813049 | 0,766883988 | 0,791993235 | 0,030035906 | +8,40 | +2,06 | ok | exact |
| 10 | 0,818754128 | 0,838327069 | 0,782131826 | 0,777578009 | 0,771518428 | 0,797661892 | 0,029268435 | +7,75 | +1,36 | ok | exact |
| 11 | 0,822032471 | 0,778241408 | 0,766957740 | 0,774430766 | 0,772127898 | 0,782758057 | 0,022332005 | +9,47 | +3,20 | ok | exact |
| 12 | 0,758197887 | 0,780295245 | 0,826717378 | 0,814726022 | 0,833502978 | 0,802687902 | 0,032220698 | +7,17 | +0,74 | ok | exact |
| 13 | 0,827817057 | 0,808786073 | 0,824733012 | 0,822610903 | 0,776826038 | 0,812154617 | 0,021049451 | +6,07 | -0,43 | ok | exact |
| 14 | 0,845907593 | 0,828714758 | 0,829446980 | 0,806898268 | 0,829619609 | 0,828117442 | 0,013884558 | +4,22 | -2,41 | ok | exact |
| 15 | 0,790776174 | 0,834272573 | 0,787281263 | 0,781794360 | 0,830552350 | 0,804935344 | 0,025320732 | +6,91 | +0,46 | ok | exact |
| 16 | 0,856323148 | 0,812069275 | 0,859917579 | 0,863170946 | 0,803430635 | 0,838982317 | 0,028776350 | +2,97 | -3,75 | ok | exact |
| 17 | 0,841603223 | 0,862144460 | 0,838295099 | 0,861006235 | 0,858382860 | 0,852286375 | 0,011404719 | +1,43 | -5,40 | ok | exact |
| 18 | 0,815993795 | 0,806268425 | 0,862615789 | 0,857612795 | 0,809065531 | 0,830311267 | 0,027492659 | +3,97 | -2,68 | ok | exact |
| 19 | 0,859707844 | 0,814288278 | 0,811511023 | 0,809084656 | 0,861542715 | 0,831226903 | 0,026907826 | +3,86 | -2,79 | ok | exact |
| 20 | 0,867182478 | 0,859861020 | 0,860007309 | 0,865796621 | 0,826371125 | 0,855843711 | 0,016805771 | +1,02 | -5,84 | ok | exact |
| 21 | 0,858243545 | 0,842712803 | 0,826304924 | 0,859737333 | 0,856029122 | 0,848605545 | 0,014177088 | +1,86 | -4,94 | ok | exact |
| 22 | 0,857714520 | 0,843189739 | 0,859947228 | 0,855944483 | 0,837518345 | 0,850862863 | 0,009902610 | +1,59 | -5,22 | ok | exact |
| 23 | 0,806165505 | 0,812267369 | 0,860678620 | 0,862778689 | 0,855347581 | 0,839447553 | 0,027813522 | +2,91 | -3,81 | ok | exact |
| 24 | 0,792384528 | 0,832994041 | 0,845929466 | 0,836918736 | 0,841277256 | 0,829900805 | 0,021521107 | +4,02 | -2,63 | ok | exact |
| 25 | 0,825274649 | 0,835988718 | 0,793630846 | 0,790408862 | 0,788888304 | 0,806838276 | 0,022114540 | +6,69 | +0,22 | ok | exact |
| 26 | 0,794877587 | 0,781371354 | 0,841697049 | 0,841238213 | 0,843613961 | 0,820559633 | 0,030004936 | +5,10 | -1,47 | ok | exact |
| 27 | 0,832062537 | 0,834109246 | 0,836159254 | 0,788534000 | 0,838730496 | 0,825919107 | 0,021044350 | +4,48 | -2,14 | ok | exact |
| 28 | 0,791039087 | 0,848147782 | 0,839398586 | 0,828235004 | 0,839815942 | 0,829327280 | 0,022543476 | +4,08 | -2,56 | ok | exact |
| 29 | 0,801521016 | 0,794010541 | 0,803790273 | 0,843056982 | 0,851767286 | 0,818829220 | 0,026521743 | +5,30 | -1,26 | ok | exact |
| 30 | 0,843211106 | 0,792337926 | 0,839270787 | 0,843132348 | 0,843345676 | 0,832259569 | 0,022382750 | +3,75 | -2,92 | ok | exact |
| 31 | 0,845330810 | 0,840762347 | 0,792443347 | 0,836555017 | 0,801917049 | 0,823401714 | 0,024368512 | +4,77 | -1,82 | ok | exact |
| -Am | 0,821666815 | 0,816502618 | 0,773277144 | 0,809505960 | 0,822286003 | 0,808647708 | 0,020426779 | +6,48 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +3,11 | +1,06 | +0,005657539 | 16 |
| 2. Правила грамматики | +2,84 | -0,56 | -0,000148614 | 16 |
| 3. Произведения | +2,25 | +0,30 | -0,008522450 | 16 |
| 4. Дельты | +7,70 | +1,91 | +0,034305237 | 16 |
| 5. Хранение и слияние | +2,97 | -2,29 | -0,006847768 | 16 |
