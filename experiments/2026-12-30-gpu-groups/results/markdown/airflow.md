# airflow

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

`prov_derivation.cnf` · Эталонных пар 91350. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,098174084 | 0,078283303 | 0,095538342 | 0,077146299 | 0,092433803 | 0,088315166 | 0,009895928 | +0,00 | +2,14 | ok | exact |
| 1 | 0,092283404 | 0,095188192 | 0,091053442 | 0,097314181 | 0,104745638 | 0,096116971 | 0,005410300 | -8,83 | -6,51 | ok | exact |
| 2 | 0,093746801 | 0,093427967 | 0,095957303 | 0,092653494 | 0,092278520 | 0,093612817 | 0,001436087 | -6,00 | -3,73 | ok | exact |
| 3 | 0,088996972 | 0,091771309 | 0,093116757 | 0,092927967 | 0,085968715 | 0,090556344 | 0,003046901 | -2,54 | -0,34 | ok | exact |
| 4 | 0,101021174 | 0,099241570 | 0,097271669 | 0,098320173 | 0,088307683 | 0,096832454 | 0,004960523 | -9,64 | -7,30 | ok | exact |
| 5 | 0,095819690 | 0,079546381 | 0,096992237 | 0,095282518 | 0,090984769 | 0,091725119 | 0,007176923 | -3,86 | -1,64 | ok | exact |
| 6 | 0,070313033 | 0,084507078 | 0,092333848 | 0,086540073 | 0,090454978 | 0,084829802 | 0,008685031 | +3,95 | +6,00 | ok | exact |
| 7 | 0,094684737 | 0,086811282 | 0,086995148 | 0,071090891 | 0,093969488 | 0,086710309 | 0,009491374 | +1,82 | +3,92 | ok | exact |
| 8 | 0,092053505 | 0,095424513 | 0,091075016 | 0,092671545 | 0,095669691 | 0,093378854 | 0,002061381 | -5,73 | -3,47 | ok | exact |
| 9 | 0,086445332 | 0,072450594 | 0,088720501 | 0,106196184 | 0,084423407 | 0,087647204 | 0,012124262 | +0,76 | +2,88 | ok | exact |
| 10 | 0,088034263 | 0,078868889 | 0,077814969 | 0,087953208 | 0,086025102 | 0,083739286 | 0,005006177 | +5,18 | +7,21 | ok | exact |
| 11 | 0,078269539 | 0,085279410 | 0,086832219 | 0,083922089 | 0,082756253 | 0,083411902 | 0,003252700 | +5,55 | +7,57 | ok | exact |
| 12 | 0,088848271 | 0,096234771 | 0,107873431 | 0,080452527 | 0,091102402 | 0,092902280 | 0,010123139 | -5,19 | -2,94 | ok | exact |
| 13 | 0,091473043 | 0,083257532 | 0,092582684 | 0,088574991 | 0,099948501 | 0,091167350 | 0,006092840 | -3,23 | -1,02 | ok | exact |
| 14 | 0,076361753 | 0,085547668 | 0,082484376 | 0,087436273 | 0,082690737 | 0,082904161 | 0,004199793 | +6,13 | +8,14 | ok | exact |
| 15 | 0,065484181 | 0,066367862 | 0,085692488 | 0,087213217 | 0,087295418 | 0,078410633 | 0,011418973 | +11,21 | +13,11 | ok | exact |
| 16 | 0,094199795 | 0,118779939 | 0,075095830 | 0,090773682 | 0,092542137 | 0,094278277 | 0,015681201 | -6,75 | -4,47 | ok | exact |
| 17 | 0,090198958 | 0,091743039 | 0,072045958 | 0,093389612 | 0,088817340 | 0,087238981 | 0,008663103 | +1,22 | +3,33 | ok | exact |
| 18 | 0,095021124 | 0,088790551 | 0,088716614 | 0,085769941 | 0,087824426 | 0,089224531 | 0,003461983 | -1,03 | +1,13 | ok | exact |
| 19 | 0,087512272 | 0,086145470 | 0,094908039 | 0,080959652 | 0,080244338 | 0,085953954 | 0,005919954 | +2,67 | +4,76 | ok | exact |
| 20 | 0,096079859 | 0,072542136 | 0,094307645 | 0,092912188 | 0,093340389 | 0,089836443 | 0,009744265 | -1,72 | +0,45 | ok | exact |
| 21 | 0,098003360 | 0,093511218 | 0,073349015 | 0,088490126 | 0,097613437 | 0,090193431 | 0,010169744 | -2,13 | +0,06 | ok | exact |
| 22 | 0,087535133 | 0,085878478 | 0,091315391 | 0,079025724 | 0,085114476 | 0,085773840 | 0,004466367 | +2,88 | +4,96 | ok | exact |
| 23 | 0,085594388 | 0,085746806 | 0,089736484 | 0,088228801 | 0,088759517 | 0,087613199 | 0,001854749 | +0,79 | +2,92 | ok | exact |
| 24 | 0,080265494 | 0,084976966 | 0,087989198 | 0,088931793 | 0,091138072 | 0,086660305 | 0,004204261 | +1,87 | +3,97 | ok | exact |
| 25 | 0,080228759 | 0,080585520 | 0,068000911 | 0,083236844 | 0,067752534 | 0,075960914 | 0,007471275 | +13,99 | +15,83 | ok | exact |
| 26 | 0,084904245 | 0,084104315 | 0,076879660 | 0,083652307 | 0,083154557 | 0,082539017 | 0,003228432 | +6,54 | +8,54 | ok | exact |
| 27 | 0,075582635 | 0,082648765 | 0,084647152 | 0,080791008 | 0,059044811 | 0,076542874 | 0,010345435 | +13,33 | +15,18 | ok | exact |
| 28 | 0,084308278 | 0,085520983 | 0,083013913 | 0,087007015 | 0,078791659 | 0,083728370 | 0,003129730 | +5,19 | +7,22 | ok | exact |
| 29 | 0,090907995 | 0,082185998 | 0,080173470 | 0,082732100 | 0,078494502 | 0,082898813 | 0,004783000 | +6,13 | +8,14 | ok | exact |
| 30 | 0,061039543 | 0,076095258 | 0,073463452 | 0,084295693 | 0,077347607 | 0,074448311 | 0,008497857 | +15,70 | +17,51 | ok | exact |
| 31 | 0,071144926 | 0,083631797 | 0,074307099 | 0,083926820 | 0,083112865 | 0,079224701 | 0,006043919 | +10,29 | +12,21 | ok | exact |
| -Am | 0,091635536 | 0,087583855 | 0,091889871 | 0,085071214 | 0,095049559 | 0,090246007 | 0,003923415 | -2,19 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -8,83 | -6,42 | +0,001976951 | 16 |
| 2. Правила грамматики | -6,00 | +4,43 | +0,005211578 | 16 |
| 3. Произведения | -9,64 | -3,50 | +0,000998636 | 16 |
| 4. Дельты | -5,73 | +9,57 | +0,006452917 | 16 |
| 5. Хранение и слияние | -6,75 | -1,04 | +0,004384043 | 16 |
