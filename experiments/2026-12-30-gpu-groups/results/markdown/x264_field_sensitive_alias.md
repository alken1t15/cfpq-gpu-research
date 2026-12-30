# x264_field_sensitive_alias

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

`vf.cnf` · Эталонных пар 5246565. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 20,025760471 | 21,026640238 | 19,037046004 | 19,626736625 | 19,353638026 | 19,813964273 | 0,769089895 | +0,00 | -2545,08 | ok | exact |
| 1 | 7,047733870 | 7,187450906 | 6,945157085 | 7,497134409 | 7,043913718 | 7,144277998 | 0,215298887 | +63,94 | -853,73 | ok | exact |
| 2 | 21,319264205 | 19,600339362 | 19,173700149 | 19,844113220 | 19,798361089 | 19,947155605 | 0,811473105 | -0,67 | -2562,86 | ok | exact |
| 3 | 7,306621644 | 7,217329334 | 6,972463223 | 7,102556309 | 6,894816783 | 7,098757459 | 0,169427915 | +64,17 | -847,65 | ok | exact |
| 4 | 1,014791546 | 1,068166823 | 1,050067914 | 1,096074227 | 1,029840639 | 1,051788230 | 0,031948860 | +94,69 | -40,41 | ok | exact |
| 5 | 1,050422679 | 1,042086123 | 0,980031908 | 0,988435181 | 1,097266360 | 1,031648450 | 0,048215093 | +94,79 | -37,72 | ok | exact |
| 6 | 1,180019820 | 1,038961892 | 1,095259345 | 1,025100889 | 1,045915353 | 1,077051460 | 0,063350502 | +94,56 | -43,78 | ok | exact |
| 7 | 1,054640447 | 1,111750351 | 0,980896437 | 1,099253169 | 0,970658127 | 1,043439706 | 0,065413611 | +94,73 | -39,29 | ok | exact |
| 8 | 11,219890258 | 11,342767505 | 11,102215793 | 11,447179838 | 11,723489619 | 11,367108603 | 0,237619845 | +42,63 | -1417,46 | ok | exact |
| 9 | 5,467597357 | 5,379289860 | 5,212661085 | 5,647683969 | 4,698784916 | 5,281203437 | 0,361448823 | +73,35 | -605,02 | ok | exact |
| 10 | 11,916933258 | 11,472370664 | 11,202097874 | 11,444586740 | 11,395059625 | 11,486209632 | 0,262904279 | +42,03 | -1433,36 | ok | exact |
| 11 | 5,622836150 | 5,333547486 | 5,293886586 | 5,570190889 | 5,762190049 | 5,516530232 | 0,198483021 | +72,16 | -636,43 | ok | exact |
| 12 | 0,707010397 | 0,711851053 | 0,714035983 | 0,693446941 | 0,707486515 | 0,706766178 | 0,008010721 | +96,43 | +5,65 | ok | exact |
| 13 | 0,746738591 | 0,663973949 | 0,699454838 | 0,723854799 | 0,668869244 | 0,700578284 | 0,035423060 | +96,46 | +6,48 | ok | exact |
| 14 | 0,680848765 | 0,711459442 | 0,717057796 | 0,715031068 | 0,678148585 | 0,700509131 | 0,019307889 | +96,46 | +6,48 | ok | exact |
| 15 | 0,725125295 | 0,656446409 | 0,728993160 | 0,687637092 | 0,719825380 | 0,703605467 | 0,031022932 | +96,45 | +6,07 | ok | exact |
| 16 | 17,048417958 | 18,773848408 | 17,045725188 | 17,090631210 | 18,672036370 | 17,726131827 | 0,910845178 | +10,54 | -2266,37 | ok | exact |
| 17 | 6,944861797 | 6,803851234 | 6,654209290 | 6,682727377 | 7,391835850 | 6,895497110 | 0,300282681 | +65,20 | -820,52 | ok | exact |
| 18 | 17,391203126 | 17,172154587 | 17,348588008 | 17,559923299 | 17,537748172 | 17,401923438 | 0,157452876 | +12,17 | -2223,08 | ok | exact |
| 19 | 6,542968291 | 6,713207426 | 6,583341365 | 6,817113611 | 6,874225615 | 6,706171262 | 0,143459377 | +66,15 | -795,25 | ok | exact |
| 20 | 1,025540558 | 1,080194658 | 1,013108407 | 1,042099526 | 1,182160723 | 1,068620774 | 0,068312113 | +94,61 | -42,66 | ok | exact |
| 21 | 1,115015883 | 0,980668136 | 1,005469463 | 1,044476366 | 1,052772165 | 1,039680403 | 0,051290024 | +94,75 | -38,79 | ok | exact |
| 22 | 1,070312823 | 1,021193013 | 1,166690628 | 1,061081949 | 1,112480659 | 1,086351814 | 0,055404256 | +94,52 | -45,02 | ok | exact |
| 23 | 1,162637501 | 1,064777359 | 1,022195565 | 1,135046951 | 0,985225405 | 1,073976556 | 0,074553704 | +94,58 | -43,37 | ok | exact |
| 24 | 11,242645389 | 11,859067459 | 11,065656057 | 10,791346160 | 11,050269290 | 11,201796871 | 0,401135246 | +43,47 | -1395,39 | ok | exact |
| 25 | 5,197089640 | 5,784742294 | 4,591671993 | 5,281282282 | 5,442839947 | 5,259525231 | 0,435848818 | +73,46 | -602,12 | ok | exact |
| 26 | 11,079648617 | 12,045539211 | 10,955277313 | 11,261600031 | 12,117918491 | 11,491996733 | 0,549856496 | +42,00 | -1434,13 | ok | exact |
| 27 | 5,672928648 | 5,246200289 | 5,138840535 | 5,550911682 | 5,572291676 | 5,436234566 | 0,230349030 | +72,56 | -625,71 | ok | exact |
| 28 | 0,788429305 | 0,825048403 | 0,780849500 | 0,892945481 | 0,832727892 | 0,824000116 | 0,044603796 | +95,84 | -10,00 | ok | exact |
| 29 | 0,892136507 | 0,813689797 | 0,789252167 | 0,750774824 | 0,765496447 | 0,802269948 | 0,055632527 | +95,95 | -7,10 | ok | exact |
| 30 | 0,811642442 | 0,747987529 | 0,762248421 | 0,835783808 | 0,832327261 | 0,797997892 | 0,040532443 | +95,97 | -6,53 | ok | exact |
| 31 | 0,867173382 | 0,885988282 | 0,788828199 | 0,785128843 | 0,793139295 | 0,824051600 | 0,048494536 | +95,84 | -10,01 | ok | exact |
| -Am | 0,780361359 | 0,698785307 | 0,793191800 | 0,763984907 | 0,709110958 | 0,749086866 | 0,042642733 | +96,22 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +63,94 | -3,26 | +4,449495304 | 16 |
| 2. Правила грамматики | -0,67 | -2,72 | -0,029819051 | 16 |
| 3. Произведения | +94,69 | +84,84 | +9,702634267 | 16 |
| 4. Дельты | +42,63 | +23,27 | +2,381628278 | 16 |
| 5. Хранение и слияние | +10,54 | -17,12 | +0,314648000 | 16 |
