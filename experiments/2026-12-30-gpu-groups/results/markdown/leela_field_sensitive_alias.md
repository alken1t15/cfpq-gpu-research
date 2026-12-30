# leela_field_sensitive_alias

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

`vf.cnf` · Эталонных пар 3968276. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 2,803993215 | 2,569644919 | 2,607996968 | 2,737731731 | 2,796203904 | 2,703114147 | 0,108284324 | +0,00 | -177,15 | ok | exact |
| 1 | 1,999792541 | 1,798887822 | 1,750652696 | 1,920521749 | 1,927629921 | 1,879496946 | 0,101943023 | +30,47 | -92,71 | ok | exact |
| 2 | 2,691696765 | 2,623534716 | 2,675512096 | 2,714250027 | 2,684189934 | 2,677836708 | 0,033587589 | +0,94 | -174,56 | ok | exact |
| 3 | 1,765449949 | 1,774336895 | 1,839260523 | 1,785531706 | 2,038273139 | 1,840570442 | 0,114178923 | +31,91 | -88,71 | ok | exact |
| 4 | 1,269390948 | 1,298364599 | 1,286543386 | 1,370237288 | 1,319152142 | 1,308737673 | 0,038855552 | +51,58 | -34,19 | ok | exact |
| 5 | 1,299806696 | 1,138247732 | 1,203051917 | 1,492139807 | 1,192084782 | 1,265066187 | 0,139664157 | +53,20 | -29,71 | ok | exact |
| 6 | 1,175898722 | 1,255177338 | 1,283336906 | 1,173331601 | 1,263335761 | 1,230216066 | 0,051788076 | +54,49 | -26,13 | ok | exact |
| 7 | 1,380891976 | 1,216077264 | 1,227236706 | 1,211681302 | 1,187768075 | 1,244731065 | 0,077466050 | +53,95 | -27,62 | ok | exact |
| 8 | 1,817996285 | 1,568510966 | 1,594281493 | 1,516511726 | 1,640445921 | 1,627549278 | 0,115496744 | +39,79 | -66,87 | ok | exact |
| 9 | 1,367250799 | 1,264495509 | 1,328917182 | 1,428731276 | 1,368896565 | 1,351658266 | 0,060404963 | +50,00 | -38,59 | ok | exact |
| 10 | 1,810753056 | 1,582594214 | 1,677674664 | 1,546905335 | 1,562957227 | 1,636176899 | 0,110000609 | +39,47 | -67,76 | ok | exact |
| 11 | 1,258684599 | 1,363446218 | 1,327097541 | 1,392672486 | 1,349153663 | 1,338210901 | 0,050424619 | +50,49 | -37,21 | ok | exact |
| 12 | 0,746439559 | 0,861800986 | 0,816309296 | 0,896767675 | 0,779154566 | 0,820094416 | 0,060691151 | +69,66 | +15,92 | ok | exact |
| 13 | 0,748507811 | 0,752266543 | 0,748650795 | 0,828574823 | 0,749832906 | 0,765566576 | 0,035254870 | +71,68 | +21,51 | ok | exact |
| 14 | 0,815093372 | 0,762338560 | 0,747908640 | 0,740690199 | 0,842324900 | 0,781671134 | 0,044690650 | +71,08 | +19,86 | ok | exact |
| 15 | 0,764133149 | 0,812731017 | 0,826072227 | 0,874899609 | 0,804175097 | 0,816402220 | 0,040032767 | +69,80 | +16,29 | ok | exact |
| 16 | 2,293069370 | 2,426029420 | 2,441764273 | 2,331962617 | 2,368398469 | 2,372244830 | 0,062513878 | +12,24 | -143,23 | ok | exact |
| 17 | 1,793871778 | 1,850951749 | 1,817590117 | 2,148471382 | 1,854781696 | 1,893133344 | 0,144920053 | +29,96 | -94,10 | ok | exact |
| 18 | 2,425265046 | 2,516874022 | 2,552155590 | 2,499113102 | 2,446784796 | 2,488038511 | 0,051738549 | +7,96 | -155,10 | ok | exact |
| 19 | 1,904839027 | 1,790103950 | 2,260417549 | 1,825839913 | 1,862943087 | 1,928828705 | 0,190209641 | +28,64 | -97,76 | ok | exact |
| 20 | 1,165506210 | 1,181902471 | 1,143970437 | 1,177220652 | 1,303173978 | 1,194354750 | 0,062572115 | +55,82 | -22,46 | ok | exact |
| 21 | 1,153056075 | 1,181030756 | 1,145919615 | 1,170692255 | 1,250718094 | 1,180283359 | 0,041760602 | +56,34 | -21,01 | ok | exact |
| 22 | 1,393441476 | 1,239060317 | 1,266800964 | 1,208644524 | 1,185024011 | 1,258594258 | 0,081455899 | +53,44 | -29,04 | ok | exact |
| 23 | 1,274320856 | 1,228089448 | 1,255833331 | 1,205457999 | 1,179366942 | 1,228613715 | 0,038051797 | +54,55 | -25,97 | ok | exact |
| 24 | 1,681832170 | 1,643837147 | 1,702532588 | 1,622214502 | 1,912096125 | 1,712502506 | 0,115914340 | +36,65 | -75,58 | ok | exact |
| 25 | 1,421947735 | 1,543494032 | 1,409005140 | 1,609233565 | 1,397338426 | 1,476203780 | 0,094741783 | +45,39 | -51,36 | ok | exact |
| 26 | 1,570190416 | 1,822718741 | 1,614175662 | 1,755744074 | 1,614003062 | 1,675366391 | 0,108103002 | +38,02 | -71,78 | ok | exact |
| 27 | 1,383958169 | 1,367114410 | 1,597797325 | 1,402823176 | 1,628191166 | 1,475976849 | 0,126173843 | +45,40 | -51,33 | ok | exact |
| 28 | 0,858959756 | 0,989844501 | 0,848262941 | 0,837482733 | 0,990770710 | 0,905064128 | 0,078186576 | +66,52 | +7,20 | ok | exact |
| 29 | 0,835499242 | 0,847602476 | 0,869003681 | 0,895555789 | 0,858352979 | 0,861202833 | 0,022884191 | +68,14 | +11,70 | ok | exact |
| 30 | 0,857443208 | 0,892062862 | 0,827041927 | 0,828197721 | 0,904462370 | 0,861841618 | 0,035679575 | +68,12 | +11,64 | ok | exact |
| 31 | 0,907193696 | 0,877992881 | 0,872495312 | 0,868642778 | 0,901397815 | 0,885544496 | 0,017556991 | +67,24 | +9,21 | ok | exact |
| -Am | 1,031464175 | 0,925362979 | 0,998367026 | 0,910506786 | 1,010915368 | 0,975323267 | 0,053960218 | +63,92 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +30,47 | -2,75 | +0,238869602 | 16 |
| 2. Правила грамматики | +0,94 | -2,83 | -0,003271685 | 16 |
| 3. Произведения | +51,58 | +40,00 | +0,841807751 | 16 |
| 4. Дельты | +39,79 | +27,92 | +0,543926776 | 16 |
| 5. Хранение и слияние | +12,24 | -8,47 | -0,006918447 | 16 |
