# taxonomy_hierarchy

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

`nested_parentheses_subClassOf_type.cnf` · Эталонных пар 5351657. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 1,119615953 | 1,097540889 | 1,099167913 | 1,131931482 | 1,110646884 | 1,111780624 | 0,014409939 | +0,00 | +0,82 | ok | exact |
| 1 | 1,123408548 | 1,124196184 | 1,120961716 | 1,148981393 | 1,121806861 | 1,127870940 | 0,011869903 | -1,45 | -0,62 | ok | exact |
| 2 | 1,165004742 | 1,164538171 | 1,127491548 | 1,120886000 | 1,126708602 | 1,140925813 | 0,021917692 | -2,62 | -1,79 | ok | exact |
| 3 | 1,124512941 | 1,114993741 | 1,137639367 | 1,127816834 | 1,120202229 | 1,125033022 | 0,008530295 | -1,19 | -0,37 | ok | exact |
| 4 | 1,130913889 | 1,122825868 | 1,135109291 | 1,115812762 | 1,138585286 | 1,128649419 | 0,009277294 | -1,52 | -0,69 | ok | exact |
| 5 | 1,123189814 | 1,113211760 | 1,133402449 | 1,120385356 | 1,118741271 | 1,121786130 | 0,007444165 | -0,90 | -0,08 | ok | exact |
| 6 | 1,133680711 | 1,119792497 | 1,151480354 | 1,100587415 | 1,116458372 | 1,124399870 | 0,019175602 | -1,14 | -0,31 | ok | exact |
| 7 | 1,115514565 | 1,118686962 | 1,117335153 | 1,122603134 | 1,102585581 | 1,115345079 | 0,007593442 | -0,32 | +0,50 | ok | exact |
| 8 | 1,131812061 | 1,115031865 | 1,120546264 | 1,122842790 | 1,119728735 | 1,121992343 | 0,006180887 | -0,92 | -0,10 | ok | exact |
| 9 | 1,123368170 | 1,130908172 | 1,118217238 | 1,123216631 | 1,117763028 | 1,122694648 | 0,005304624 | -0,98 | -0,16 | ok | exact |
| 10 | 1,114951949 | 1,120817198 | 1,120260917 | 1,123362767 | 1,126720816 | 1,121222729 | 0,004336500 | -0,85 | -0,03 | ok | exact |
| 11 | 1,091684132 | 1,110711322 | 1,134749148 | 1,117590224 | 1,128103804 | 1,116567726 | 0,016719610 | -0,43 | +0,39 | ok | exact |
| 12 | 1,107839133 | 1,107870348 | 1,113850901 | 1,121017368 | 1,128875539 | 1,115890658 | 0,009058191 | -0,37 | +0,45 | ok | exact |
| 13 | 1,133952899 | 1,129282254 | 1,162833017 | 1,108789505 | 1,129918379 | 1,132955211 | 0,019367324 | -1,90 | -1,07 | ok | exact |
| 14 | 1,117518766 | 1,135631322 | 1,122644898 | 1,128727828 | 1,122626240 | 1,125429811 | 0,006948887 | -1,23 | -0,40 | ok | exact |
| 15 | 1,125521081 | 1,095035445 | 1,118373591 | 1,126404351 | 1,116910168 | 1,116448927 | 0,012687284 | -0,42 | +0,40 | ok | exact |
| 16 | 1,106562948 | 1,108697573 | 1,101048742 | 1,104893062 | 1,117599903 | 1,107760446 | 0,006172438 | +0,36 | +1,17 | ok | exact |
| 17 | 1,117079366 | 1,096868347 | 1,093561101 | 1,088862767 | 1,099876758 | 1,099249668 | 0,010772762 | +1,13 | +1,93 | ok | exact |
| 18 | 1,088337890 | 1,087126944 | 1,104548205 | 1,083310040 | 1,095369580 | 1,091738532 | 0,008383657 | +1,80 | +2,60 | ok | exact |
| 19 | 1,127061783 | 1,114628277 | 1,111136613 | 1,094316511 | 1,107000323 | 1,110828701 | 0,011888581 | +0,09 | +0,90 | ok | exact |
| 20 | 1,094725323 | 1,108963795 | 1,137002802 | 1,106447408 | 1,110974544 | 1,111622774 | 0,015523727 | +0,01 | +0,83 | ok | exact |
| 21 | 1,082614673 | 1,097768184 | 1,100908844 | 1,101274107 | 1,091393385 | 1,094791839 | 0,007876056 | +1,53 | +2,33 | ok | exact |
| 22 | 1,114299870 | 1,114942506 | 1,109053180 | 1,107767531 | 1,079235763 | 1,105059770 | 0,014775034 | +0,60 | +1,41 | ok | exact |
| 23 | 1,093575698 | 1,099475952 | 1,100545898 | 1,080234264 | 1,088515115 | 1,092469385 | 0,008379744 | +1,74 | +2,54 | ok | exact |
| 24 | 1,100850783 | 1,092217278 | 1,098923805 | 1,078411002 | 1,090482559 | 1,092177085 | 0,008847731 | +1,76 | +2,56 | ok | exact |
| 25 | 1,096046862 | 1,089809122 | 1,104888090 | 1,091771630 | 1,082359235 | 1,092974988 | 0,008299449 | +1,69 | +2,49 | ok | exact |
| 26 | 1,098469878 | 1,081270856 | 1,114073781 | 1,098085552 | 1,093814556 | 1,097142925 | 0,011750573 | +1,32 | +2,12 | ok | exact |
| 27 | 1,089011493 | 1,089959940 | 1,097751261 | 1,087044270 | 1,120681016 | 1,096889596 | 0,013908533 | +1,34 | +2,14 | ok | exact |
| 28 | 1,093487053 | 1,087509348 | 1,094866540 | 1,075869163 | 1,105599062 | 1,091466233 | 0,010889309 | +1,83 | +2,63 | ok | exact |
| 29 | 1,081997508 | 1,082494971 | 1,103364477 | 1,098592966 | 1,108386117 | 1,094967208 | 0,012119171 | +1,51 | +2,32 | ok | exact |
| 30 | 1,097031011 | 1,098247397 | 1,088671073 | 1,117416278 | 1,107594687 | 1,101792089 | 0,011013392 | +0,90 | +1,71 | ok | exact |
| 31 | 1,090613245 | 1,087792766 | 1,098965262 | 1,089958669 | 1,091993585 | 1,091864705 | 0,004248951 | +1,79 | +2,59 | ok | exact |
| -Am | 1,112703979 | 1,127380411 | 1,107686862 | 1,134884026 | 1,121930048 | 1,120917065 | 0,010958673 | -0,82 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -1,45 | +0,90 | +0,002269584 | 16 |
| 2. Правила грамматики | -2,62 | +0,28 | -0,000283029 | 16 |
| 3. Произведения | -1,52 | +0,46 | +0,000744417 | 16 |
| 4. Дельты | -0,92 | +0,06 | +0,004802196 | 16 |
| 5. Хранение и слияние | +0,36 | +2,20 | +0,024762313 | 16 |
