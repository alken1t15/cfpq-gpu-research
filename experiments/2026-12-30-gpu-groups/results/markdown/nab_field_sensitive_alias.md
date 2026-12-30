# nab_field_sensitive_alias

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

`vf.cnf` · Эталонных пар 262566. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 1,144549771 | 1,090490743 | 1,094413904 | 1,211000088 | 1,086501592 | 1,125391220 | 0,053352528 | +0,00 | -255,72 | ok | exact |
| 1 | 0,440510304 | 0,547953035 | 0,569482361 | 0,546056663 | 0,636234215 | 0,548047316 | 0,070364357 | +51,30 | -73,23 | ok | exact |
| 2 | 1,085024387 | 1,196491753 | 1,039611235 | 1,111568189 | 1,082354613 | 1,103010035 | 0,058270085 | +1,99 | -248,64 | ok | exact |
| 3 | 0,566931207 | 0,589842375 | 0,591057952 | 0,564975408 | 0,552860840 | 0,573133556 | 0,016706856 | +49,07 | -81,16 | ok | exact |
| 4 | 0,384759443 | 0,449754153 | 0,392244203 | 0,457414481 | 0,395991127 | 0,416032681 | 0,034623554 | +63,03 | -31,50 | ok | exact |
| 5 | 0,439925809 | 0,376878649 | 0,373155987 | 0,380430010 | 0,420044760 | 0,398087043 | 0,030065545 | +64,63 | -25,83 | ok | exact |
| 6 | 0,376541157 | 0,367983490 | 0,367948402 | 0,436404054 | 0,397884395 | 0,389352300 | 0,029006648 | +65,40 | -23,07 | ok | exact |
| 7 | 0,397353358 | 0,376243687 | 0,389250900 | 0,406091108 | 0,412757865 | 0,396339384 | 0,014315852 | +64,78 | -25,28 | ok | exact |
| 8 | 0,687868896 | 0,606566654 | 0,680124196 | 0,625069774 | 0,608477709 | 0,641621446 | 0,039441704 | +42,99 | -102,80 | ok | exact |
| 9 | 0,453276301 | 0,372274213 | 0,377330927 | 0,390580332 | 0,383917530 | 0,395475861 | 0,033037884 | +64,86 | -25,00 | ok | exact |
| 10 | 0,656481279 | 0,600369781 | 0,635941586 | 0,717639581 | 0,633314414 | 0,648749328 | 0,043441068 | +42,35 | -105,06 | ok | exact |
| 11 | 0,402276432 | 0,439061421 | 0,372699060 | 0,439318205 | 0,398882263 | 0,410447476 | 0,028625775 | +63,53 | -29,73 | ok | exact |
| 12 | 0,256824194 | 0,248789416 | 0,226138804 | 0,241264644 | 0,231476994 | 0,240898810 | 0,012476395 | +78,59 | +23,86 | ok | exact |
| 13 | 0,227157737 | 0,242574786 | 0,255651843 | 0,408760058 | 0,250547272 | 0,276938339 | 0,074474041 | +75,39 | +12,46 | ok | exact |
| 14 | 0,272907047 | 0,275371872 | 0,255589265 | 0,326193036 | 0,219914494 | 0,269995143 | 0,038442139 | +76,01 | +14,66 | ok | exact |
| 15 | 0,231604496 | 0,231753058 | 0,236890138 | 0,229150847 | 0,265613913 | 0,239002490 | 0,015140751 | +78,76 | +24,46 | ok | exact |
| 16 | 0,961762389 | 1,008839840 | 1,035401253 | 1,005094444 | 1,010723030 | 1,004364191 | 0,026642130 | +10,75 | -217,46 | ok | exact |
| 17 | 0,575910627 | 0,502418777 | 0,535190350 | 0,602037850 | 0,576132807 | 0,558338082 | 0,039363379 | +50,39 | -76,48 | ok | exact |
| 18 | 1,029819378 | 0,995974644 | 1,043988526 | 1,096922870 | 1,072781546 | 1,047897393 | 0,038925519 | +6,89 | -231,22 | ok | exact |
| 19 | 0,608813900 | 0,576420644 | 0,532650128 | 0,502391422 | 0,521111100 | 0,548277439 | 0,043429404 | +51,28 | -73,30 | ok | exact |
| 20 | 0,360257416 | 0,404890962 | 0,373236580 | 0,396028252 | 0,386873115 | 0,384257265 | 0,017808681 | +65,86 | -21,46 | ok | exact |
| 21 | 0,446783919 | 0,384083319 | 0,419648074 | 0,361990554 | 0,392223659 | 0,400945905 | 0,032896954 | +64,37 | -26,73 | ok | exact |
| 22 | 0,440556232 | 0,439575709 | 0,352222297 | 0,460298962 | 0,375461985 | 0,413623037 | 0,046914542 | +63,25 | -30,74 | ok | exact |
| 23 | 0,385512926 | 0,353366065 | 0,361559993 | 0,364665737 | 0,373964203 | 0,367813785 | 0,012337382 | +67,32 | -16,26 | ok | exact |
| 24 | 0,673226820 | 0,626559938 | 0,706069923 | 0,665774701 | 0,637506757 | 0,661827628 | 0,031377605 | +41,19 | -109,19 | ok | exact |
| 25 | 0,427404544 | 0,396520520 | 0,403785937 | 0,495032930 | 0,426392814 | 0,429827349 | 0,038913153 | +61,81 | -35,86 | ok | exact |
| 26 | 0,742568008 | 0,694226020 | 0,700079012 | 0,639486172 | 0,783367459 | 0,711945334 | 0,054184827 | +36,74 | -125,03 | ok | exact |
| 27 | 0,420967621 | 0,432082964 | 0,495628284 | 0,404389989 | 0,399039387 | 0,430421649 | 0,038750928 | +61,75 | -36,05 | ok | exact |
| 28 | 0,256824309 | 0,304758196 | 0,261808407 | 0,258568083 | 0,282779287 | 0,272947656 | 0,020611821 | +75,75 | +13,73 | ok | exact |
| 29 | 0,267473945 | 0,328693052 | 0,259990693 | 0,266638282 | 0,264440735 | 0,277447341 | 0,028793809 | +75,35 | +12,30 | ok | exact |
| 30 | 0,246663237 | 0,263256076 | 0,264882272 | 0,260864044 | 0,278581942 | 0,262849514 | 0,011376998 | +76,64 | +16,92 | ok | exact |
| 31 | 0,307909767 | 0,283290972 | 0,270341825 | 0,316467946 | 0,305052723 | 0,296612647 | 0,019109656 | +73,64 | +6,25 | ok | exact |
| -Am | 0,309645224 | 0,351239590 | 0,316844848 | 0,317169575 | 0,286970355 | 0,316373918 | 0,023055990 | +71,89 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +51,30 | -12,85 | +0,190475458 | 16 |
| 2. Правила грамматики | +1,99 | -6,91 | -0,004813899 | 16 |
| 3. Произведения | +63,03 | +31,09 | +0,345976998 | 16 |
| 4. Дельты | +42,99 | +19,36 | +0,200493914 | 16 |
| 5. Хранение и слияние | +10,75 | -24,10 | +0,000195388 | 16 |
