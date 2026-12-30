# django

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

`prov_derivation.cnf` · Эталонных пар 615946. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,069443646 | 0,063307996 | 0,064810918 | 0,076971335 | 0,062534381 | 0,067413655 | 0,005977209 | +0,00 | -11,56 | ok | exact |
| 1 | 0,070203933 | 0,071747358 | 0,070793559 | 0,066783956 | 0,069425554 | 0,069790872 | 0,001882740 | -3,53 | -15,49 | ok | exact |
| 2 | 0,066644552 | 0,064143208 | 0,066853431 | 0,068856517 | 0,066978180 | 0,066695178 | 0,001680151 | +1,07 | -10,37 | ok | exact |
| 3 | 0,067458273 | 0,066390277 | 0,072837978 | 0,067012644 | 0,066110350 | 0,067961904 | 0,002776198 | -0,81 | -12,47 | ok | exact |
| 4 | 0,071701757 | 0,075412521 | 0,075969690 | 0,071133997 | 0,070096180 | 0,072862829 | 0,002652584 | -8,08 | -20,58 | ok | exact |
| 5 | 0,074386546 | 0,076274378 | 0,061494957 | 0,059009881 | 0,070662049 | 0,068365562 | 0,007726730 | -1,41 | -13,14 | ok | exact |
| 6 | 0,068829027 | 0,067322304 | 0,053471907 | 0,063103397 | 0,068703181 | 0,064285963 | 0,006475200 | +4,64 | -6,38 | ok | exact |
| 7 | 0,062111306 | 0,068255233 | 0,066084616 | 0,068428522 | 0,059842338 | 0,064944403 | 0,003822900 | +3,66 | -7,47 | ok | exact |
| 8 | 0,070098863 | 0,063966189 | 0,060263744 | 0,076434870 | 0,063654577 | 0,066883649 | 0,006409467 | +0,79 | -10,68 | ok | exact |
| 9 | 0,068404123 | 0,068274601 | 0,072166751 | 0,064753990 | 0,061107166 | 0,066941326 | 0,004184624 | +0,70 | -10,78 | ok | exact |
| 10 | 0,059171267 | 0,066459463 | 0,068677396 | 0,059800077 | 0,058963536 | 0,062614348 | 0,004600240 | +7,12 | -3,62 | ok | exact |
| 11 | 0,069995080 | 0,070552536 | 0,066493810 | 0,064474642 | 0,072436883 | 0,068790590 | 0,003230840 | -2,04 | -13,84 | ok | exact |
| 12 | 0,067664192 | 0,072633350 | 0,075207578 | 0,070012824 | 0,065565686 | 0,070216726 | 0,003838550 | -4,16 | -16,20 | ok | exact |
| 13 | 0,073096347 | 0,073234925 | 0,061302409 | 0,068752316 | 0,072306057 | 0,069738411 | 0,005055508 | -3,45 | -15,41 | ok | exact |
| 14 | 0,066154274 | 0,059980391 | 0,069470205 | 0,070050631 | 0,064862700 | 0,066103640 | 0,004060455 | +1,94 | -9,39 | ok | exact |
| 15 | 0,066739503 | 0,071080685 | 0,060023779 | 0,059958918 | 0,067594235 | 0,065079424 | 0,004921240 | +3,46 | -7,70 | ok | exact |
| 16 | 0,073772516 | 0,066014997 | 0,068269579 | 0,078610055 | 0,049243116 | 0,067182053 | 0,011162254 | +0,34 | -11,18 | ok | exact |
| 17 | 0,070381163 | 0,069149417 | 0,060623771 | 0,069135866 | 0,067818497 | 0,067421743 | 0,003906759 | -0,01 | -11,57 | ok | exact |
| 18 | 0,065558528 | 0,056031495 | 0,066717686 | 0,068196978 | 0,056686144 | 0,062638166 | 0,005812617 | +7,08 | -3,66 | ok | exact |
| 19 | 0,062015943 | 0,077276934 | 0,069987249 | 0,066509053 | 0,063789242 | 0,067915684 | 0,006036089 | -0,74 | -12,39 | ok | exact |
| 20 | 0,068287980 | 0,076067123 | 0,069953615 | 0,071674877 | 0,061752704 | 0,069547260 | 0,005233101 | -3,16 | -15,09 | ok | exact |
| 21 | 0,061390728 | 0,050089569 | 0,071515051 | 0,074935167 | 0,071662162 | 0,065918535 | 0,010206213 | +2,22 | -9,09 | ok | exact |
| 22 | 0,069154665 | 0,069128355 | 0,065264856 | 0,067078374 | 0,070606394 | 0,068246529 | 0,002087238 | -1,24 | -12,94 | ok | exact |
| 23 | 0,064237778 | 0,072609271 | 0,066786790 | 0,044044223 | 0,069032796 | 0,063342172 | 0,011217627 | +6,04 | -4,82 | ok | exact |
| 24 | 0,047225635 | 0,066804342 | 0,070001285 | 0,071806153 | 0,069406368 | 0,065048757 | 0,010123296 | +3,51 | -7,65 | ok | exact |
| 25 | 0,067318377 | 0,070178695 | 0,072144107 | 0,044747697 | 0,067935376 | 0,064464850 | 0,011186737 | +4,37 | -6,68 | ok | exact |
| 26 | 0,063803923 | 0,066465349 | 0,056982970 | 0,068780948 | 0,039879908 | 0,059182620 | 0,011661428 | +12,21 | +2,06 | ok | exact |
| 27 | 0,066355309 | 0,046610248 | 0,068312608 | 0,078918853 | 0,057054986 | 0,063450401 | 0,012204965 | +5,88 | -5,00 | ok | exact |
| 28 | 0,069528144 | 0,068516906 | 0,066510474 | 0,067062957 | 0,056870224 | 0,065697741 | 0,005076147 | +2,55 | -8,72 | ok | exact |
| 29 | 0,065510165 | 0,069589661 | 0,071411564 | 0,063353676 | 0,085384872 | 0,071049988 | 0,008626631 | -5,39 | -17,58 | ok | exact |
| 30 | 0,073769106 | 0,070181627 | 0,056185497 | 0,056698921 | 0,063971205 | 0,064161271 | 0,007872276 | +4,82 | -6,18 | ok | exact |
| 31 | 0,067874488 | 0,070510056 | 0,060310464 | 0,069805036 | 0,063837410 | 0,066467491 | 0,004309509 | +1,40 | -9,99 | ok | exact |
| -Am | 0,068340733 | 0,059041519 | 0,041593286 | 0,068690868 | 0,064474801 | 0,060428241 | 0,011224212 | +10,36 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -3,53 | -3,59 | -0,000803936 | 16 |
| 2. Правила грамматики | +1,07 | +6,45 | +0,002916511 | 16 |
| 3. Произведения | -8,08 | -4,76 | -0,001352009 | 16 |
| 4. Дельты | +0,79 | -4,93 | +0,001165080 | 16 |
| 5. Хранение и слияние | +0,34 | -2,13 | +0,001684576 | 16 |
