# enzyme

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

`nested_parentheses_broaderTransitive.cnf` · Эталонных пар 14267542. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,065916758 | 0,069584589 | 0,070552374 | 0,070473490 | 0,069025848 | 0,069110612 | 0,001895301 | +0,00 | -8,52 | ok | exact |
| 1 | 0,074004736 | 0,050426321 | 0,069892078 | 0,068305528 | 0,068019958 | 0,066129724 | 0,009097735 | +4,31 | -3,84 | ok | exact |
| 2 | 0,070500295 | 0,067686152 | 0,069305582 | 0,069863749 | 0,068891810 | 0,069249518 | 0,001062654 | -0,20 | -8,74 | ok | exact |
| 3 | 0,061289376 | 0,049315039 | 0,069575461 | 0,069922442 | 0,067704997 | 0,063561463 | 0,008687953 | +8,03 | +0,19 | ok | exact |
| 4 | 0,069169386 | 0,070546804 | 0,060705573 | 0,070899836 | 0,049626746 | 0,064189669 | 0,009144052 | +7,12 | -0,79 | ok | exact |
| 5 | 0,062559705 | 0,068042285 | 0,067839536 | 0,067877066 | 0,071442431 | 0,067552205 | 0,003181477 | +2,25 | -6,07 | ok | exact |
| 6 | 0,063334429 | 0,068100533 | 0,069729638 | 0,069257780 | 0,070459097 | 0,068176295 | 0,002839149 | +1,35 | -7,05 | ok | exact |
| 7 | 0,066619702 | 0,068292886 | 0,068097439 | 0,070470451 | 0,066731303 | 0,068042356 | 0,001557582 | +1,55 | -6,84 | ok | exact |
| 8 | 0,089958206 | 0,077978225 | 0,060323495 | 0,065687887 | 0,068183736 | 0,072426310 | 0,011705501 | -4,80 | -13,73 | ok | exact |
| 9 | 0,081337730 | 0,069774671 | 0,071178093 | 0,064691629 | 0,070681673 | 0,071532759 | 0,006059693 | -3,50 | -12,32 | ok | exact |
| 10 | 0,070343346 | 0,071295770 | 0,065462797 | 0,071243264 | 0,064273175 | 0,068523670 | 0,003384804 | +0,85 | -7,60 | ok | exact |
| 11 | 0,060175848 | 0,062006224 | 0,061240682 | 0,071672664 | 0,061789831 | 0,063377050 | 0,004691146 | +8,30 | +0,48 | ok | exact |
| 12 | 0,061557646 | 0,068995676 | 0,069565946 | 0,071720591 | 0,065865652 | 0,067541102 | 0,003946289 | +2,27 | -6,06 | ok | exact |
| 13 | 0,064541535 | 0,061536704 | 0,050055875 | 0,061523381 | 0,071327926 | 0,061797084 | 0,007687127 | +10,58 | +2,96 | ok | exact |
| 14 | 0,060973169 | 0,045436664 | 0,069872328 | 0,061546009 | 0,061959666 | 0,059957567 | 0,008898344 | +13,24 | +5,85 | ok | exact |
| 15 | 0,064021674 | 0,062409424 | 0,066303088 | 0,047408884 | 0,068669461 | 0,061762506 | 0,008364683 | +10,63 | +3,02 | ok | exact |
| 16 | 0,068632646 | 0,064225199 | 0,066565555 | 0,069675058 | 0,066499151 | 0,067119522 | 0,002114779 | +2,88 | -5,40 | ok | exact |
| 17 | 0,066817112 | 0,067711542 | 0,066854507 | 0,072798040 | 0,062542175 | 0,067344675 | 0,003655693 | +2,56 | -5,75 | ok | exact |
| 18 | 0,068404042 | 0,062459173 | 0,067652256 | 0,069045111 | 0,076209131 | 0,068753943 | 0,004914898 | +0,52 | -7,96 | ok | exact |
| 19 | 0,069880241 | 0,068761814 | 0,067993918 | 0,068421439 | 0,067870044 | 0,068585491 | 0,000805637 | +0,76 | -7,70 | ok | exact |
| 20 | 0,048191012 | 0,069774256 | 0,068293525 | 0,067210688 | 0,069719061 | 0,064637708 | 0,009255854 | +6,47 | -1,50 | ok | exact |
| 21 | 0,068505370 | 0,063269821 | 0,067083788 | 0,068444104 | 0,061191265 | 0,065698870 | 0,003299603 | +4,94 | -3,16 | ok | exact |
| 22 | 0,061350043 | 0,065891972 | 0,062854375 | 0,067909159 | 0,066681755 | 0,064937461 | 0,002738314 | +6,04 | -1,97 | ok | exact |
| 23 | 0,068410851 | 0,059424508 | 0,049709217 | 0,060969014 | 0,068460439 | 0,061394806 | 0,007742164 | +11,16 | +3,59 | ok | exact |
| 24 | 0,068979837 | 0,067960358 | 0,060205908 | 0,068034751 | 0,062488859 | 0,065533943 | 0,003926710 | +5,18 | -2,91 | ok | exact |
| 25 | 0,064190692 | 0,051208018 | 0,067772931 | 0,068142564 | 0,059032852 | 0,062069411 | 0,007090552 | +10,19 | +2,53 | ok | exact |
| 26 | 0,069397914 | 0,069746234 | 0,067602007 | 0,065707920 | 0,068545010 | 0,068199817 | 0,001621182 | +1,32 | -7,09 | ok | exact |
| 27 | 0,061400842 | 0,065352686 | 0,066776409 | 0,068774187 | 0,066783716 | 0,065817568 | 0,002753089 | +4,76 | -3,35 | ok | exact |
| 28 | 0,069280680 | 0,063742064 | 0,061257970 | 0,064937049 | 0,071309654 | 0,066105483 | 0,004111406 | +4,35 | -3,80 | ok | exact |
| 29 | 0,068753076 | 0,070761283 | 0,072935227 | 0,046412046 | 0,060047956 | 0,063781918 | 0,010872694 | +7,71 | -0,15 | ok | exact |
| 30 | 0,066909306 | 0,068128090 | 0,073033615 | 0,060979090 | 0,062139537 | 0,066237928 | 0,004864592 | +4,16 | -4,01 | ok | exact |
| 31 | 0,066273738 | 0,066704092 | 0,058886741 | 0,064656415 | 0,067128507 | 0,064729899 | 0,003397870 | +6,34 | -1,64 | ok | exact |
| -Am | 0,064479309 | 0,068918736 | 0,061334242 | 0,073655060 | 0,050031559 | 0,063683781 | 0,008935428 | +7,85 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +4,31 | +2,28 | +0,001720173 | 16 |
| 2. Правила грамматики | -0,20 | -1,49 | +0,000703979 | 16 |
| 3. Произведения | +7,12 | +1,65 | +0,002549539 | 16 |
| 4. Дельты | -4,80 | -5,43 | +0,000943144 | 16 |
| 5. Хранение и слияние | +2,88 | -4,80 | +0,000748841 | 16 |
