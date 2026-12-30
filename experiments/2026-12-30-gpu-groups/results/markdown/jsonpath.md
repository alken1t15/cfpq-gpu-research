# jsonpath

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

`name_resolution.cnf` · Эталонных пар 59764. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 65,933498715 | 70,108695220 | 64,432702294 | 64,638984901 | 67,771252160 | 66,577026658 | 2,380499865 | +0,00 | -5509,79 | ok | exact |
| 1 | 11,538713094 | 10,675326475 | 11,165901721 | 10,480000869 | 9,745536879 | 10,721095808 | 0,685253083 | +83,90 | -803,36 | ok | exact |
| 2 | 64,762717936 | 66,805067817 | 65,485041103 | 67,956335372 | 66,522053109 | 66,306243067 | 1,232380544 | +0,41 | -5486,97 | ok | exact |
| 3 | 10,991244442 | 10,490415423 | 10,651057639 | 10,637650424 | 9,271179187 | 10,408309423 | 0,661653950 | +84,37 | -777,01 | ok | exact |
| 4 | 2,956039604 | 2,908190634 | 2,965413531 | 3,119490459 | 2,940302557 | 2,977887357 | 0,082089295 | +95,53 | -150,92 | ok | exact |
| 5 | 1,974480675 | 1,988238828 | 2,033669066 | 2,041320138 | 2,073357840 | 2,022213309 | 0,040449778 | +96,96 | -70,39 | ok | exact |
| 6 | 3,022945822 | 2,952703914 | 2,949473674 | 2,956490872 | 3,083851964 | 2,993093249 | 0,059165066 | +95,50 | -152,20 | ok | exact |
| 7 | 2,107601312 | 2,103876713 | 1,982214079 | 1,978565320 | 1,992002712 | 2,032852027 | 0,066730571 | +96,95 | -71,29 | ok | exact |
| 8 | 70,114919152 | 69,931878460 | 70,838120223 | 71,357378074 | 72,349529291 | 70,918365040 | 0,983117981 | -6,52 | -5875,59 | ok | exact |
| 9 | 6,035522443 | 5,519267637 | 5,627174888 | 6,697559034 | 6,096730774 | 5,995250955 | 0,465616982 | +91,00 | -405,16 | ok | exact |
| 10 | 70,773183213 | 69,904558511 | 72,362531752 | 69,285414547 | 72,239741203 | 70,913085845 | 1,373583075 | -6,51 | -5875,15 | ok | exact |
| 11 | 6,322324585 | 6,512197988 | 6,725576397 | 6,027099077 | 6,110359262 | 6,339511462 | 0,286912177 | +90,48 | -434,17 | ok | exact |
| 12 | 1,468573480 | 1,487415581 | 1,500098034 | 1,615472010 | 1,490377846 | 1,512387390 | 0,058747632 | +97,73 | -27,43 | ok | exact |
| 13 | 1,166101648 | 1,266924671 | 1,177829379 | 1,333081637 | 1,177211502 | 1,224229767 | 0,073167916 | +98,16 | -3,15 | ok | exact |
| 14 | 1,495133560 | 1,497787479 | 1,664175477 | 1,483430943 | 1,510306612 | 1,530166814 | 0,075519437 | +97,70 | -28,93 | ok | exact |
| 15 | 1,186107505 | 1,167761970 | 1,251178388 | 1,178270923 | 1,306771311 | 1,218018019 | 0,059372847 | +98,17 | -2,63 | ok | exact |
| 16 | 57,938114715 | 56,724939371 | 58,574944613 | 57,850437543 | 58,552756326 | 57,928238514 | 0,752052298 | +12,99 | -4781,04 | ok | exact |
| 17 | 7,729537289 | 8,083307434 | 8,144216628 | 8,079226012 | 8,495857522 | 8,106428977 | 0,272215195 | +87,82 | -583,05 | ok | exact |
| 18 | 56,077436601 | 57,147564146 | 56,216853564 | 59,321349972 | 59,845703460 | 57,721781549 | 1,758413177 | +13,30 | -4763,65 | ok | exact |
| 19 | 8,007165554 | 7,874571461 | 8,007187526 | 8,048647062 | 8,077047291 | 8,002923779 | 0,077613471 | +87,98 | -574,33 | ok | exact |
| 20 | 2,171717931 | 2,315609801 | 2,241596906 | 2,145745824 | 2,167227471 | 2,208379587 | 0,069932594 | +96,68 | -86,08 | ok | exact |
| 21 | 1,594885030 | 1,583320736 | 1,741808789 | 1,558422497 | 1,642353640 | 1,624158138 | 0,072488852 | +97,56 | -36,85 | ok | exact |
| 22 | 2,163737340 | 2,159745801 | 2,365576614 | 2,154609697 | 2,248080602 | 2,218350011 | 0,090883725 | +96,67 | -86,92 | ok | exact |
| 23 | 1,648049439 | 1,645621677 | 1,718881589 | 1,606278234 | 1,581508006 | 1,640067789 | 0,052146787 | +97,54 | -38,19 | ok | exact |
| 24 | 69,022124889 | 67,471234412 | 70,444684814 | 66,322940560 | 68,523637309 | 68,356924397 | 1,561294771 | -2,67 | -5659,76 | ok | exact |
| 25 | 5,155135583 | 5,021654377 | 5,048828717 | 4,973069229 | 5,298513572 | 5,099440296 | 0,129724672 | +92,34 | -329,68 | ok | exact |
| 26 | 66,539470495 | 65,976911380 | 69,176493292 | 66,673690504 | 65,881029526 | 66,849519039 | 1,345480491 | -0,41 | -5532,75 | ok | exact |
| 27 | 5,937375072 | 5,171713981 | 5,398764435 | 4,392371246 | 5,156439045 | 5,211332756 | 0,556225898 | +92,17 | -339,11 | ok | exact |
| 28 | 1,452777377 | 1,422883201 | 1,485626817 | 1,454790328 | 1,488475924 | 1,460910729 | 0,027020495 | +97,81 | -23,10 | ok | exact |
| 29 | 1,108362413 | 1,085387494 | 1,084423176 | 1,144337290 | 1,121896381 | 1,108881351 | 0,025381822 | +98,33 | +6,57 | ok | exact |
| 30 | 1,531647832 | 1,433000998 | 1,435270259 | 1,426604923 | 1,456605901 | 1,456625983 | 0,043427379 | +97,81 | -22,74 | ok | exact |
| 31 | 1,181605564 | 1,148714921 | 1,121617038 | 1,101578381 | 1,280906417 | 1,166884464 | 0,070466079 | +98,25 | +1,68 | ok | exact |
| -Am | 1,279806534 | 1,219689842 | 1,160845395 | 1,135706126 | 1,137955961 | 1,186800772 | 0,062052241 | +98,22 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +83,90 | +19,89 | +29,375461682 | 16 |
| 2. Правила грамматики | +0,41 | -5,23 | +0,114565812 | 16 |
| 3. Произведения | +95,53 | +77,61 | +34,816273224 | 16 |
| 4. Дельты | -6,52 | +28,85 | -0,429530317 | 16 |
| 5. Хранение и слияние | +12,99 | +4,20 | +2,095555552 | 16 |
