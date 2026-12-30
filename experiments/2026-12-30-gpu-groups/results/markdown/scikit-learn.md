# scikit-learn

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

`prov_derivation.cnf` · Эталонных пар 217728. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,062805596 | 0,057400098 | 0,058657684 | 0,058742011 | 0,058139470 | 0,059148972 | 0,002112791 | +0,00 | -7,80 | ok | exact |
| 1 | 0,058751164 | 0,048799807 | 0,065556618 | 0,070937792 | 0,051674963 | 0,059144069 | 0,009262267 | +0,01 | -7,79 | ok | exact |
| 2 | 0,049032564 | 0,053960119 | 0,055988864 | 0,055158832 | 0,054674175 | 0,053762911 | 0,002745402 | +9,11 | +2,01 | ok | exact |
| 3 | 0,051988670 | 0,058955800 | 0,055586308 | 0,056031555 | 0,054994349 | 0,055511336 | 0,002490835 | +6,15 | -1,17 | ok | exact |
| 4 | 0,062828231 | 0,052734704 | 0,059312678 | 0,048076782 | 0,045322720 | 0,053655023 | 0,007374751 | +9,29 | +2,21 | ok | exact |
| 5 | 0,050269034 | 0,055495582 | 0,053104935 | 0,054964769 | 0,052392855 | 0,053245435 | 0,002099099 | +9,98 | +2,96 | ok | exact |
| 6 | 0,056726022 | 0,058615416 | 0,058749911 | 0,055851034 | 0,054389258 | 0,056866328 | 0,001856985 | +3,86 | -3,64 | ok | exact |
| 7 | 0,056116986 | 0,054700658 | 0,035287559 | 0,046561279 | 0,089297819 | 0,056392860 | 0,020172814 | +4,66 | -2,78 | ok | exact |
| 8 | 0,056882030 | 0,065855307 | 0,039467659 | 0,054865846 | 0,051494668 | 0,053713102 | 0,009574160 | +9,19 | +2,10 | ok | exact |
| 9 | 0,060396274 | 0,059238305 | 0,063563057 | 0,055544204 | 0,059491714 | 0,059646711 | 0,002868841 | -0,84 | -8,71 | ok | exact |
| 10 | 0,033553211 | 0,051248564 | 0,056189247 | 0,068466878 | 0,057987382 | 0,053489056 | 0,012789828 | +9,57 | +2,51 | ok | exact |
| 11 | 0,053909647 | 0,057754381 | 0,046546723 | 0,048207183 | 0,053002350 | 0,051884057 | 0,004522743 | +12,28 | +5,44 | ok | exact |
| 12 | 0,056998671 | 0,057972202 | 0,061485728 | 0,054812967 | 0,051931472 | 0,056640208 | 0,003566959 | +4,24 | -3,23 | ok | exact |
| 13 | 0,060735791 | 0,055390999 | 0,061937696 | 0,064142946 | 0,055189160 | 0,059479318 | 0,004015333 | -0,56 | -8,40 | ok | exact |
| 14 | 0,055215146 | 0,057606851 | 0,056973692 | 0,056669555 | 0,051828099 | 0,055658669 | 0,002313902 | +5,90 | -1,44 | ok | exact |
| 15 | 0,049278534 | 0,053312446 | 0,049384282 | 0,057871239 | 0,053165845 | 0,052602469 | 0,003535063 | +11,07 | +4,13 | ok | exact |
| 16 | 0,056596665 | 0,054143031 | 0,057639559 | 0,051561559 | 0,058307248 | 0,055649612 | 0,002779469 | +5,92 | -1,42 | ok | exact |
| 17 | 0,055677932 | 0,051089955 | 0,054529140 | 0,056161089 | 0,051961325 | 0,053883888 | 0,002254046 | +8,90 | +1,79 | ok | exact |
| 18 | 0,054799763 | 0,049790168 | 0,052143463 | 0,043372926 | 0,054211227 | 0,050863509 | 0,004626027 | +14,01 | +7,30 | ok | exact |
| 19 | 0,044633054 | 0,046455250 | 0,048744935 | 0,051610540 | 0,050368152 | 0,048362386 | 0,002840116 | +18,24 | +11,86 | ok | exact |
| 20 | 0,054368949 | 0,058578773 | 0,058604310 | 0,056359177 | 0,034625011 | 0,052507244 | 0,010150311 | +11,23 | +4,30 | ok | exact |
| 21 | 0,053204769 | 0,058018481 | 0,066974608 | 0,055499560 | 0,053884367 | 0,057516357 | 0,005602661 | +2,76 | -4,83 | ok | exact |
| 22 | 0,052722119 | 0,055396263 | 0,033021505 | 0,055177837 | 0,058768479 | 0,051017241 | 0,010287386 | +13,75 | +7,02 | ok | exact |
| 23 | 0,051597477 | 0,057092215 | 0,054767051 | 0,049127813 | 0,053095280 | 0,053135967 | 0,003030934 | +10,17 | +3,16 | ok | exact |
| 24 | 0,064187198 | 0,055765118 | 0,047320260 | 0,054109541 | 0,047106969 | 0,053697817 | 0,007045972 | +9,22 | +2,13 | ok | exact |
| 25 | 0,051528811 | 0,055179358 | 0,055736326 | 0,050316661 | 0,055346416 | 0,053621514 | 0,002508787 | +9,34 | +2,27 | ok | exact |
| 26 | 0,032764300 | 0,048130968 | 0,045408282 | 0,049927329 | 0,056432699 | 0,046532716 | 0,008702314 | +21,33 | +15,19 | ok | exact |
| 27 | 0,055840325 | 0,056475350 | 0,057806122 | 0,051032101 | 0,049331450 | 0,054097070 | 0,003693149 | +8,54 | +1,41 | ok | exact |
| 28 | 0,054672810 | 0,060363675 | 0,063821468 | 0,056664410 | 0,036372535 | 0,054378980 | 0,010659723 | +8,06 | +0,89 | ok | exact |
| 29 | 0,050383407 | 0,054287224 | 0,055247676 | 0,055564265 | 0,055118413 | 0,054120197 | 0,002141522 | +8,50 | +1,36 | ok | exact |
| 30 | 0,047512026 | 0,052998550 | 0,057690714 | 0,053174261 | 0,058153817 | 0,053905874 | 0,004318849 | +8,86 | +1,75 | ok | exact |
| 31 | 0,032609414 | 0,047576615 | 0,045720678 | 0,054122730 | 0,054374046 | 0,046880697 | 0,008861388 | +20,74 | +14,56 | ok | exact |
| -Am | 0,056887025 | 0,047603573 | 0,061309693 | 0,051068505 | 0,057471544 | 0,054868068 | 0,005467138 | +7,24 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +0,01 | +13,03 | -0,000502317 | 16 |
| 2. Правила грамматики | +9,11 | +13,38 | +0,003067831 | 16 |
| 3. Произведения | +9,29 | +13,34 | -0,000312134 | 16 |
| 4. Дельты | +9,19 | +11,77 | +0,000644668 | 16 |
| 5. Хранение и слияние | +5,92 | +10,88 | +0,003166841 | 16 |
