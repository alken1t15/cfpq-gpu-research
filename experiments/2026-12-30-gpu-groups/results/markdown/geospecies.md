# geospecies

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

`nested_parentheses_broaderTransitive.cnf` · Эталонных пар 226669749. SD обозначает выборочное стандартное отклонение. Для ошибочных серий среднее не вычисляется.

| № | 1, с | 2, с | 3, с | 4, с | 5, с | Среднее, с | SD, с | Экономия к 0, % | К -Am, % | Статус | Пары |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0,557864695 | 0,553740826 | 0,550968206 | 0,539131620 | 0,542661210 | 0,548873311 | 0,007784873 | +0,00 | -5,75 | ok | exact |
| 1 | 0,543476833 | 0,551770786 | 0,544498945 | 0,545770481 | 0,533217783 | 0,543746966 | 0,006707802 | +0,93 | -4,76 | ok | exact |
| 2 | 0,565083676 | 0,532043605 | 0,561391747 | 0,563851452 | 0,561205756 | 0,556715247 | 0,013889567 | -1,43 | -7,26 | ok | exact |
| 3 | 0,533719462 | 0,584048322 | 0,553968204 | 0,561016244 | 0,526265638 | 0,551803574 | 0,022959225 | -0,53 | -6,31 | ok | exact |
| 4 | 0,550355761 | 0,542430661 | 0,529674319 | 0,558190486 | 0,504803363 | 0,537090918 | 0,020899479 | +2,15 | -3,48 | ok | exact |
| 5 | 0,562691946 | 0,556884529 | 0,556287636 | 0,556920096 | 0,542811421 | 0,555119126 | 0,007357866 | -1,14 | -6,95 | ok | exact |
| 6 | 0,539126998 | 0,568841829 | 0,564797430 | 0,534354782 | 0,543698426 | 0,550163893 | 0,015624892 | -0,24 | -6,00 | ok | exact |
| 7 | 0,562028628 | 0,557272282 | 0,555980838 | 0,529560152 | 0,522322954 | 0,545432971 | 0,018116718 | +0,63 | -5,09 | ok | exact |
| 8 | 0,515171336 | 0,523256095 | 0,483117006 | 0,524382519 | 0,530250519 | 0,515235495 | 0,018742001 | +6,13 | +0,73 | ok | exact |
| 9 | 0,521551491 | 0,505007134 | 0,523061438 | 0,505757654 | 0,496055520 | 0,510286647 | 0,011629725 | +7,03 | +1,69 | ok | exact |
| 10 | 0,507103924 | 0,529605933 | 0,536926903 | 0,493847838 | 0,550613194 | 0,523619558 | 0,022916697 | +4,60 | -0,88 | ok | exact |
| 11 | 0,519171152 | 0,526091094 | 0,512201107 | 0,530894242 | 0,492893930 | 0,516250305 | 0,014847000 | +5,94 | +0,54 | ok | exact |
| 12 | 0,529279103 | 0,512778961 | 0,515992665 | 0,505613201 | 0,510587392 | 0,514850264 | 0,008906208 | +6,20 | +0,81 | ok | exact |
| 13 | 0,520478532 | 0,535294017 | 0,528023238 | 0,483687304 | 0,513333484 | 0,516163315 | 0,019924620 | +5,96 | +0,55 | ok | exact |
| 14 | 0,529495248 | 0,513685876 | 0,508477572 | 0,485604997 | 0,523513413 | 0,512155421 | 0,016959271 | +6,69 | +1,33 | ok | exact |
| 15 | 0,498949607 | 0,525687272 | 0,513170080 | 0,498851325 | 0,502703828 | 0,507872422 | 0,011544969 | +7,47 | +2,15 | ok | exact |
| 16 | 0,539671790 | 0,524418511 | 0,552887800 | 0,534845309 | 0,557666883 | 0,541898059 | 0,013506132 | +1,27 | -4,40 | ok | exact |
| 17 | 0,546309199 | 0,560043954 | 0,561651095 | 0,545665820 | 0,548840156 | 0,552502045 | 0,007731110 | -0,66 | -6,45 | ok | exact |
| 18 | 0,552809597 | 0,556014456 | 0,518209719 | 0,563983375 | 0,561884093 | 0,550580248 | 0,018639826 | -0,31 | -6,08 | ok | exact |
| 19 | 0,529129590 | 0,552365309 | 0,550866996 | 0,529918474 | 0,520247661 | 0,536505606 | 0,014316917 | +2,25 | -3,37 | ok | exact |
| 20 | 0,550313049 | 0,559393033 | 0,530623520 | 0,559358802 | 0,560877770 | 0,552113235 | 0,012721628 | -0,59 | -6,37 | ok | exact |
| 21 | 0,531573668 | 0,547241661 | 0,551560278 | 0,532702754 | 0,561523600 | 0,544920392 | 0,012772516 | +0,72 | -4,99 | ok | exact |
| 22 | 0,551689463 | 0,553649167 | 0,538626182 | 0,556561631 | 0,548575313 | 0,549820351 | 0,006900323 | -0,17 | -5,93 | ok | exact |
| 23 | 0,562214067 | 0,516380142 | 0,531852635 | 0,544618947 | 0,565634276 | 0,544140013 | 0,020679061 | +0,86 | -4,84 | ok | exact |
| 24 | 0,531919517 | 0,512008264 | 0,531433317 | 0,526880178 | 0,501886123 | 0,520825480 | 0,013310764 | +5,11 | -0,34 | ok | exact |
| 25 | 0,522553597 | 0,520488169 | 0,528599931 | 0,528210045 | 0,536604232 | 0,527291195 | 0,006285215 | +3,93 | -1,59 | ok | exact |
| 26 | 0,500107679 | 0,517928677 | 0,493009142 | 0,523752863 | 0,508615492 | 0,508682771 | 0,012567755 | +7,32 | +1,99 | ok | exact |
| 27 | 0,499975963 | 0,500238882 | 0,523635798 | 0,489807249 | 0,511778495 | 0,505087277 | 0,012960823 | +7,98 | +2,69 | ok | exact |
| 28 | 0,511876275 | 0,528086070 | 0,519170878 | 0,505986506 | 0,528006906 | 0,518625327 | 0,009786557 | +5,51 | +0,08 | ok | exact |
| 29 | 0,509990800 | 0,505595275 | 0,516658783 | 0,501736828 | 0,505956245 | 0,507987586 | 0,005659594 | +7,45 | +2,13 | ok | exact |
| 30 | 0,490913019 | 0,479354485 | 0,516910060 | 0,547269933 | 0,531297339 | 0,513148967 | 0,028036824 | +6,51 | +1,13 | ok | exact |
| 31 | 0,516775800 | 0,519518888 | 0,521063353 | 0,525419731 | 0,517364397 | 0,520028434 | 0,003466753 | +5,26 | -0,19 | ok | exact |
| -Am | 0,515382679 | 0,523437019 | 0,518285810 | 0,515141329 | 0,522928069 | 0,519034981 | 0,003987329 | +5,44 | +0,00 | ok | exact |

### Вклад групп

| Группа | Отдельно, % | В полном наборе, % | Средняя экономия, с | Пар из 16 |
|---|---:|---:|---:|---:|
| 1. Пропуск операций | +0,93 | -1,34 | +0,001828792 | 16 |
| 2. Правила грамматики | -1,43 | -2,37 | +0,000970144 | 16 |
| 3. Произведения | +2,15 | -2,96 | +0,001266947 | 16 |
| 4. Дельты | +6,13 | +4,43 | +0,032707218 | 16 |
| 5. Хранение и слияние | +1,27 | -2,39 | +0,000701403 | 16 |
