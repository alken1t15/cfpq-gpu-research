# generations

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

`nested_parentheses_subClassOf_type.cnf` · Эталонных пар 12. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,033208919 | 0,025823174 | 0,027376029 | 0,026653743 | 0,036838955 | 0,029980164 | 0,004811316 | +0,00 | +2,27 | ok | exact |
| 1 | 0,029039684 | 0,033711556 | 0,028060570 | 0,011400118 | 0,032149745 | 0,026872335 | 0,008946016 | +10,37 | +12,40 | ok | exact |
| 2 | 0,034469363 | 0,026333791 | 0,013812289 | 0,029747328 | 0,010843373 | 0,023041229 | 0,010251536 | +23,15 | +24,89 | ok | exact |
| 3 | 0,029719739 | 0,032449947 | 0,030657241 | 0,024955126 | 0,035471273 | 0,030650665 | 0,003865925 | -2,24 | +0,09 | ok | exact |
| 4 | 0,027322747 | 0,032888598 | 0,031781860 | 0,022915032 | 0,031585817 | 0,029298811 | 0,004151505 | +2,27 | +4,49 | ok | exact |
| 5 | 0,021764403 | 0,030812432 | 0,029549491 | 0,010479595 | 0,031947340 | 0,024910652 | 0,009000265 | +16,91 | +18,80 | ok | exact |
| 6 | 0,030204661 | 0,043707387 | 0,034314632 | 0,030945545 | 0,029407697 | 0,033715984 | 0,005889664 | -12,46 | -9,91 | ok | exact |
| 7 | 0,037540120 | 0,031182536 | 0,029014089 | 0,026732636 | 0,033456872 | 0,031585251 | 0,004161861 | -5,35 | -2,96 | ok | exact |
| 8 | 0,031704566 | 0,029601668 | 0,030565943 | 0,033326920 | 0,028271590 | 0,030694137 | 0,001938503 | -2,38 | -0,06 | ok | exact |
| 9 | 0,030694089 | 0,028913607 | 0,027045720 | 0,031836858 | 0,026184073 | 0,028934869 | 0,002379738 | +3,49 | +5,68 | ok | exact |
| 10 | 0,030122588 | 0,030696161 | 0,011466411 | 0,028835398 | 0,030997258 | 0,026423563 | 0,008402231 | +11,86 | +13,87 | ok | exact |
| 11 | 0,029297387 | 0,022076044 | 0,026419202 | 0,031463358 | 0,031422609 | 0,028135720 | 0,003965236 | +6,15 | +8,28 | ok | exact |
| 12 | 0,034039539 | 0,026734944 | 0,035097572 | 0,038617216 | 0,036650192 | 0,034227893 | 0,004529619 | -14,17 | -11,58 | ok | exact |
| 13 | 0,030180697 | 0,025285928 | 0,021575648 | 0,029616840 | 0,028222655 | 0,026976354 | 0,003564352 | +10,02 | +12,06 | ok | exact |
| 14 | 0,029314223 | 0,031360907 | 0,024171079 | 0,032930975 | 0,030100657 | 0,029575568 | 0,003316576 | +1,35 | +3,59 | ok | exact |
| 15 | 0,036389782 | 0,039559280 | 0,013086019 | 0,025855756 | 0,032851351 | 0,029548438 | 0,010518761 | +1,44 | +3,68 | ok | exact |
| 16 | 0,028666328 | 0,010895617 | 0,011649558 | 0,028631973 | 0,010610148 | 0,018090725 | 0,009645965 | +39,66 | +41,03 | ok | exact |
| 17 | 0,035921968 | 0,033475551 | 0,030987171 | 0,027502260 | 0,033526225 | 0,032282635 | 0,003191572 | -7,68 | -5,23 | ok | exact |
| 18 | 0,027501293 | 0,012030363 | 0,030548670 | 0,030135740 | 0,029754380 | 0,025994089 | 0,007894533 | +13,30 | +15,27 | ok | exact |
| 19 | 0,028677527 | 0,010740714 | 0,027335813 | 0,031384751 | 0,029917061 | 0,025611173 | 0,008446632 | +14,57 | +16,51 | ok | exact |
| 20 | 0,033967885 | 0,030113423 | 0,037372828 | 0,026635965 | 0,032469613 | 0,032111943 | 0,004038248 | -7,11 | -4,68 | ok | exact |
| 21 | 0,031671506 | 0,038187379 | 0,033174005 | 0,028428766 | 0,031248813 | 0,032542094 | 0,003592302 | -8,55 | -6,08 | ok | exact |
| 22 | 0,028914276 | 0,026830469 | 0,031291416 | 0,015567217 | 0,023306544 | 0,025181984 | 0,006122371 | +16,00 | +17,91 | ok | exact |
| 23 | 0,030683874 | 0,030503484 | 0,031906846 | 0,028790119 | 0,033646945 | 0,031106254 | 0,001802933 | -3,76 | -1,40 | ok | exact |
| 24 | 0,029282039 | 0,029758325 | 0,031575045 | 0,032619269 | 0,035291494 | 0,031705234 | 0,002417437 | -5,75 | -3,35 | ok | exact |
| 25 | 0,028396973 | 0,030576041 | 0,010303766 | 0,030570234 | 0,030221932 | 0,026013789 | 0,008828479 | +13,23 | +15,20 | ok | exact |
| 26 | 0,029238661 | 0,034227253 | 0,028483991 | 0,011505966 | 0,031719041 | 0,027034982 | 0,008969049 | +9,82 | +11,87 | ok | exact |
| 27 | 0,026772962 | 0,032209517 | 0,036792067 | 0,031707068 | 0,028859782 | 0,031268279 | 0,003794714 | -4,30 | -1,93 | ok | exact |
| 28 | 0,029776090 | 0,026669241 | 0,029535731 | 0,035545409 | 0,028572831 | 0,030019860 | 0,003322124 | -0,13 | +2,14 | ok | exact |
| 29 | 0,030189535 | 0,030528079 | 0,023201628 | 0,032820709 | 0,030090556 | 0,029366101 | 0,003622434 | +2,05 | +4,27 | ok | exact |
| 30 | 0,032151070 | 0,032302670 | 0,029384490 | 0,021648916 | 0,031965220 | 0,029490473 | 0,004544581 | +1,63 | +3,87 | ok | exact |
| 31 | 0,031296478 | 0,031095489 | 0,021739636 | 0,030374504 | 0,021899280 | 0,027281077 | 0,004997844 | +9,00 | +11,07 | ok | exact |
| -Am | 0,031155440 | 0,032121022 | 0,037292338 | 0,029369737 | 0,023446123 | 0,030676932 | 0,005001783 | -2,32 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +10,37 | +7,49 | -0,000406190 | 16 |
| 2. Правила грамматики | +23,15 | +7,10 | +0,000523929 | 16 |
| 3. Произведения | +2,27 | +12,75 | -0,002137822 | 16 |
| 4. Дельты | -2,38 | +12,30 | -0,000857522 | 16 |
| 5. Хранение и слияние | +39,66 | +7,67 | +0,000591934 | 16 |
