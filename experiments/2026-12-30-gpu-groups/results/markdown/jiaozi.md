# jiaozi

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

`name_resolution.cnf` · Эталонных пар 14435. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 22,384923511 | 21,047851394 | 23,853595706 | 22,226435291 | 20,734849186 | 22,049531018 | 1,237960322 | +0,00 | -3706,78 | ok | exact |
| 1 | 2,349441739 | 2,634576396 | 2,942826997 | 2,557486551 | 2,535434221 | 2,603953181 | 0,216450522 | +88,19 | -349,56 | ok | exact |
| 2 | 22,800541535 | 15,476226333 | 22,673654418 | 23,284780443 | 23,311443776 | 21,509329301 | 3,384562630 | +2,45 | -3613,52 | ok | exact |
| 3 | 2,655049574 | 2,538475212 | 2,637348473 | 2,570310942 | 2,339826241 | 2,548202088 | 0,125864382 | +88,44 | -339,94 | ok | exact |
| 4 | 1,249593594 | 1,235310904 | 1,253906224 | 1,251859192 | 1,251979801 | 1,248529943 | 0,007545929 | +94,34 | -115,55 | ok | exact |
| 5 | 1,028454223 | 0,996300850 | 1,013524255 | 0,955907673 | 0,990337418 | 0,996904884 | 0,027367097 | +95,48 | -72,11 | ok | exact |
| 6 | 1,226333902 | 1,283595620 | 1,216888439 | 1,169576369 | 1,291564124 | 1,237591691 | 0,050524330 | +94,39 | -113,67 | ok | exact |
| 7 | 0,987673535 | 1,043470516 | 0,975221496 | 0,981517123 | 0,978783163 | 0,993333167 | 0,028395155 | +95,49 | -71,50 | ok | exact |
| 8 | 22,582992977 | 24,065893973 | 24,234428476 | 22,733193817 | 23,810549303 | 23,485411709 | 0,771992804 | -6,51 | -3954,68 | ok | exact |
| 9 | 1,494726968 | 1,689021721 | 1,579875130 | 1,610948167 | 1,687821368 | 1,612478671 | 0,081342113 | +92,69 | -178,39 | ok | exact |
| 10 | 22,218103750 | 25,464529688 | 23,101541733 | 23,034160341 | 22,113546954 | 23,186376493 | 1,351745538 | -5,16 | -3903,05 | ok | exact |
| 11 | 1,341775183 | 1,924949124 | 1,559756679 | 1,660563576 | 1,642313447 | 1,625871602 | 0,209763670 | +92,63 | -180,70 | ok | exact |
| 12 | 0,785974368 | 0,793903384 | 0,779185962 | 0,761778820 | 0,847111399 | 0,793590787 | 0,032179433 | +96,40 | -37,01 | ok | exact |
| 13 | 0,598988910 | 0,577630666 | 0,610086066 | 0,593403844 | 0,693341679 | 0,614690233 | 0,045498082 | +97,21 | -6,12 | ok | exact |
| 14 | 0,779128245 | 0,739373911 | 0,739994810 | 0,773903964 | 0,748869252 | 0,756254036 | 0,018964345 | +96,57 | -30,56 | ok | exact |
| 15 | 0,637188757 | 0,601303234 | 0,605184180 | 0,609693281 | 0,631672152 | 0,617008321 | 0,016296072 | +97,20 | -6,52 | ok | exact |
| 16 | 22,931875128 | 21,614143832 | 22,087085006 | 21,111956370 | 24,692245392 | 22,487461146 | 1,402994559 | -1,99 | -3782,39 | ok | exact |
| 17 | 2,131862810 | 1,974485036 | 1,981666244 | 2,009312901 | 2,068373554 | 2,033140109 | 0,066417768 | +90,78 | -251,02 | ok | exact |
| 18 | 22,868840784 | 22,522727495 | 15,793097128 | 21,757561918 | 22,929321228 | 21,174309711 | 3,044148629 | +3,97 | -3555,68 | ok | exact |
| 19 | 1,986448121 | 2,266232603 | 2,128323145 | 2,373800882 | 2,141128775 | 2,179186705 | 0,147169406 | +90,12 | -276,23 | ok | exact |
| 20 | 0,928734894 | 0,807576572 | 0,916190593 | 0,945209492 | 0,956350666 | 0,910812443 | 0,059717398 | +95,87 | -57,25 | ok | exact |
| 21 | 0,748090082 | 0,780231737 | 0,742893790 | 0,736266755 | 0,736703440 | 0,748837161 | 0,018212245 | +96,60 | -29,28 | ok | exact |
| 22 | 0,968047792 | 0,916602559 | 0,882488566 | 0,901054879 | 0,818050656 | 0,897248890 | 0,054524678 | +95,93 | -54,91 | ok | exact |
| 23 | 0,819835359 | 0,689696245 | 0,795067287 | 0,780102977 | 0,783022440 | 0,773544862 | 0,049420261 | +96,49 | -33,55 | ok | exact |
| 24 | 21,184191427 | 20,060253234 | 22,286699702 | 20,396193962 | 20,558281187 | 20,897123902 | 0,877414721 | +5,23 | -3507,82 | ok | exact |
| 25 | 1,329263178 | 1,562225111 | 1,586697596 | 1,421324343 | 1,342811906 | 1,448464427 | 0,120579724 | +93,43 | -150,07 | ok | exact |
| 26 | 21,964859008 | 19,834335388 | 20,056294553 | 20,346274005 | 20,637037654 | 20,567760122 | 0,837443975 | +6,72 | -3450,96 | ok | exact |
| 27 | 1,452623167 | 1,595068823 | 1,501785131 | 1,484769462 | 1,441952543 | 1,495239825 | 0,060774198 | +93,22 | -158,15 | ok | exact |
| 28 | 0,734470601 | 0,644691974 | 0,677929092 | 0,646246789 | 0,661101017 | 0,672887895 | 0,036951090 | +96,95 | -16,17 | ok | exact |
| 29 | 0,608689595 | 0,561852802 | 0,545603426 | 0,606547962 | 0,567351479 | 0,578009053 | 0,028197952 | +97,38 | +0,21 | ok | exact |
| 30 | 0,672311263 | 0,665747746 | 0,655678059 | 0,720494442 | 0,643694870 | 0,671585276 | 0,029400785 | +96,95 | -15,95 | ok | exact |
| 31 | 0,551134439 | 0,561470768 | 0,547413307 | 0,573867896 | 0,591246557 | 0,565026593 | 0,017899154 | +97,44 | +2,45 | ok | exact |
| -Am | 0,601397085 | 0,589378385 | 0,546505222 | 0,557021184 | 0,601784784 | 0,579217332 | 0,025822613 | +97,37 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +88,19 | +15,87 | +10,069494593 | 16 |
| 2. Правила грамматики | +2,45 | +2,25 | +0,148997367 | 16 |
| 3. Произведения | +94,34 | +62,21 | +11,114249048 | 16 |
| 4. Дельты | -6,51 | +26,96 | +0,300258585 | 16 |
| 5. Хранение и слияние | -1,99 | +8,42 | +0,486151188 | 16 |
