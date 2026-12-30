# unigraph_3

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

`unigraph_3.cnf` · Эталонных пар 52471840. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 1,160411481 | 1,163435557 | 1,117137199 | 1,126305505 | 1,153013052 | 1,144060559 | 0,020994044 | +0,00 | -4,74 | ok | exact |
| 1 | 1,145621346 | 1,124989381 | 1,152289343 | 1,112025655 | 1,149366360 | 1,136858417 | 0,017527772 | +0,63 | -4,08 | ok | exact |
| 2 | 1,115735142 | 1,131558379 | 1,160757823 | 1,155849735 | 1,140908794 | 1,140961975 | 0,018291696 | +0,27 | -4,46 | ok | exact |
| 3 | 1,113386219 | 1,108937883 | 1,156418435 | 1,147044028 | 1,113666202 | 1,127890553 | 0,022094158 | +1,41 | -3,26 | ok | exact |
| 4 | 1,111967869 | 1,130775214 | 1,154216702 | 1,138256931 | 1,123941812 | 1,131831706 | 0,015813840 | +1,07 | -3,62 | ok | exact |
| 5 | 1,155012654 | 1,163225389 | 1,124606679 | 1,116809810 | 1,115936702 | 1,135118247 | 0,022357451 | +0,78 | -3,92 | ok | exact |
| 6 | 1,160599218 | 1,167438072 | 1,164547301 | 1,127237844 | 1,162927094 | 1,156549906 | 0,016573872 | -1,09 | -5,88 | ok | exact |
| 7 | 1,176500496 | 1,171445251 | 1,170065284 | 1,121711600 | 1,115775537 | 1,151099634 | 0,029708131 | -0,62 | -5,38 | ok | exact |
| 8 | 1,101665162 | 1,108879953 | 1,059436119 | 1,105937934 | 1,102560581 | 1,095695950 | 0,020470993 | +4,23 | -0,31 | ok | exact |
| 9 | 1,034466290 | 1,055405481 | 1,066160277 | 1,099604254 | 1,105262978 | 1,072179856 | 0,029943775 | +6,28 | +1,84 | ok | exact |
| 10 | 1,060139869 | 1,111882618 | 1,066633525 | 1,099648216 | 1,118647569 | 1,091390359 | 0,026554540 | +4,60 | +0,08 | ok | exact |
| 11 | 1,101745914 | 1,089961043 | 1,102336423 | 1,065117686 | 1,067653609 | 1,085362935 | 0,018035619 | +5,13 | +0,63 | ok | exact |
| 12 | 1,109913541 | 1,055269772 | 1,115122433 | 1,106428088 | 1,083460908 | 1,094038948 | 0,024824135 | +4,37 | -0,16 | ok | exact |
| 13 | 1,058553534 | 1,058133737 | 1,072742528 | 1,085997312 | 1,065163480 | 1,068118118 | 0,011629163 | +6,64 | +2,21 | ok | exact |
| 14 | 1,061401099 | 1,073658788 | 1,101339225 | 1,105310459 | 1,103736696 | 1,089089253 | 0,020201919 | +4,80 | +0,29 | ok | exact |
| 15 | 1,062702589 | 1,107205049 | 1,066082122 | 1,066485353 | 1,061637193 | 1,072822461 | 0,019334396 | +6,23 | +1,78 | ok | exact |
| 16 | 1,154761224 | 1,160321243 | 1,156600449 | 1,155865463 | 1,157326053 | 1,156974886 | 0,002097185 | -1,13 | -5,92 | ok | exact |
| 17 | 1,156388833 | 1,154370527 | 1,155490880 | 1,106938426 | 1,109980090 | 1,136633751 | 0,025752076 | +0,65 | -4,06 | ok | exact |
| 18 | 1,137388904 | 1,161101159 | 1,168247461 | 1,136978748 | 1,109899059 | 1,142723066 | 0,023065748 | +0,12 | -4,62 | ok | exact |
| 19 | 1,108621511 | 1,107723525 | 1,154010959 | 1,112387694 | 1,166798400 | 1,129908418 | 0,028258100 | +1,24 | -3,44 | ok | exact |
| 20 | 1,105265814 | 1,119587252 | 1,137161059 | 1,148324092 | 1,115878739 | 1,125243391 | 0,017273837 | +1,64 | -3,02 | ok | exact |
| 21 | 1,145558711 | 1,152366041 | 1,137892527 | 1,149304384 | 1,114501267 | 1,139924586 | 0,015206809 | +0,36 | -4,36 | ok | exact |
| 22 | 1,124208019 | 1,112180480 | 1,128562031 | 1,162743915 | 1,111077181 | 1,127754325 | 0,020965280 | +1,43 | -3,25 | ok | exact |
| 23 | 1,113733890 | 1,120970464 | 1,106261119 | 1,155129590 | 1,154129512 | 1,130044915 | 0,023040035 | +1,23 | -3,46 | ok | exact |
| 24 | 1,061807354 | 1,092247092 | 1,107956155 | 1,061094754 | 1,074170061 | 1,079455083 | 0,020324997 | +5,65 | +1,18 | ok | exact |
| 25 | 1,053204124 | 1,065795810 | 1,068806725 | 1,065036619 | 1,072009875 | 1,064970631 | 0,007130963 | +6,91 | +2,50 | ok | exact |
| 26 | 1,110703416 | 1,124816925 | 1,115764494 | 1,115651752 | 1,061394977 | 1,105666313 | 0,025267330 | +3,36 | -1,22 | ok | exact |
| 27 | 1,054070090 | 1,060740997 | 1,117615428 | 1,069231154 | 1,102424127 | 1,080816359 | 0,027720332 | +5,53 | +1,05 | ok | exact |
| 28 | 1,120633033 | 1,081861411 | 1,075892188 | 1,124886216 | 1,124272620 | 1,105509094 | 0,024457363 | +3,37 | -1,21 | ok | exact |
| 29 | 1,072057623 | 1,129559215 | 1,122574652 | 1,120913367 | 1,115915417 | 1,112204055 | 0,022967984 | +2,78 | -1,82 | ok | exact |
| 30 | 1,110099933 | 1,120027162 | 1,076623248 | 1,118864023 | 1,123289396 | 1,109780752 | 0,019167030 | +3,00 | -1,60 | ok | exact |
| 31 | 1,075084490 | 1,081763750 | 1,089346787 | 1,122417691 | 1,068266356 | 1,087375815 | 0,021092423 | +4,95 | +0,45 | ok | exact |
| -Am | 1,099278819 | 1,103051842 | 1,096151378 | 1,066000716 | 1,096975066 | 1,092291564 | 0,014938602 | +4,53 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +0,63 | +2,02 | +0,010337301 | 16 |
| 2. Правила грамматики | +0,27 | +2,23 | -0,001901235 | 16 |
| 3. Произведения | +1,07 | -0,61 | -0,002809756 | 16 |
| 4. Дельты | +4,23 | +3,78 | +0,049943897 | 16 |
| 5. Хранение и слияние | -1,13 | -1,36 | -0,002619785 | 16 |
