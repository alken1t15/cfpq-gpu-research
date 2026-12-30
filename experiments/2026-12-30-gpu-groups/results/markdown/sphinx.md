# sphinx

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

`prov_derivation.cnf` · Эталонных пар 304084. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,067236187 | 0,062578030 | 0,066263499 | 0,058281609 | 0,057254997 | 0,062322864 | 0,004520771 | +0,00 | -17,64 | ok | exact |
| 1 | 0,064046483 | 0,067411862 | 0,064980939 | 0,059866339 | 0,064353309 | 0,064131786 | 0,002726277 | -2,90 | -21,05 | ok | exact |
| 2 | 0,060754360 | 0,062700205 | 0,038036600 | 0,059300039 | 0,040078577 | 0,052173956 | 0,012055801 | +16,28 | +1,52 | ok | exact |
| 3 | 0,057278617 | 0,059184103 | 0,044104071 | 0,036510711 | 0,058092691 | 0,051034039 | 0,010175883 | +18,11 | +3,67 | ok | exact |
| 4 | 0,056815072 | 0,069764821 | 0,058390028 | 0,060895484 | 0,067540071 | 0,062681095 | 0,005696506 | -0,57 | -18,31 | ok | exact |
| 5 | 0,057987344 | 0,064127058 | 0,064065848 | 0,043716548 | 0,062380279 | 0,058455415 | 0,008609622 | +6,21 | -10,34 | ok | exact |
| 6 | 0,062976809 | 0,054674354 | 0,057072991 | 0,060582952 | 0,059422739 | 0,058945969 | 0,003198024 | +5,42 | -11,26 | ok | exact |
| 7 | 0,051571018 | 0,059197245 | 0,038033391 | 0,056682964 | 0,064129111 | 0,053922746 | 0,009970096 | +13,48 | -1,78 | ok | exact |
| 8 | 0,064558759 | 0,057135686 | 0,064743129 | 0,067431811 | 0,059437707 | 0,062661418 | 0,004231315 | -0,54 | -18,27 | ok | exact |
| 9 | 0,054848544 | 0,061720669 | 0,072497869 | 0,061788795 | 0,041016450 | 0,058374465 | 0,011576464 | +6,34 | -10,18 | ok | exact |
| 10 | 0,058277544 | 0,057662926 | 0,058311647 | 0,059946848 | 0,057744440 | 0,058388681 | 0,000920317 | +6,31 | -10,21 | ok | exact |
| 11 | 0,058058774 | 0,060988183 | 0,057499146 | 0,068158848 | 0,060242813 | 0,060989553 | 0,004264060 | +2,14 | -15,12 | ok | exact |
| 12 | 0,057661270 | 0,060798432 | 0,054789195 | 0,060994373 | 0,055144374 | 0,057877529 | 0,002970737 | +7,13 | -9,24 | ok | exact |
| 13 | 0,058770951 | 0,062116806 | 0,055010207 | 0,038586822 | 0,064620047 | 0,055820967 | 0,010288791 | +10,43 | -5,36 | ok | exact |
| 14 | 0,057272137 | 0,052875764 | 0,057950057 | 0,056983733 | 0,051130737 | 0,055242486 | 0,003040979 | +11,36 | -4,27 | ok | exact |
| 15 | 0,059357095 | 0,056167747 | 0,060874483 | 0,052494356 | 0,056395176 | 0,057057771 | 0,003236901 | +8,45 | -7,70 | ok | exact |
| 16 | 0,060680938 | 0,063926323 | 0,061902716 | 0,060037502 | 0,065811250 | 0,062471746 | 0,002383507 | -0,24 | -17,92 | ok | exact |
| 17 | 0,061296860 | 0,058662153 | 0,058878963 | 0,036965211 | 0,053270045 | 0,053814646 | 0,009865713 | +13,65 | -1,58 | ok | exact |
| 18 | 0,058820537 | 0,057812319 | 0,055052145 | 0,053720946 | 0,051562482 | 0,055393686 | 0,002965886 | +11,12 | -4,56 | ok | exact |
| 19 | 0,066272921 | 0,053393204 | 0,058671431 | 0,052408505 | 0,059124504 | 0,057974113 | 0,005537161 | +6,98 | -9,43 | ok | exact |
| 20 | 0,061495696 | 0,055127140 | 0,063101963 | 0,057835805 | 0,053581348 | 0,058228390 | 0,004055671 | +6,57 | -9,91 | ok | exact |
| 21 | 0,054213448 | 0,069240061 | 0,036521685 | 0,055736243 | 0,054070898 | 0,053956467 | 0,011627624 | +13,42 | -1,84 | ok | exact |
| 22 | 0,052973367 | 0,050370423 | 0,047259427 | 0,047404793 | 0,055085773 | 0,050618757 | 0,003434194 | +18,78 | +4,46 | ok | exact |
| 23 | 0,057726649 | 0,052538111 | 0,057207123 | 0,054456010 | 0,064960948 | 0,057377768 | 0,004733244 | +7,93 | -8,30 | ok | exact |
| 24 | 0,062125298 | 0,039408014 | 0,055313188 | 0,052845869 | 0,074006510 | 0,056739776 | 0,012695783 | +8,96 | -7,10 | ok | exact |
| 25 | 0,050529827 | 0,053605127 | 0,055384783 | 0,060615132 | 0,037535667 | 0,051534107 | 0,008639253 | +17,31 | +2,73 | ok | exact |
| 26 | 0,052205238 | 0,051152352 | 0,054954465 | 0,053067106 | 0,053789776 | 0,053033787 | 0,001456702 | +14,90 | -0,10 | ok | exact |
| 27 | 0,057300611 | 0,054335136 | 0,056122264 | 0,056096097 | 0,037205104 | 0,052211842 | 0,008455545 | +16,22 | +1,45 | ok | exact |
| 28 | 0,054841786 | 0,066416563 | 0,053681924 | 0,050348843 | 0,058126307 | 0,056683085 | 0,006110308 | +9,05 | -6,99 | ok | exact |
| 29 | 0,059438217 | 0,063548818 | 0,059078261 | 0,059678510 | 0,055113111 | 0,059371383 | 0,002990341 | +4,74 | -12,06 | ok | exact |
| 30 | 0,048818644 | 0,058531006 | 0,057938542 | 0,051575246 | 0,059343154 | 0,055241318 | 0,004733206 | +11,36 | -4,27 | ok | exact |
| 31 | 0,050422628 | 0,059281202 | 0,047875770 | 0,054031532 | 0,055861572 | 0,053494541 | 0,004482853 | +14,17 | -0,97 | ok | exact |
| -Am | 0,053883617 | 0,052328501 | 0,058356941 | 0,035859155 | 0,064470955 | 0,052979834 | 0,010669089 | +14,99 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | -2,90 | +3,16 | +0,001198933 | 16 |
| 2. Правила грамматики | +16,28 | +9,90 | +0,003251508 | 16 |
| 3. Произведения | -0,57 | -2,46 | +0,000517174 | 16 |
| 4. Дельты | -0,54 | +6,77 | +0,000548796 | 16 |
| 5. Хранение и слияние | -0,24 | +6,24 | +0,002620958 | 16 |
