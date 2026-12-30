# zulip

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

`prov_derivation.cnf` · Эталонных пар 209908. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,090111211 | 0,088828287 | 0,093477618 | 0,088205824 | 0,089134969 | 0,089951582 | 0,002087746 | +0,00 | -16,18 | ok | exact |
| 1 | 0,087615610 | 0,069115113 | 0,078242067 | 0,091456605 | 0,092364186 | 0,083758716 | 0,009912817 | +6,88 | -8,18 | ok | exact |
| 2 | 0,084751096 | 0,080816967 | 0,087453321 | 0,094155283 | 0,067861418 | 0,083007617 | 0,009763206 | +7,72 | -7,21 | ok | exact |
| 3 | 0,086568679 | 0,093761199 | 0,090199272 | 0,088632301 | 0,084717166 | 0,088775723 | 0,003472930 | +1,31 | -14,66 | ok | exact |
| 4 | 0,090425157 | 0,090477078 | 0,094922711 | 0,094620074 | 0,090114995 | 0,092112003 | 0,002433977 | -2,40 | -18,97 | ok | exact |
| 5 | 0,091284063 | 0,087038802 | 0,088215325 | 0,084024857 | 0,089563087 | 0,088025227 | 0,002738483 | +2,14 | -13,69 | ok | exact |
| 6 | 0,092759721 | 0,085325857 | 0,085379557 | 0,078552051 | 0,082296378 | 0,084862713 | 0,005226253 | +5,66 | -9,61 | ok | exact |
| 7 | 0,077079783 | 0,083008112 | 0,087444065 | 0,085723385 | 0,090337118 | 0,084718493 | 0,005031968 | +5,82 | -9,42 | ok | exact |
| 8 | 0,079125657 | 0,081275363 | 0,090504192 | 0,065819619 | 0,077062043 | 0,078757375 | 0,008870221 | +12,44 | -1,72 | ok | exact |
| 9 | 0,078171277 | 0,082458277 | 0,085139879 | 0,081259679 | 0,085870257 | 0,082579874 | 0,003105385 | +8,20 | -6,66 | ok | exact |
| 10 | 0,089431605 | 0,081509493 | 0,083702169 | 0,080031902 | 0,082773370 | 0,083489708 | 0,003596599 | +7,18 | -7,83 | ok | exact |
| 11 | 0,088360385 | 0,057539907 | 0,075604669 | 0,076174949 | 0,076488244 | 0,074833631 | 0,011036047 | +16,81 | +3,35 | ok | exact |
| 12 | 0,083161730 | 0,094113962 | 0,086366279 | 0,086693493 | 0,080954850 | 0,086258063 | 0,004990686 | +4,11 | -11,41 | ok | exact |
| 13 | 0,069006770 | 0,086532474 | 0,083964345 | 0,080778519 | 0,077005653 | 0,079457552 | 0,006843634 | +11,67 | -2,62 | ok | exact |
| 14 | 0,082794670 | 0,073558721 | 0,089092051 | 0,071840418 | 0,079385131 | 0,079334198 | 0,007012596 | +11,80 | -2,46 | ok | exact |
| 15 | 0,080427498 | 0,077220860 | 0,076945071 | 0,081216654 | 0,074969406 | 0,078155898 | 0,002599160 | +13,11 | -0,94 | ok | exact |
| 16 | 0,068049527 | 0,089392823 | 0,087958845 | 0,084017274 | 0,093776781 | 0,084639050 | 0,009908537 | +5,91 | -9,32 | ok | exact |
| 17 | 0,098989386 | 0,085894047 | 0,096975900 | 0,089076916 | 0,094171794 | 0,093021609 | 0,005452899 | -3,41 | -20,14 | ok | exact |
| 18 | 0,089087818 | 0,083845337 | 0,077376048 | 0,066627343 | 0,065465512 | 0,076480412 | 0,010397139 | +14,98 | +1,22 | ok | exact |
| 19 | 0,081641446 | 0,081369104 | 0,083002881 | 0,087695325 | 0,063510875 | 0,079443926 | 0,009262144 | +11,68 | -2,61 | ok | exact |
| 20 | 0,085339271 | 0,084259575 | 0,078445797 | 0,092808720 | 0,065885694 | 0,081347811 | 0,010040684 | +9,56 | -5,07 | ok | exact |
| 21 | 0,087973352 | 0,084592184 | 0,086329953 | 0,080642845 | 0,088980618 | 0,085703790 | 0,003283650 | +4,72 | -10,69 | ok | exact |
| 22 | 0,075463156 | 0,076497374 | 0,083282905 | 0,077298797 | 0,084537169 | 0,079415880 | 0,004177476 | +11,71 | -2,57 | ok | exact |
| 23 | 0,083382203 | 0,101128693 | 0,082354870 | 0,086339344 | 0,074914861 | 0,085623994 | 0,009634648 | +4,81 | -10,59 | ok | exact |
| 24 | 0,059867142 | 0,080568640 | 0,079970136 | 0,076373821 | 0,075899041 | 0,074535756 | 0,008460695 | +17,14 | +3,73 | ok | exact |
| 25 | 0,060350030 | 0,073710041 | 0,075266816 | 0,078762654 | 0,086523002 | 0,074922509 | 0,009529742 | +16,71 | +3,23 | ok | exact |
| 26 | 0,069737104 | 0,081183465 | 0,078505467 | 0,079205728 | 0,081348908 | 0,077996134 | 0,004778449 | +13,29 | -0,74 | ok | exact |
| 27 | 0,079136657 | 0,067719955 | 0,074555396 | 0,078242038 | 0,073948330 | 0,074720475 | 0,004514831 | +16,93 | +3,49 | ok | exact |
| 28 | 0,074862289 | 0,072387024 | 0,075357565 | 0,059671885 | 0,085605817 | 0,073576916 | 0,009277433 | +18,20 | +4,97 | ok | exact |
| 29 | 0,076442506 | 0,075528537 | 0,088753950 | 0,077707991 | 0,084018847 | 0,080490366 | 0,005689541 | +10,52 | -3,96 | ok | exact |
| 30 | 0,079726924 | 0,070206491 | 0,077770839 | 0,077611375 | 0,078072067 | 0,076677539 | 0,003714340 | +14,76 | +0,97 | ok | exact |
| 31 | 0,075302971 | 0,055731765 | 0,066860607 | 0,068592838 | 0,067977485 | 0,066893133 | 0,007059876 | +25,63 | +13,60 | ok | exact |
| -Am | 0,068852898 | 0,083989405 | 0,069957968 | 0,080900684 | 0,083428673 | 0,077425926 | 0,007423836 | +13,92 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +6,88 | +12,76 | +0,000082365 | 16 |
| 2. Правила грамматики | +7,72 | +16,89 | +0,003419295 | 16 |
| 3. Произведения | -2,40 | +10,48 | -0,000108718 | 16 |
| 4. Дельты | +12,44 | +21,88 | +0,007388089 | 16 |
| 5. Хранение и слияние | +5,91 | +14,41 | +0,004536817 | 16 |
