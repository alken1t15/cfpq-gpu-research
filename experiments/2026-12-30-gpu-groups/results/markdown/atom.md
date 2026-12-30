# atom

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

`nested_parentheses_subClassOf_type.cnf` · Эталонных пар 6. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,031504932 | 0,032735876 | 0,032583600 | 0,031538877 | 0,034359790 | 0,032544615 | 0,001164626 | +0,00 | -13,35 | ok | exact |
| 1 | 0,036044734 | 0,033456170 | 0,029339695 | 0,033224752 | 0,029211298 | 0,032255330 | 0,002937194 | +0,89 | -12,35 | ok | exact |
| 2 | 0,031223541 | 0,030942917 | 0,028378558 | 0,013041757 | 0,035171290 | 0,027751613 | 0,008574136 | +14,73 | +3,34 | ok | exact |
| 3 | 0,034302332 | 0,028952970 | 0,015032894 | 0,036231879 | 0,028196105 | 0,028543236 | 0,008293072 | +12,30 | +0,58 | ok | exact |
| 4 | 0,038871058 | 0,029219726 | 0,011506370 | 0,032929747 | 0,031488705 | 0,028803121 | 0,010307229 | +11,50 | -0,32 | ok | exact |
| 5 | 0,013891019 | 0,032905491 | 0,027684152 | 0,030413192 | 0,029919194 | 0,026962610 | 0,007539112 | +17,15 | +6,09 | ok | exact |
| 6 | 0,028200547 | 0,027449469 | 0,034757837 | 0,032655082 | 0,023104225 | 0,029233432 | 0,004583756 | +10,17 | -1,82 | ok | exact |
| 7 | 0,025042724 | 0,036097630 | 0,025014991 | 0,027820676 | 0,035311929 | 0,029857590 | 0,005465131 | +8,26 | -3,99 | ok | exact |
| 8 | 0,030005268 | 0,010584121 | 0,041346100 | 0,031091654 | 0,030258030 | 0,028657035 | 0,011157406 | +11,95 | +0,19 | ok | exact |
| 9 | 0,025684522 | 0,024642539 | 0,037792061 | 0,030036915 | 0,024121811 | 0,028455570 | 0,005715551 | +12,56 | +0,89 | ok | exact |
| 10 | 0,027078925 | 0,024353394 | 0,032996725 | 0,032240064 | 0,031506459 | 0,029635113 | 0,003742285 | +8,94 | -3,22 | ok | exact |
| 11 | 0,011141476 | 0,030122461 | 0,026539557 | 0,034177368 | 0,032085933 | 0,026813359 | 0,009201382 | +17,61 | +6,61 | ok | exact |
| 12 | 0,033678225 | 0,030062526 | 0,027690564 | 0,029636766 | 0,024988890 | 0,029211394 | 0,003201578 | +10,24 | -1,74 | ok | exact |
| 13 | 0,032820902 | 0,033852033 | 0,023340003 | 0,032949879 | 0,030378233 | 0,030668210 | 0,004294285 | +5,77 | -6,82 | ok | exact |
| 14 | 0,038664427 | 0,034779888 | 0,042163219 | 0,031318982 | 0,031880282 | 0,035761360 | 0,004614444 | -9,88 | -24,56 | ok | exact |
| 15 | 0,025088859 | 0,031241385 | 0,029601270 | 0,034111979 | 0,027739288 | 0,029556556 | 0,003422547 | +9,18 | -2,95 | ok | exact |
| 16 | 0,029760361 | 0,030021386 | 0,029630825 | 0,031893839 | 0,027709278 | 0,029803138 | 0,001486139 | +8,42 | -3,80 | ok | exact |
| 17 | 0,026876127 | 0,031440138 | 0,027541203 | 0,034312496 | 0,028498707 | 0,029733734 | 0,003097389 | +8,64 | -3,56 | ok | exact |
| 18 | 0,034265824 | 0,030582524 | 0,014965603 | 0,034266795 | 0,033504394 | 0,029517028 | 0,008274806 | +9,30 | -2,81 | ok | exact |
| 19 | 0,012884323 | 0,029719437 | 0,031847755 | 0,029921960 | 0,031318252 | 0,027138345 | 0,008019318 | +16,61 | +5,48 | ok | exact |
| 20 | 0,029591953 | 0,036259992 | 0,030637987 | 0,033100227 | 0,032787711 | 0,032475574 | 0,002573977 | +0,21 | -13,11 | ok | exact |
| 21 | 0,012308200 | 0,031884571 | 0,033301427 | 0,034652102 | 0,025873768 | 0,027604014 | 0,009184428 | +15,18 | +3,85 | ok | exact |
| 22 | 0,014333506 | 0,031928368 | 0,031225251 | 0,022574887 | 0,027447030 | 0,025501808 | 0,007265332 | +21,64 | +11,18 | ok | exact |
| 23 | 0,030256499 | 0,030633135 | 0,038536083 | 0,011692685 | 0,032943365 | 0,028812353 | 0,010125463 | +11,47 | -0,35 | ok | exact |
| 24 | 0,027512831 | 0,027416065 | 0,024733759 | 0,034124930 | 0,028087693 | 0,028375056 | 0,003466474 | +12,81 | +1,17 | ok | exact |
| 25 | 0,031523732 | 0,027729165 | 0,030812115 | 0,030375072 | 0,023669312 | 0,028821879 | 0,003217780 | +11,44 | -0,39 | ok | exact |
| 26 | 0,032057614 | 0,029253118 | 0,026875833 | 0,030575038 | 0,033991635 | 0,030550648 | 0,002706464 | +6,13 | -6,41 | ok | exact |
| 27 | 0,031955798 | 0,033717519 | 0,029711717 | 0,025500242 | 0,033615598 | 0,030900175 | 0,003427718 | +5,05 | -7,63 | ok | exact |
| 28 | 0,028798799 | 0,029371284 | 0,022350452 | 0,024553049 | 0,030712176 | 0,027157152 | 0,003539820 | +16,55 | +5,41 | ok | exact |
| 29 | 0,032476431 | 0,028343743 | 0,036621579 | 0,032787153 | 0,030505600 | 0,032146901 | 0,003069981 | +1,22 | -11,97 | ok | exact |
| 30 | 0,037198604 | 0,012033378 | 0,035691243 | 0,032728488 | 0,036116628 | 0,030753668 | 0,010595133 | +5,50 | -7,12 | ok | exact |
| 31 | 0,027923419 | 0,027119492 | 0,028349842 | 0,033335690 | 0,027890472 | 0,028923783 | 0,002505906 | +11,13 | -0,74 | ok | exact |
| -Am | 0,031614890 | 0,036978822 | 0,029827863 | 0,012304499 | 0,032827687 | 0,028710752 | 0,009541452 | +11,78 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +0,89 | +5,95 | +0,000533632 | 16 |
| 2. Правила грамматики | +14,73 | +10,03 | +0,000276579 | 16 |
| 3. Произведения | +11,50 | +6,40 | -0,000245853 | 16 |
| 4. Дельты | +11,95 | -0,39 | -0,000615645 | 16 |
| 5. Хранение и слияние | +8,42 | +2,14 | +0,000405930 | 16 |
