# go_hierarchy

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

`nested_parentheses_subClassOf_type.cnf` · Эталонных пар 588976. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,053997683 | 0,054267463 | 0,058678274 | 0,054125403 | 0,046623104 | 0,053538385 | 0,004339547 | +0,00 | -3,97 | ok | exact |
| 1 | 0,053417452 | 0,055989759 | 0,052653709 | 0,058273421 | 0,049715901 | 0,054010048 | 0,003268261 | -0,88 | -4,88 | ok | exact |
| 2 | 0,047971785 | 0,056487213 | 0,059577812 | 0,054949050 | 0,036134136 | 0,051023999 | 0,009346717 | +4,70 | +0,91 | ok | exact |
| 3 | 0,055819049 | 0,045414689 | 0,061156605 | 0,046619305 | 0,054417076 | 0,052685345 | 0,006600010 | +1,59 | -2,31 | ok | exact |
| 4 | 0,054948355 | 0,054589700 | 0,054246793 | 0,053331307 | 0,049765366 | 0,053376304 | 0,002106082 | +0,30 | -3,65 | ok | exact |
| 5 | 0,054737806 | 0,056382647 | 0,034174803 | 0,053934713 | 0,056179653 | 0,051081924 | 0,009505776 | +4,59 | +0,80 | ok | exact |
| 6 | 0,055558211 | 0,054525201 | 0,049819100 | 0,053773905 | 0,048976622 | 0,052530608 | 0,002944217 | +1,88 | -2,01 | ok | exact |
| 7 | 0,058124465 | 0,060469524 | 0,055557578 | 0,051223971 | 0,056547027 | 0,056384513 | 0,003429875 | -5,32 | -9,50 | ok | exact |
| 8 | 0,054735346 | 0,035273766 | 0,052674124 | 0,054782661 | 0,053664916 | 0,050226163 | 0,008403662 | +6,19 | +2,46 | ok | exact |
| 9 | 0,047807504 | 0,050434490 | 0,051789460 | 0,055590784 | 0,056282718 | 0,052380991 | 0,003556044 | +2,16 | -1,72 | ok | exact |
| 10 | 0,049867141 | 0,061714759 | 0,050686936 | 0,058543919 | 0,057758170 | 0,055714185 | 0,005187806 | -4,06 | -8,19 | ok | exact |
| 11 | 0,057675793 | 0,060535971 | 0,054684489 | 0,055127321 | 0,050178947 | 0,055640504 | 0,003844279 | -3,93 | -8,05 | ok | exact |
| 12 | 0,045243385 | 0,050431196 | 0,054282946 | 0,054845106 | 0,047626986 | 0,050485924 | 0,004155736 | +5,70 | +1,96 | ok | exact |
| 13 | 0,054731024 | 0,054621824 | 0,056889460 | 0,054076698 | 0,057653703 | 0,055594542 | 0,001574218 | -3,84 | -7,96 | ok | exact |
| 14 | 0,055924335 | 0,054736706 | 0,055658592 | 0,055019026 | 0,053094921 | 0,054886716 | 0,001109390 | -2,52 | -6,59 | ok | exact |
| 15 | 0,061496811 | 0,054115546 | 0,056445516 | 0,055006583 | 0,055108587 | 0,056434609 | 0,002949646 | -5,41 | -9,59 | ok | exact |
| 16 | 0,052245440 | 0,052729360 | 0,055800356 | 0,046104250 | 0,051116311 | 0,051599143 | 0,003527473 | +3,62 | -0,20 | ok | exact |
| 17 | 0,052519739 | 0,049018580 | 0,054221800 | 0,045109186 | 0,054103933 | 0,050994648 | 0,003903574 | +4,75 | +0,97 | ok | exact |
| 18 | 0,052451177 | 0,049565940 | 0,034460774 | 0,052032776 | 0,054606423 | 0,048623418 | 0,008116967 | +9,18 | +5,58 | ok | exact |
| 19 | 0,054538676 | 0,035123242 | 0,053420943 | 0,058821718 | 0,056266489 | 0,051634214 | 0,009451966 | +3,56 | -0,27 | ok | exact |
| 20 | 0,052656828 | 0,051276405 | 0,054537552 | 0,054246606 | 0,053808001 | 0,053305078 | 0,001341095 | +0,44 | -3,52 | ok | exact |
| 21 | 0,035483859 | 0,052717210 | 0,047624272 | 0,057930567 | 0,053453670 | 0,049441916 | 0,008616991 | +7,65 | +3,99 | ok | exact |
| 22 | 0,048722518 | 0,054656756 | 0,054383305 | 0,060294923 | 0,048138019 | 0,053239104 | 0,004988089 | +0,56 | -3,39 | ok | exact |
| 23 | 0,057698144 | 0,055332832 | 0,053282470 | 0,046236840 | 0,047732505 | 0,052056558 | 0,004915050 | +2,77 | -1,09 | ok | exact |
| 24 | 0,049429246 | 0,052009177 | 0,052562388 | 0,034215770 | 0,053532726 | 0,048349861 | 0,008045739 | +9,69 | +6,11 | ok | exact |
| 25 | 0,051494955 | 0,046044263 | 0,056105865 | 0,055222268 | 0,054205659 | 0,052614602 | 0,004060273 | +1,73 | -2,17 | ok | exact |
| 26 | 0,057493274 | 0,050003710 | 0,054058611 | 0,053135252 | 0,034325822 | 0,049803334 | 0,009054526 | +6,98 | +3,28 | ok | exact |
| 27 | 0,055049454 | 0,054303284 | 0,054302145 | 0,058728802 | 0,047308555 | 0,053938448 | 0,004135296 | -0,75 | -4,75 | ok | exact |
| 28 | 0,054668194 | 0,053678463 | 0,052702939 | 0,057108541 | 0,054730484 | 0,054577724 | 0,001640125 | -1,94 | -5,99 | ok | exact |
| 29 | 0,053748788 | 0,053347338 | 0,056756811 | 0,052078989 | 0,051009248 | 0,053388235 | 0,002170984 | +0,28 | -3,68 | ok | exact |
| 30 | 0,056407414 | 0,056395312 | 0,055151684 | 0,067614215 | 0,053790582 | 0,057871841 | 0,005551902 | -8,09 | -12,38 | ok | exact |
| 31 | 0,054805104 | 0,040899850 | 0,045365720 | 0,056812208 | 0,054895653 | 0,050555707 | 0,007003711 | +5,57 | +1,82 | ok | exact |
| -Am | 0,057592961 | 0,036955442 | 0,054650002 | 0,054196738 | 0,054078395 | 0,051494708 | 0,008253957 | +3,82 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -0,88 | +12,64 | -0,000605313 | 16 |
| 2. Правила грамматики | +4,70 | +5,31 | -0,001128601 | 16 |
| 3. Произведения | +0,30 | +6,27 | -0,001402126 | 16 |
| 4. Дельты | +6,19 | +2,88 | -0,001058636 | 16 |
| 5. Хранение и слияние | +3,62 | +10,42 | +0,001500058 | 16 |
