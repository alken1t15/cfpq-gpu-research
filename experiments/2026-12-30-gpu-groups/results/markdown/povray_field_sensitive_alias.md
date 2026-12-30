# povray_field_sensitive_alias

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

`vf.cnf` · Эталонных пар 27219043. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 4,849768354 | 4,758158138 | 4,884012544 | 4,779062394 | 4,779158875 | 4,810032061 | 0,053979771 | +0,00 | -71,99 | ok | exact |
| 1 | 3,752749556 | 3,855475906 | 3,738000943 | 3,791311201 | 3,756652365 | 3,778837994 | 0,047088809 | +21,44 | -35,12 | ok | exact |
| 2 | 4,839898905 | 4,820558644 | 4,822108683 | 5,163482066 | 4,822528829 | 4,893715425 | 0,151010952 | -1,74 | -74,99 | ok | exact |
| 3 | 3,755724881 | 3,744296675 | 3,723011226 | 3,747259180 | 3,739078946 | 3,741874182 | 0,012148385 | +22,21 | -33,80 | ok | exact |
| 4 | 3,735422913 | 3,612184105 | 3,766183079 | 3,592553258 | 3,563401880 | 3,653949047 | 0,090756558 | +24,03 | -30,66 | ok | exact |
| 5 | 3,618683116 | 3,691584584 | 3,588280899 | 3,668332476 | 3,629315887 | 3,639239392 | 0,040939685 | +24,34 | -30,13 | ok | exact |
| 6 | 3,577171550 | 3,674833099 | 3,731469903 | 3,598580669 | 3,638156912 | 3,644042427 | 0,061572628 | +24,24 | -30,30 | ok | exact |
| 7 | 3,589249635 | 3,543306992 | 3,554463596 | 3,617072775 | 3,612173466 | 3,583253293 | 0,033319077 | +25,50 | -28,13 | ok | exact |
| 8 | 3,408735253 | 3,301748973 | 3,258867877 | 3,296501159 | 3,333218515 | 3,319814355 | 0,056282621 | +30,98 | -18,71 | ok | exact |
| 9 | 3,015826857 | 2,957202496 | 3,063385874 | 2,979277517 | 3,061715950 | 3,015481739 | 0,047801003 | +37,31 | -7,83 | ok | exact |
| 10 | 3,299183416 | 3,322665084 | 3,326815166 | 3,397871112 | 3,462469464 | 3,361800848 | 0,067290012 | +30,11 | -20,21 | ok | exact |
| 11 | 3,027065645 | 2,987055954 | 2,993153383 | 3,007624129 | 3,014366022 | 3,005853027 | 0,016126019 | +37,51 | -7,48 | ok | exact |
| 12 | 2,799334011 | 2,768395488 | 2,830980868 | 2,773468142 | 2,810559906 | 2,796547683 | 0,026052646 | +41,86 | +0,00 | ok | exact |
| 13 | 2,818378038 | 2,805211967 | 2,729202626 | 2,765797253 | 2,800435022 | 2,783804981 | 0,036179445 | +42,13 | +0,46 | ok | exact |
| 14 | 2,758252603 | 2,792761406 | 2,749425413 | 2,767881778 | 2,781765898 | 2,770017420 | 0,017480834 | +42,41 | +0,95 | ok | exact |
| 15 | 2,860797583 | 2,799809164 | 2,789114601 | 2,759463008 | 2,754166789 | 2,792670229 | 0,042691269 | +41,94 | +0,14 | ok | exact |
| 16 | 4,622657803 | 4,638922499 | 4,706237932 | 4,721699895 | 4,655240362 | 4,668951698 | 0,043027647 | +2,93 | -66,95 | ok | exact |
| 17 | 3,807385940 | 3,824722826 | 4,013876563 | 3,823639245 | 3,907437134 | 3,875412342 | 0,086711302 | +19,43 | -38,57 | ok | exact |
| 18 | 4,752465409 | 4,716212218 | 4,715099766 | 4,550118322 | 4,701380702 | 4,687055283 | 0,078854381 | +2,56 | -67,60 | ok | exact |
| 19 | 3,837977857 | 3,827610163 | 4,032649025 | 3,762360488 | 3,821522175 | 3,856423942 | 0,102824898 | +19,83 | -37,90 | ok | exact |
| 20 | 3,667545479 | 3,570488789 | 3,622331196 | 3,592543105 | 3,855411662 | 3,661664046 | 0,114248014 | +23,87 | -30,93 | ok | exact |
| 21 | 3,676804611 | 3,556595250 | 3,634382361 | 3,653560948 | 3,630886963 | 3,630446027 | 0,045147105 | +24,52 | -29,81 | ok | exact |
| 22 | 3,645481407 | 3,795128246 | 3,720244951 | 3,642825808 | 3,666867340 | 3,694109550 | 0,064468389 | +23,20 | -32,09 | ok | exact |
| 23 | 3,597896828 | 3,624624415 | 3,583059049 | 3,585861918 | 3,602685015 | 3,598825445 | 0,016567874 | +25,18 | -28,68 | ok | exact |
| 24 | 3,509019872 | 3,530584220 | 3,610072747 | 3,501786283 | 3,503043871 | 3,530901399 | 0,045745863 | +26,59 | -26,26 | ok | exact |
| 25 | 3,230828896 | 3,246514046 | 3,242142065 | 3,343448416 | 3,209074899 | 3,254401664 | 0,051845992 | +32,34 | -16,37 | ok | exact |
| 26 | 3,602152620 | 3,610711677 | 3,580637548 | 3,523291704 | 3,583595948 | 3,580077899 | 0,034143387 | +25,57 | -28,01 | ok | exact |
| 27 | 3,204271981 | 3,242168826 | 3,202711700 | 3,313901365 | 3,305452223 | 3,253701219 | 0,053568649 | +32,36 | -16,34 | ok | exact |
| 28 | 3,061174136 | 3,030718924 | 3,025702895 | 3,009943399 | 2,979728574 | 3,021453586 | 0,029812272 | +37,18 | -8,04 | ok | exact |
| 29 | 2,932595938 | 3,003269346 | 2,985793259 | 2,989269358 | 3,078419743 | 2,997869529 | 0,052435522 | +37,67 | -7,20 | ok | exact |
| 30 | 2,998890791 | 3,001679312 | 2,972207991 | 3,126878837 | 3,017199996 | 3,023371385 | 0,060082063 | +37,14 | -8,11 | ok | exact |
| 31 | 2,975993379 | 2,966361120 | 2,946809493 | 3,104499588 | 2,951735567 | 2,989079829 | 0,065556256 | +37,86 | -6,88 | ok | exact |
| -Am | 2,797601097 | 2,781804732 | 2,839641804 | 2,773597993 | 2,790543776 | 2,796637880 | 0,025682008 | +41,86 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +21,44 | +1,13 | +0,332520580 | 16 |
| 2. Правила грамматики | -1,74 | +0,29 | -0,002316491 | 16 |
| 3. Произведения | +24,03 | +8,13 | +0,522124451 | 16 |
| 4. Дельты | +30,98 | +16,94 | +0,870061585 | 16 |
| 5. Хранение и слияние | +2,93 | -7,03 | -0,108300671 | 16 |
