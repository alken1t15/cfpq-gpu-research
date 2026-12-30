# go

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

`nested_parentheses_subClassOf_type.cnf` · Эталонных пар 640316. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,233742411 | 0,236331894 | 0,236879690 | 0,222316647 | 0,238716166 | 0,233597362 | 0,006552272 | +0,00 | -8,27 | ok | exact |
| 1 | 0,240986897 | 0,238208157 | 0,234377419 | 0,222531770 | 0,227257498 | 0,232672348 | 0,007662181 | +0,40 | -7,84 | ok | exact |
| 2 | 0,239469456 | 0,231153937 | 0,227610129 | 0,243241487 | 0,242433251 | 0,236781652 | 0,007012174 | -1,36 | -9,75 | ok | exact |
| 3 | 0,232645321 | 0,230322642 | 0,223602409 | 0,237695457 | 0,221262550 | 0,229105676 | 0,006700653 | +1,92 | -6,19 | ok | exact |
| 4 | 0,230014745 | 0,235307326 | 0,236126227 | 0,239621102 | 0,240826886 | 0,236379257 | 0,004242966 | -1,19 | -9,56 | ok | exact |
| 5 | 0,242039201 | 0,238951986 | 0,241515628 | 0,238090528 | 0,236555774 | 0,239430623 | 0,002315255 | -2,50 | -10,97 | ok | exact |
| 6 | 0,236052648 | 0,219124102 | 0,211596689 | 0,228165270 | 0,237516239 | 0,226490990 | 0,011089363 | +3,04 | -4,98 | ok | exact |
| 7 | 0,236636412 | 0,232695867 | 0,225466781 | 0,213512363 | 0,233419112 | 0,228346107 | 0,009242773 | +2,25 | -5,84 | ok | exact |
| 8 | 0,198460605 | 0,222484497 | 0,213173853 | 0,216534307 | 0,208564836 | 0,211843620 | 0,009039577 | +9,31 | +1,81 | ok | exact |
| 9 | 0,198723516 | 0,198847522 | 0,218632103 | 0,223699519 | 0,209907832 | 0,209962098 | 0,011332786 | +10,12 | +2,68 | ok | exact |
| 10 | 0,207663802 | 0,201430501 | 0,218298879 | 0,220670463 | 0,210940162 | 0,211800761 | 0,007846886 | +9,33 | +1,83 | ok | exact |
| 11 | 0,222811029 | 0,218834612 | 0,214053795 | 0,206328691 | 0,222815597 | 0,216968745 | 0,006955342 | +7,12 | -0,56 | ok | exact |
| 12 | 0,223136074 | 0,212621283 | 0,205597037 | 0,222981365 | 0,221058515 | 0,217078855 | 0,007730933 | +7,07 | -0,61 | ok | exact |
| 13 | 0,218557004 | 0,216695050 | 0,216987661 | 0,208262237 | 0,221861091 | 0,216472609 | 0,005027559 | +7,33 | -0,33 | ok | exact |
| 14 | 0,240117498 | 0,224240303 | 0,209256281 | 0,216108454 | 0,221617066 | 0,222267920 | 0,011512636 | +4,85 | -3,02 | ok | exact |
| 15 | 0,225102593 | 0,246380915 | 0,229129004 | 0,213514515 | 0,219182055 | 0,226661816 | 0,012511589 | +2,97 | -5,06 | ok | exact |
| 16 | 0,208824797 | 0,233270319 | 0,224711958 | 0,221194230 | 0,212043635 | 0,220008988 | 0,009847825 | +5,82 | -1,97 | ok | exact |
| 17 | 0,225088856 | 0,216120284 | 0,217785545 | 0,223273432 | 0,217972667 | 0,220048157 | 0,003894429 | +5,80 | -1,99 | ok | exact |
| 18 | 0,235004956 | 0,224705835 | 0,196612076 | 0,228341325 | 0,224309502 | 0,221794739 | 0,014716765 | +5,05 | -2,80 | ok | exact |
| 19 | 0,221461575 | 0,224846705 | 0,224392706 | 0,228965215 | 0,208771003 | 0,221687441 | 0,007699850 | +5,10 | -2,75 | ok | exact |
| 20 | 0,221106307 | 0,220131793 | 0,214616239 | 0,203342660 | 0,220710280 | 0,215981456 | 0,007540792 | +7,54 | -0,11 | ok | exact |
| 21 | 0,223494330 | 0,216300987 | 0,225385208 | 0,218233499 | 0,225526074 | 0,221788020 | 0,004259297 | +5,06 | -2,80 | ok | exact |
| 22 | 0,231045872 | 0,227974817 | 0,232718223 | 0,201478664 | 0,228334597 | 0,224310435 | 0,012912865 | +3,98 | -3,97 | ok | exact |
| 23 | 0,232960004 | 0,235005369 | 0,214936603 | 0,215356538 | 0,231893232 | 0,226030349 | 0,009999324 | +3,24 | -4,76 | ok | exact |
| 24 | 0,210216573 | 0,215818805 | 0,218875379 | 0,207333696 | 0,221265649 | 0,214702020 | 0,005834312 | +8,09 | +0,49 | ok | exact |
| 25 | 0,206598843 | 0,219603971 | 0,209693104 | 0,219520244 | 0,220338984 | 0,215151029 | 0,006495430 | +7,90 | +0,28 | ok | exact |
| 26 | 0,218628474 | 0,213893999 | 0,218824021 | 0,203865319 | 0,200785032 | 0,211199369 | 0,008408844 | +9,59 | +2,11 | ok | exact |
| 27 | 0,224382309 | 0,217039750 | 0,224006436 | 0,219114386 | 0,209622986 | 0,218833173 | 0,006034869 | +6,32 | -1,43 | ok | exact |
| 28 | 0,206491890 | 0,216665983 | 0,217920945 | 0,208507269 | 0,225046401 | 0,214926498 | 0,007529178 | +7,99 | +0,38 | ok | exact |
| 29 | 0,218994053 | 0,224140697 | 0,195170316 | 0,220017631 | 0,198274151 | 0,211319370 | 0,013508484 | +9,54 | +2,05 | ok | exact |
| 30 | 0,206429068 | 0,215885579 | 0,210085175 | 0,209662840 | 0,218589986 | 0,212130530 | 0,004964993 | +9,19 | +1,68 | ok | exact |
| 31 | 0,223612849 | 0,220333249 | 0,209019828 | 0,219942902 | 0,214770859 | 0,217535937 | 0,005716578 | +6,88 | -0,83 | ok | exact |
| -Am | 0,216338653 | 0,218208364 | 0,203984684 | 0,220578176 | 0,219654670 | 0,215752909 | 0,006770717 | +7,64 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +0,40 | -2,55 | -0,001294941 | 16 |
| 2. Правила грамматики | -1,36 | -2,94 | -0,001286458 | 16 |
| 3. Произведения | -1,19 | +0,59 | -0,001937100 | 16 |
| 4. Дельты | +9,31 | +3,76 | +0,011599953 | 16 |
| 5. Хранение и слияние | +5,82 | +4,03 | +0,006775808 | 16 |
