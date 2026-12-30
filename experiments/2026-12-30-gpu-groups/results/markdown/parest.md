# parest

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

`aa.cnf` · Эталонных пар 1342540. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 8,557946262 | 8,630483477 | 10,065491395 | 10,191005585 | 9,218000124 | 9,332585369 | 0,771391454 | +0,00 | -2101,33 | ok | exact |
| 1 | 2,697897936 | 2,841353742 | 2,800132280 | 2,762731938 | 2,969145322 | 2,814252244 | 0,101388359 | +69,84 | -563,81 | ok | exact |
| 2 | 9,492020689 | 9,559670800 | 9,925677447 | 9,433938661 | 9,539705391 | 9,590202598 | 0,193703148 | -2,76 | -2162,09 | ok | exact |
| 3 | 2,666324727 | 2,723533650 | 2,680094160 | 2,896026103 | 2,796759480 | 2,752547624 | 0,094955865 | +70,51 | -549,26 | ok | exact |
| 4 | 0,398892460 | 0,400020077 | 0,395879523 | 0,407643183 | 0,403478999 | 0,401182848 | 0,004520271 | +95,70 | +5,37 | ok | exact |
| 5 | 0,443285212 | 0,394609979 | 0,398664248 | 0,399398741 | 0,415984662 | 0,410388568 | 0,020128992 | +95,60 | +3,20 | ok | exact |
| 6 | 0,405360468 | 0,412422962 | 0,415429890 | 0,397904933 | 0,395633052 | 0,405350261 | 0,008681578 | +95,66 | +4,39 | ok | exact |
| 7 | 0,412382311 | 0,397219089 | 0,408982434 | 0,408369280 | 0,404515935 | 0,406293810 | 0,005790456 | +95,65 | +4,17 | ok | exact |
| 8 | 11,929017867 | 11,730673388 | 12,006772494 | 12,801888008 | 11,940718144 | 12,081813980 | 0,415539479 | -29,46 | -2749,80 | ok | exact |
| 9 | 2,484409739 | 2,482965661 | 2,336027182 | 2,595968183 | 2,299335093 | 2,439741172 | 0,121182688 | +73,86 | -475,48 | ok | exact |
| 10 | 11,783039302 | 11,756295827 | 11,963249471 | 12,182196389 | 12,876490357 | 12,112254269 | 0,459956529 | -29,78 | -2756,98 | ok | exact |
| 11 | 2,397462064 | 2,585051614 | 2,328274709 | 2,401441977 | 2,310204562 | 2,404486985 | 0,108811412 | +74,24 | -467,16 | ok | exact |
| 12 | 0,425631069 | 0,425228532 | 0,399441060 | 0,414185440 | 0,420599489 | 0,417017118 | 0,010855840 | +95,53 | +1,64 | ok | exact |
| 13 | 0,415300010 | 0,420679255 | 0,420412112 | 0,436918032 | 0,423000731 | 0,423262028 | 0,008135435 | +95,46 | +0,16 | ok | exact |
| 14 | 0,411210341 | 0,400816668 | 0,435983325 | 0,399494476 | 0,420015715 | 0,413504105 | 0,015084914 | +95,57 | +2,46 | ok | exact |
| 15 | 0,428792202 | 0,424342338 | 0,417484561 | 0,416298745 | 0,424289014 | 0,422241372 | 0,005231212 | +95,48 | +0,40 | ok | exact |
| 16 | 8,043258792 | 7,529621846 | 7,558271609 | 7,596784965 | 7,638912254 | 7,673369893 | 0,210820714 | +17,78 | -1709,96 | ok | exact |
| 17 | 1,971537109 | 2,046780490 | 1,764744579 | 1,859451290 | 1,900313491 | 1,908565392 | 0,107509960 | +79,55 | -350,18 | ok | exact |
| 18 | 7,612706848 | 7,690699418 | 7,508623735 | 6,331227328 | 7,405508887 | 7,309753243 | 0,557479250 | +21,67 | -1624,19 | ok | exact |
| 19 | 1,889404539 | 1,798032552 | 1,883205029 | 1,987902548 | 1,948762602 | 1,901461454 | 0,072259369 | +79,63 | -348,51 | ok | exact |
| 20 | 0,308158305 | 0,331929422 | 0,322125230 | 0,316969799 | 0,303246737 | 0,316485899 | 0,011348600 | +96,61 | +25,35 | ok | exact |
| 21 | 0,315947027 | 0,321373663 | 0,305480966 | 0,321643104 | 0,317251714 | 0,316339295 | 0,006564391 | +96,61 | +25,38 | ok | exact |
| 22 | 0,327355311 | 0,311036441 | 0,348868659 | 0,315521129 | 0,306108797 | 0,321778067 | 0,017066514 | +96,55 | +24,10 | ok | exact |
| 23 | 0,333578150 | 0,307106531 | 0,327137028 | 0,318525530 | 0,321929637 | 0,321655375 | 0,009921455 | +96,55 | +24,13 | ok | exact |
| 24 | 8,771950999 | 8,382786966 | 8,345188364 | 8,258589676 | 8,400159469 | 8,431735095 | 0,197869574 | +9,65 | -1888,84 | ok | exact |
| 25 | 1,581857647 | 1,571632106 | 1,669592963 | 1,493604692 | 1,503026294 | 1,563942740 | 0,071063870 | +83,24 | -268,90 | ok | exact |
| 26 | 8,191402231 | 8,197773773 | 8,273996501 | 8,288899707 | 8,102293416 | 8,210873126 | 0,074854810 | +12,02 | -1836,74 | ok | exact |
| 27 | 1,605097086 | 1,460853138 | 1,475730792 | 1,527897749 | 1,561672219 | 1,526250197 | 0,059798101 | +83,65 | -260,01 | ok | exact |
| 28 | 0,324539753 | 0,320658754 | 0,342201787 | 0,317281118 | 0,346037986 | 0,330143880 | 0,013084726 | +96,46 | +22,13 | ok | exact |
| 29 | 0,345515966 | 0,328095073 | 0,341780474 | 0,346267437 | 0,328790506 | 0,338089891 | 0,008972377 | +96,38 | +20,25 | ok | exact |
| 30 | 0,325758608 | 0,346999892 | 0,316546821 | 0,342551318 | 0,339109347 | 0,334193197 | 0,012654792 | +96,42 | +21,17 | ok | exact |
| 31 | 0,326778841 | 0,340047954 | 0,365595486 | 0,334862258 | 0,339222413 | 0,341301390 | 0,014564196 | +96,34 | +19,50 | ok | exact |
| -Am | 0,419119023 | 0,432873750 | 0,424400235 | 0,427755325 | 0,415614013 | 0,423952469 | 0,006840020 | +95,46 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +69,84 | -2,13 | +3,586963963 | 16 |
| 2. Правила грамматики | -2,76 | -0,95 | +0,026548021 | 16 |
| 3. Произведения | +95,70 | +77,64 | +5,383413017 | 16 |
| 4. Дельты | -29,46 | -6,11 | -0,350539913 | 16 |
| 5. Хранение и слияние | +17,78 | +19,17 | +0,980074139 | 16 |
