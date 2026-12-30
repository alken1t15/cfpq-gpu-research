# xz_field_sensitive_alias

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

`vf.cnf` · Эталонных пар 205164. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,899399150 | 0,815882971 | 0,828755952 | 0,956617931 | 0,846378714 | 0,869406944 | 0,058208476 | +0,00 | -121,58 | ok | exact |
| 1 | 0,563064319 | 0,591592068 | 0,563918094 | 0,669137715 | 0,611505131 | 0,599843465 | 0,043729598 | +31,01 | -52,88 | ok | exact |
| 2 | 0,806524762 | 0,807297393 | 0,863702684 | 0,893579900 | 0,797873579 | 0,833795664 | 0,042440669 | +4,10 | -112,50 | ok | exact |
| 3 | 0,613260091 | 0,585401986 | 0,526712377 | 0,549574533 | 0,556600400 | 0,566309877 | 0,033582506 | +34,86 | -44,33 | ok | exact |
| 4 | 0,496100140 | 0,423679426 | 0,460130918 | 0,525007730 | 0,438907182 | 0,468765079 | 0,041560799 | +46,08 | -19,47 | ok | exact |
| 5 | 0,439867515 | 0,489215588 | 0,441867604 | 0,451056022 | 0,483940213 | 0,461189388 | 0,023631053 | +46,95 | -17,54 | ok | exact |
| 6 | 0,446070168 | 0,476985562 | 0,508582869 | 0,474722678 | 0,533705130 | 0,488013281 | 0,033794705 | +43,87 | -24,38 | ok | exact |
| 7 | 0,444667769 | 0,467898972 | 0,499242645 | 0,464608890 | 0,498222173 | 0,474928090 | 0,023480808 | +45,37 | -21,04 | ok | exact |
| 8 | 0,572768323 | 0,519335131 | 0,511785182 | 0,577675796 | 0,573818270 | 0,551076540 | 0,032582848 | +36,61 | -40,45 | ok | exact |
| 9 | 0,443519058 | 0,435066298 | 0,410781846 | 0,512417731 | 0,439028926 | 0,448162772 | 0,038087210 | +48,45 | -14,22 | ok | exact |
| 10 | 0,542684960 | 0,541419258 | 0,541061842 | 0,561863649 | 0,552483391 | 0,547902620 | 0,009109720 | +36,98 | -39,64 | ok | exact |
| 11 | 0,412146721 | 0,468347643 | 0,454493061 | 0,466992551 | 0,453861534 | 0,451168302 | 0,022839264 | +48,11 | -14,98 | ok | exact |
| 12 | 0,329647434 | 0,388231463 | 0,366395846 | 0,325823349 | 0,320223783 | 0,346064375 | 0,029742156 | +60,20 | +11,80 | ok | exact |
| 13 | 0,308098727 | 0,313953175 | 0,292676566 | 0,312819696 | 0,359001962 | 0,317310025 | 0,024805768 | +63,50 | +19,13 | ok | exact |
| 14 | 0,297847024 | 0,385404064 | 0,418659728 | 0,301768341 | 0,433881134 | 0,367512058 | 0,064258298 | +57,73 | +6,34 | ok | exact |
| 15 | 0,307832697 | 0,303539627 | 0,339385765 | 0,352621422 | 0,339351597 | 0,328546222 | 0,021611611 | +62,21 | +16,27 | ok | exact |
| 16 | 0,932806337 | 0,916917258 | 0,922050657 | 0,801856815 | 0,806177461 | 0,875961706 | 0,065943606 | -0,75 | -123,25 | ok | exact |
| 17 | 0,614843568 | 0,587102933 | 0,559501512 | 0,573620773 | 0,586798709 | 0,584373499 | 0,020469449 | +32,78 | -48,93 | ok | exact |
| 18 | 0,885972042 | 0,818109560 | 0,802078850 | 0,890531576 | 0,895001143 | 0,858338634 | 0,044518738 | +1,27 | -118,76 | ok | exact |
| 19 | 0,638442916 | 0,644136587 | 0,579252151 | 0,692784231 | 0,691962279 | 0,649315633 | 0,046803273 | +25,32 | -65,48 | ok | exact |
| 20 | 0,490025807 | 0,457980814 | 0,500392688 | 0,455064644 | 0,455895025 | 0,471871796 | 0,021643165 | +45,72 | -20,26 | ok | exact |
| 21 | 0,450573432 | 0,452545774 | 0,514466032 | 0,430573690 | 0,473491221 | 0,464330030 | 0,031879262 | +46,59 | -18,34 | ok | exact |
| 22 | 0,485617804 | 0,430294962 | 0,448226790 | 0,509329081 | 0,414029270 | 0,457499581 | 0,039346777 | +47,38 | -16,60 | ok | exact |
| 23 | 0,478384373 | 0,469084233 | 0,477908154 | 0,459113247 | 0,494408344 | 0,475779670 | 0,013047423 | +45,28 | -21,26 | ok | exact |
| 24 | 0,739895925 | 0,587053919 | 0,582450522 | 0,615391258 | 0,650250835 | 0,635008492 | 0,064576543 | +26,96 | -61,84 | ok | exact |
| 25 | 0,597725155 | 0,482497177 | 0,470513526 | 0,517139775 | 0,508808162 | 0,515336759 | 0,049802815 | +40,73 | -31,34 | ok | exact |
| 26 | 0,569425431 | 0,581949729 | 0,599991464 | 0,616554100 | 0,661732553 | 0,605930655 | 0,035950311 | +30,31 | -54,43 | ok | exact |
| 27 | 0,505261478 | 0,465427779 | 0,549361988 | 0,475681292 | 0,507345834 | 0,500615674 | 0,032798601 | +42,42 | -27,59 | ok | exact |
| 28 | 0,348458348 | 0,324756721 | 0,380130529 | 0,338925513 | 0,371768912 | 0,352808005 | 0,022937709 | +59,42 | +10,08 | ok | exact |
| 29 | 0,357152757 | 0,320993646 | 0,366168652 | 0,361636461 | 0,350108995 | 0,351212102 | 0,017902716 | +59,60 | +10,49 | ok | exact |
| 30 | 0,329360061 | 0,367767350 | 0,350986459 | 0,346944035 | 0,379871064 | 0,354985794 | 0,019493509 | +59,17 | +9,53 | ok | exact |
| 31 | 0,321637896 | 0,371925603 | 0,323226032 | 0,358053579 | 0,335175623 | 0,342003747 | 0,022174920 | +60,66 | +12,84 | ok | exact |
| -Am | 0,384873736 | 0,400122701 | 0,399180409 | 0,378767476 | 0,398913272 | 0,392371519 | 0,009880828 | +54,87 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +31,01 | +3,66 | +0,097157248 | 16 |
| 2. Правила грамматики | +4,10 | +2,62 | +0,000629717 | 16 |
| 3. Произведения | +46,08 | +31,68 | +0,223108000 | 16 |
| 4. Дельты | +36,61 | +28,12 | +0,161504887 | 16 |
| 5. Хранение и слияние | -0,75 | -4,10 | -0,023461067 | 16 |
