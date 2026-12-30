# leela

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

`aa.cnf` · Эталонных пар 662466. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 5,360199965 | 5,127425926 | 5,037462134 | 4,705647439 | 5,165205255 | 5,079188144 | 0,239774472 | +0,00 | -1903,04 | ok | exact |
| 1 | 1,540167426 | 1,527197910 | 1,505010823 | 1,309187482 | 1,549441690 | 1,486201066 | 0,100349516 | +70,74 | -486,10 | ok | exact |
| 2 | 5,578169830 | 4,823439545 | 5,064063227 | 5,097544303 | 5,146815161 | 5,142006413 | 0,273769300 | -1,24 | -1927,81 | ok | exact |
| 3 | 1,552963309 | 1,367743399 | 1,362264459 | 1,325029735 | 1,527651224 | 1,427130425 | 0,104996796 | +71,90 | -462,81 | ok | exact |
| 4 | 0,311759393 | 0,325286400 | 0,299975057 | 0,300641190 | 0,306591398 | 0,308850688 | 0,010366657 | +93,92 | -21,80 | ok | exact |
| 5 | 0,300938741 | 0,311360373 | 0,273313205 | 0,297560861 | 0,302327831 | 0,297100202 | 0,014242967 | +94,15 | -17,16 | ok | exact |
| 6 | 0,286873053 | 0,293204621 | 0,295741220 | 0,320924354 | 0,301240309 | 0,299596711 | 0,012992160 | +94,10 | -18,15 | ok | exact |
| 7 | 0,325036281 | 0,340240991 | 0,310144366 | 0,282584763 | 0,297947029 | 0,311190686 | 0,022530029 | +93,87 | -22,72 | ok | exact |
| 8 | 4,197876930 | 4,568130818 | 5,027628852 | 4,431348860 | 4,378952089 | 4,520787510 | 0,312856731 | +10,99 | -1682,82 | ok | exact |
| 9 | 1,171570586 | 1,391531115 | 1,084233575 | 1,125904954 | 1,111049450 | 1,176857936 | 0,124115637 | +76,83 | -364,11 | ok | exact |
| 10 | 3,738243400 | 4,354031604 | 4,657379940 | 4,288212310 | 4,522808367 | 4,312135124 | 0,351872322 | +15,10 | -1600,54 | ok | exact |
| 11 | 1,143283123 | 1,099275957 | 1,161528619 | 1,135733177 | 1,220383311 | 1,152040837 | 0,044405748 | +77,32 | -354,32 | ok | exact |
| 12 | 0,303799620 | 0,285636617 | 0,262171694 | 0,268735005 | 0,256504060 | 0,275369399 | 0,019285933 | +94,58 | -8,60 | ok | exact |
| 13 | 0,268615662 | 0,256692031 | 0,263572553 | 0,252929614 | 0,253623680 | 0,259086708 | 0,006789932 | +94,90 | -2,17 | ok | exact |
| 14 | 0,273926043 | 0,268142236 | 0,259685667 | 0,259562131 | 0,270802136 | 0,266423643 | 0,006536273 | +94,75 | -5,07 | ok | exact |
| 15 | 0,259946535 | 0,259829169 | 0,284150677 | 0,282089126 | 0,259589092 | 0,269120920 | 0,012800680 | +94,70 | -6,13 | ok | exact |
| 16 | 4,832544328 | 5,209944043 | 4,852559257 | 5,100843451 | 5,406326467 | 5,080443509 | 0,243295851 | -0,02 | -1903,53 | ok | exact |
| 17 | 1,152695476 | 1,107203772 | 1,035898036 | 1,098944154 | 1,440425742 | 1,167033436 | 0,158399149 | +77,02 | -360,23 | ok | exact |
| 18 | 4,937615057 | 4,985079473 | 5,095423578 | 4,915660285 | 4,632443369 | 4,913244352 | 0,171608941 | +3,27 | -1837,59 | ok | exact |
| 19 | 1,183641048 | 1,247975518 | 1,231692090 | 1,084047268 | 1,168877265 | 1,183246638 | 0,064389322 | +76,70 | -366,63 | ok | exact |
| 20 | 0,304507160 | 0,272149088 | 0,324778023 | 0,270017744 | 0,266371789 | 0,287564761 | 0,025819346 | +94,34 | -13,40 | ok | exact |
| 21 | 0,285643692 | 0,268533738 | 0,266032763 | 0,299569228 | 0,270933775 | 0,278142639 | 0,014197819 | +94,52 | -9,69 | ok | exact |
| 22 | 0,286085269 | 0,269224325 | 0,260559212 | 0,284428062 | 0,275148082 | 0,275088990 | 0,010649515 | +94,58 | -8,48 | ok | exact |
| 23 | 0,272047238 | 0,279142624 | 0,268418986 | 0,287727602 | 0,258503280 | 0,273167946 | 0,011028842 | +94,62 | -7,73 | ok | exact |
| 24 | 4,236320169 | 4,308394877 | 4,111399203 | 4,447409976 | 4,046632674 | 4,230031380 | 0,159014559 | +16,72 | -1568,16 | ok | exact |
| 25 | 1,014277256 | 0,868138074 | 1,098417904 | 1,029584021 | 0,889622779 | 0,980008007 | 0,097899742 | +80,71 | -286,48 | ok | exact |
| 26 | 4,099949223 | 3,980625365 | 4,192650008 | 4,208618363 | 4,271417141 | 4,150652020 | 0,113123803 | +18,28 | -1536,86 | ok | exact |
| 27 | 1,039767028 | 0,904230275 | 0,934767630 | 0,876646396 | 0,962089098 | 0,943500085 | 0,062651148 | +81,42 | -272,08 | ok | exact |
| 28 | 0,251854709 | 0,269353682 | 0,238204818 | 0,261579724 | 0,239354987 | 0,252069584 | 0,013630129 | +95,04 | +0,59 | ok | exact |
| 29 | 0,225915937 | 0,238259649 | 0,237558525 | 0,254166441 | 0,237578104 | 0,238695731 | 0,010067255 | +95,30 | +5,87 | ok | exact |
| 30 | 0,249582906 | 0,250099037 | 0,244122330 | 0,286143444 | 0,230249775 | 0,252039498 | 0,020678207 | +95,04 | +0,61 | ok | exact |
| 31 | 0,258300929 | 0,251346074 | 0,265514982 | 0,230563084 | 0,234374078 | 0,248019829 | 0,015114478 | +95,12 | +2,19 | ok | exact |
| -Am | 0,237442097 | 0,260794893 | 0,261908017 | 0,258245526 | 0,249481561 | 0,253574419 | 0,010251910 | +95,01 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +70,74 | +1,59 | +1,747184290 | 16 |
| 2. Правила грамматики | -1,24 | -3,91 | +0,031176661 | 16 |
| 3. Произведения | +93,92 | +73,71 | +2,659561184 | 16 |
| 4. Дельты | +10,99 | +9,21 | +0,267647400 | 16 |
| 5. Хранение и слияние | -0,02 | +7,84 | +0,114383625 | 16 |
