# Асинхронная подготовка длин строк булева произведения

Выполнено 14 декабря 2026 года · `research/cubool-product-rows` · [репозиторий](https://github.com/alken1t15/cfpq-gpu-research)

## Вопрос и гипотеза

Нужно ли CPU ждать заполнения массива длин строк нулями, если его следующие потребители работают на том же потоке CUDA? В [штатной версии fddcf44d](product-output.md) выделение и инициализация `products_per_row` происходили через `resize`. Изменён только способ постановки этого заполнения в очередь. Ожидается меньше вызовов cudaStreamSynchronize при неизменных числе ядер и объёме выделений. Критерии принятия — сокращение полного времени на каталоге, точное совпадение координат, повторная проверка регрессий и отсутствие роста пика выделений.

## Какие ожидания остались у базы

Проверены SHA256 всех 17 SQLite из [предыдущей серии](product-output-api.jsonl). [Запрос](cache-fill-timeline.py) находит вызовы cudaStreamSynchronize после заполнения Thrust и следующее ядро по порядку постановки на том же потоке CPU. [Классификатор](verify-merge-output.py) сохраняет [для каждой категории](product-rows-prior.jsonl) число ожиданий, их суммарное время и пересечение этих интервалов с соответствующим ядром заполнения. В журнале времена в наносекундах.

| Следующее ядро | Ожиданий | Внутри вызова, мс | Из них одновременно с заполнением, мс |
|---|---:|---:|---:|
| Ещё одно заполнение | 32 953 | 3 380,275 | 56,281 |
| Подсчёт коротких строк | 15 079 | 710,084 | 6,034 |
| Классификация строк | 11 675 | 1 075,181 | 29,618 |
| Перестановка строк для групп | 5 040 | 423,032 | 2,619 |
| Слияние непересекающихся отношений | 7 378 | 6 639,923 | 884,151 |
| Остальные | 15 616 | 1 593,252 | 79,458 |
| Сумма | 87 741 | 13 821,747 | 1 058,161 |

Три категории, связанные с подсчётом строк произведения, дают 31 794 ожидания и 2,208 с, из которых только 0,038 с перекрываются с самим ядром заполнения. Соседство вызовов не доказывает тождество буферов. Предыдущая работа GPU, затраты на профилирование и перенос части ожидания в следующий вызов мешают вывести выигрыш из длительности API. Поэтому эффект измеряем отдельными запусками обычных процессов. Слияние непересекающихся отношений оставлено для отдельного опыта.

## Одна правка и границы корректности

База 811a9e8, [бинарные файлы до изменения](product-rows-base.sha256). [Исходники кандидата b7aca67](../../src/cfra/cuBool/deps/nsparse-um/include/nsparse/detail/count_nz.h) и [контрольные суммы сборки](product-rows-candidate.sha256). Изменение не использует имена графов, тип грамматики или идентификаторы правил.

* Обе точки создания массива вызывают `zero_row_counts`. На Thrust 2.3.2 память выделяет уже проверенный [csr_output](../../src/cfra/cuBool/deps/nsparse-um/include/nsparse/detail/csr_output.h). Все индексы конструируются нулями через `thrust::uninitialized_fill_n` с политикой `thrust::cuda::par_nosync` на стандартном потоке. На других версиях остаётся обычная инициализация через resize. В установленных заголовках CUDA 12.4 это можно проследить от `system/cuda/detail/uninitialized_fill.h` через `parallel_for.h` до условной синхронизации в `par.h`. [SHA заголовков и результаты тестов](product-rows-coverage.json).
* При полном обходе классификация перезаписывает оценки для каждой строки. При компактном обходе и пакетной подготовке записи для отсутствующих строк могут вообще не выполняться. Нули нужны при вычислении исключающей префиксной суммы. Все эти нули и последняя ячейка сохранены. Случай пустого произведения при компактном обходе по-прежнему завершается до выделения массива.
* Классификация и подсчёт коротких строк выполняются на том же потоке CUDA. Если есть большие строки, перед их запуском в других потоках завершается синхронный проход перестановки `thrust::for_each`. Условная синхронизация устройства перед сканированием для таких строк сохранена. Перевод перестановки в асинхронный режим потребует отдельно проверить порядок между потоками. Границы дельт, чтение счётчиков, размеры групп и структура CSR сохранены.

## Методика и корректность

WSL2 Ubuntu, Core i7-11370H, 16 ГБ ОЗУ, RTX 3060 Laptop 6 ГиБ, драйвер 621.01, CUDA 12.4, sm_86, Release, GCC 13, nvcc с g++-11. [Происхождение данных и условия базы](product-output.md). FLPQ_Data 6.0.0, стартовый символ из Count, те же метки, нормализация грамматик, петли и изолированные вершины. В каждом журнале сверены SHA входов. Версии GPU используют один исполняемый файл `0d7fe92f`, режим `--algo incremental`, библиотека выбирается через LD_LIBRARY_PATH с проверкой ldd. LD_PRELOAD исключён.

[Проверка длин строк](check-product-output.cu) запущена с параметром `--rows`. Для непустого результата диагностический аллокатор проверяет тождество адреса выделения, адреса перед сканированием и адреса возвращённого массива. Все длины до сканирования, включая нули и последнюю ячейку, смещения и столбцы после сканирования сверены с независимым объединением множеств. Для пустого результата проверено различие между пустыми смещениями и отсутствующим массивом в компактной ветке. Использованы обычная память и шаблоны 55, A5 и FF в шестнадцатеричной записи, границы всех групп строк, повторы, пустые строки и смешанные группы. Прошли 456 обычных и 228 пакетно подготовленных умножений. На копии заголовков с принудительной запасной веткой прошли те же проверки. Это та же версия Thrust. Дополнительно повторены 140 проверок малого слияния. Диагностическое чтение перед сканированием выполнено отдельно от замеров. Compute Sanitizer не запускался из-за [прежней ошибки подключения к WDDM](merge-output.md).

[Малые тесты](product-rows-tests.json) на базе и кандидате дали одинаковые результаты. У каждой версии проверены 178 матричных случаев, 216 сканирований, 120 слияний, 1 604 признака фильтра на восьми замыканиях, 60 запусков CFRA, обработка ошибок, 21 проверка общего и 20 проверок смешанных правых операндов. У кандидата дополнительно прошли 2 048 межпоточных чтений и 152 проверки границ кэша.

[Точные координаты](product-rows-exact.jsonl) · [SHA диагностических файлов](product-rows-exact-builds.json). На 16 основных задачах и дополнительном gson у каждой версии проверены все 153 352 826 пар с эталонами results.mtx. SHA выгрузок совпали между версиями и с [предыдущей серией](product-output-exact.jsonl). Совпали число итераций и StoredPairs. [Диагностика](run-shared-right-diagnostics.py) с экспортом координат и с Nsight Systems выполняется в отдельных процессах.

[Парные замеры](compare-unified-catalog.py) выполняются последовательно под flock. На граф в каждом обходе две пары запусков без специального прогрева. Во второй паре порядок обратный. Начальная версия чередуется между графами. Обходы прямой, обратный и перемешанный. Дополнительный gson идёт последним и в основные суммы не включён. Частоты, режим питания и фон не фиксировались. Внешний монотонный таймер включает запуск процесса под GNU time, чтение файлов, инициализацию CUDA, вычисления, освобождение памяти и завершение. Подготовка входов исключена. Показания GNU time тех же процессов служат отдельной проверкой с шагом 0,01 с. Внутренний AnalysisTime заканчивается при пустой дельте до итогового подсчёта и разрушения матриц. Обычные копирования и синхронизации сохранены, принудительного ожидания в конце интервала не добавлено.

## Три полных обхода

[Прямой](product-rows-paired.jsonl) · [обратный](product-rows-control.jsonl) · [перемешанный](product-rows-confirm.jsonl) · [GNU time](product-rows-elapsed.jsonl). До и после обозначают две библиотеки в одной серии. В последней строке медиана вычисляется отдельно для каждой версии и графа по шести запускам. Суммы и проценты рассчитаны до округления.

| Обход | Анализ до, с | После, с | Δ | Процесс до, с | После, с | Δ |
|---|---:|---:|---:|---:|---:|---:|
| Прямой | 56,273 | 55,778 | −0,88% | 67,456 | 67,088 | −0,55% |
| Обратный | 57,339 | 55,785 | −2,71% | 68,939 | 67,365 | −2,28% |
| Перемешанный | 58,143 | 57,245 | −1,55% | 69,751 | 69,276 | −0,68% |
| Все три | 57,513 | 56,077 | −2,50% | 69,068 | 67,797 | −1,84% |

### Результаты по графам

| Граф | Пар запусков | Анализ до, с | После, с | Δ | Процесс до, с | После, с | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| atom | 6 | 0,186 | 0,183 | -1,92% | 0,722 | 0,720 | -0,21% |
| airflow | 6 | 0,253 | 0,268 | +5,83% | 0,896 | 0,946 | +5,64% |
| apache | 6 | 20,769 | 20,535 | -1,13% | 22,083 | 21,834 | -1,13% |
| luindex | 6 | 2,122 | 2,013 | -5,15% | 2,679 | 2,578 | -3,76% |
| unigraph_3 | 6 | 2,495 | 2,468 | -1,10% | 3,058 | 3,055 | -0,08% |
| xz | 6 | 2,066 | 1,974 | -4,44% | 2,628 | 2,554 | -2,81% |
| xz_field_sensitive_alias | 6 | 0,906 | 0,912 | +0,62% | 1,450 | 1,426 | -1,62% |
| arch | 6 | 5,434 | 5,300 | -2,47% | 7,401 | 7,348 | -0,72% |
| avrora | 6 | 3,131 | 3,027 | -3,33% | 3,732 | 3,658 | -1,97% |
| django | 6 | 0,241 | 0,243 | +0,81% | 0,796 | 0,822 | +3,26% |
| generations | 6 | 0,218 | 0,194 | -11,00% | 0,721 | 0,721 | ≈0,00% |
| jiaozi | 6 | 3,203 | 3,137 | -2,07% | 3,807 | 3,707 | -2,61% |
| jsonpath | 6 | 12,884 | 12,369 | -4,00% | 13,870 | 13,347 | -3,77% |
| leela | 6 | 2,552 | 2,487 | -2,56% | 3,131 | 3,006 | -3,99% |
| nab_field_sensitive_alias | 6 | 0,813 | 0,739 | -9,06% | 1,324 | 1,275 | -3,71% |
| unigraph_1 | 6 | 0,238 | 0,229 | -3,91% | 0,773 | 0,799 | +3,42% |
| gson | 6 | 2,318 | 2,213 | -4,54% | 2,878 | 2,779 | -3,42% |
| Сумма без gson | | 57,513 | 56,077 | -2,50% | 69,068 | 67,797 | -1,84% |

В 59 из 96 основных пар кандидат завершился раньше. По неокруглённым медианам полное время сократилось на 13 графах. На девяти выигрыш превысил 1%, на четырёх выигрыш менее 1% и мало говорит об эффекте на отдельной задаче. На трёх графах время выросло. Если исключить jsonpath с крупнейшим вкладом, на остальных 15 задачах получаем 55,199 → 54,450 с (−1,36%), анализ 44,630 → 43,708 с (−2,06%).

Когда первой запускалась база, полное время составило 69,119 → 67,912 с (−1,75%). При обратном порядке 69,169 → 67,880 с (−1,86%). Дополнительная проверка внешнего таймера по GNU time дала 67,690 → 66,410 с (−1,89%). Разброс между обходами сопоставим с измеренным эффектом. Значения из предыдущего отчёта в сравнение не входят.

## Повторные проверки

[После второго обхода](product-rows-extra.jsonl) · [после третьего](product-rows-recheck.jsonl). Критерий прежний. После двух пар повторяются задачи с ростом медианы анализа или полного времени минимум на 5% и одновременно минимум на 0,05 с. В первом обходе таких задач не было. Для дополнительной проверки взято объединение этих списков и графов с таким ростом по всем шести парам. Проведены ещё два обхода этого подмножества в [прямом](product-rows-review1.jsonl) и [обратном](product-rows-review2.jsonl) порядке. Повторы не входят в главную оценку, так как отбор зависит от знака измеренного изменения.

| Граф | Пар запусков | Анализ до, с | После, с | Δ | Процесс до, с | После, с | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| airflow | 12 | 0,303 | 0,312 | +3,05% | 0,948 | 1,047 | +10,45% |
| xz_field_sensitive_alias | 12 | 0,925 | 1,006 | +8,79% | 1,474 | 1,601 | +8,62% |
| arch | 12 | 5,455 | 5,468 | +0,24% | 7,475 | 7,450 | -0,33% |
| django | 12 | 0,242 | 0,243 | +0,55% | 0,796 | 0,821 | +3,20% |
| jiaozi | 12 | 3,203 | 2,970 | -7,29% | 3,806 | 3,560 | -6,48% |
| unigraph_1 | 12 | 0,231 | 0,217 | -5,83% | 0,771 | 0,772 | +0,06% |

У airflow и xz_field_sensitive_alias разность медиан полного времени после 12 пар оставалась более 5% и 0,05 с. Разность двух медиан может сильно отличаться от медианы разностей внутри пары. На airflow типичная разность внутри пары составила +0,0476 с, на xz_field_sensitive_alias +0,0492 с. Воспроизведение проверено в [отдельном блоке](product-rows-stability.jsonl) фиксированной длины. Выполнены шесть обходов по две пары с чередованием графов и порядка версий. Строки с 12 парами ниже относятся только к этому блоку, с 24 парами — ко всем запускам соответствующего графа.

| Граф | Пар запусков | Анализ до, с | После, с | Δ | Процесс до, с | После, с | Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| airflow | 12 | 0,290 | 0,283 | -2,56% | 0,970 | 0,998 | +2,79% |
| xz_field_sensitive_alias | 12 | 0,907 | 0,906 | -0,17% | 1,424 | 1,423 | -0,06% |
| airflow | 24 | 0,290 | 0,293 | +1,00% | 0,970 | 0,998 | +2,79% |
| xz_field_sensitive_alias | 24 | 0,915 | 0,910 | -0,47% | 1,426 | 1,428 | +0,14% |

Крупное замедление на этих двух графах в дополнительном блоке не воспроизвелось. По 24 парам осталось +0,027 с на airflow и +0,002 с на xz_field_sensitive_alias по неокруглённым данным. На django по 12 парам осталось +3,20%. Для этих коротких задач ускорение не установлено.

## Что изменилось в профиле

[Шесть графов](product-rows-profile.jsonl) · [ещё одиннадцать](product-rows-extended.jsonl) · [числа вызовов и SHA трасс](product-rows-api.jsonl) · [обработка памяти](profile-row-cache.py). Одна отдельная трасса каждой версии на задачу. D2H обозначает число передач на CPU. В столбцах с одним числом значения совпали у обеих версий. Пик рассчитан по сумме живых выделений cudaMalloc с проверкой адресов, освобождений и нулевого остатка. Расход памяти драйвером и сторонними процессами в эту величину не входит.

| Граф | Убрано ожиданий | Заполнения | Ядра | Ожидания потока | cudaMalloc | D2H | Пик, байт |
|---|---:|---:|---:|---:|---:|---:|---:|
| avrora | 2115 | 11805 | 30509 | 31930 → 29815 | 19989 | 5289 | 622122968 |
| jiaozi | 4134 | 9172 | 42387 | 23752 → 19618 | 12948 | 8036 | 521198796 |
| jsonpath | 13020 | 22479 | 129922 | 60012 → 46992 | 44270 | 22719 | 3818282112 |
| gson | 1621 | 8166 | 26796 | 21021 → 19400 | 11959 | 4519 | 174999699 |
| unigraph_3 | 49 | 252 | 1138 | 603 → 554 | 316 | 148 | 3364894959 |
| apache | 575 | 2479 | 10633 | 5026 → 4451 | 3776 | 1672 | 5209003140 |
| atom | 7 | 16 | 72 | 57 → 50 | 28 | 17 | 27656 |
| airflow | 30 | 103 | 462 | 278 → 248 | 156 | 74 | 98504544 |
| luindex | 2002 | 8361 | 26257 | 21979 → 19977 | 13474 | 4965 | 259869088 |
| xz | 2724 | 7819 | 29996 | 18712 → 15988 | 9883 | 6851 | 204758828 |
| xz_field_sensitive_alias | 829 | 2928 | 14271 | 7400 → 6571 | 2387 | 2532 | 3604460 |
| arch | 456 | 1888 | 6666 | 4366 → 3910 | 3601 | 1354 | 681229056 |
| django | 36 | 119 | 520 | 315 → 279 | 121 | 85 | 17570744 |
| generations | 4 | 9 | 40 | 33 → 29 | 20 | 10 | 14320 |
| leela | 3185 | 9354 | 36495 | 21485 → 18300 | 11748 | 8064 | 325477600 |
| nab_field_sensitive_alias | 912 | 2687 | 12890 | 6877 → 5965 | 2448 | 2466 | 4811820 |
| unigraph_1 | 32 | 104 | 426 | 284 → 252 | 130 | 80 | 6035296 |

На 17 задачах число cudaStreamSynchronize уменьшилось с 224 130 до 192 399 (−31 731, или −14,16%). В обоих профилях выполнено 87 741 заполнение Thrust, всего 369 480 запусков ядер, 7 198 cudaDeviceSynchronize, 41 128 cudaEventRecord, по 137 254 cudaMalloc и cudaFree, 68 881 передача на CPU. Максимальный пик 5 209 003 140 байт на apache (4,85 ГиБ). Ни один из этих показателей не изменился ни на одном графе.

Заранее выделенные категории дали оценку 31 794. Из очереди вызовов CPU исчезли все 15 079 ожиданий перед подсчётом коротких строк и 11 675 перед классификацией. Из 5 040 ожиданий перед перестановкой исчезло 4 977, осталось 63. Число ожиданий в остальных категориях совпало. После заполнения теперь осталось 56 010 ожиданий. Это согласуется с сохранением нулей и снятием единственной преграды перед следующим запуском. Сокращение числа ожиданий не определяет экономию времени, так как CPU может ждать завершения той же работы в более позднем вызове.

## Изолированное умножение

[Скрипт](bench-merge-output.py) · [сырые результаты](product-rows-micro.jsonl). Шесть пар с чередованием порядка. В каждом процессе на случай выполнено 16 прогревочных и 256 измеряемых вызовов. Перед серией и в конце выполнен cudaDeviceSynchronize. Приведены медианы времени одного вызова. Полное совпадение означает две одинаковые строки правого операнда, образующие дубликаты в одной строке произведения. Координаты проверены отдельно.

| Строк | Длина строки B | Совпадение строк | До, мкс | После, мкс | Δ |
|---:|---:|---|---:|---:|---:|
| 4096 | 0 | нет | 59,710 | 83,111 | +39,19% |
| 129 | 32 | нет | 173,049 | 137,268 | -20,68% |
| 131073 | 16 | полное | 227,628 | 161,915 | -28,87% |
| 4096 | 129 | полное | 310,388 | 249,568 | -19,59% |
| 4096 | 4097 | нет | 707,760 | 814,138 | +15,03% |
| 4096 | 5000 | полное | 1018,358 | 772,134 | -24,18% |

Четыре непустых случая ускорились, один с длиной строки 4 097 замедлился. Пустое произведение завершается на компактном пути до изменённого участка. В этом контрольном случае рост времени составил 39,19%. Разброс заметен даже на неизменённом пути. Оценка для каталога опирается на запуски CFRA, а изолированные результаты показывают границы применимости вывода.

## Установка

Результат принят для общей сборки. Во всех трёх обходах уменьшилась сумма полного времени. Точные ответы сохранены, ожиданий стало меньше, пик не вырос. Остаточные замедления коротких задач указаны выше. [Скрипт установки](install-merge-output.sh) проверил флаги, линковку, загрузку через ldd и совпадение исходников CFRA с b7aca67. Контрольная компиляция штатной библиотеки дала bc3b76f8, после замены временных имён tmpxft в копиях обеих библиотек их содержимое совпало. Штатная библиотека заменена на измеренную копию 9668cffd. Повторный запуск CMake оставил оба файла идентичными ожидаемым.

[SHA256 действующей сборки](product-rows-installed.sha256) · [тесты после установки](product-rows-tests.json). Пройдены те же малые проверки, проверки границ и порядка между потоками. Запуск без подмены путей к библиотекам вернул одну пару на name_projection_nested. Предыдущий комплект сохранён локально в build/gpu-rows-base. Тег контрольной точки не менялся.

## Отдельная серия FastMatrix и CFRA

[Замеры](fastmatrix-product-rows-paired.jsonl) · [сборки и настройки](fastmatrix-product-rows-builds.json) · [координаты](fastmatrix-product-rows-exact.jsonl) · [проверяющие программы](fastmatrix-product-rows-exact-builds.json).

FastMatrix `CFL_adv -t -efbl` и штатная CFRA `--algo incremental` решают одни и те же задачи. По одному прогреву и две пары свежих процессов, во второй паре порядок обратный. Полное время включает запуск и завершение, подготовка входов исключена. Тайм-аут 300 с, лимит адресного пространства CPU 6 400 МиБ. Для apache FastMatrix в этой серии не запускался из-за [прежнего исчерпания лимита](fastmatrix-night-apache.json). Дополнительный gson не входит в сумму. В столбце CPU/GPU значения больше единицы означают выигрыш GPU.

| Граф | Пар ответа | CPU, с | GPU, с | CPU/GPU | Медиана отношений по парам | Координаты CPU |
|---|---:|---:|---:|---:|---:|---|
| atom | 6 | 0,006 | 0,467 | 0,012 | 0,012 | совпали |
| airflow | 91350 | 0,612 | 0,634 | 0,965 | 0,949 | совпали |
| luindex | 9677 | 0,274 | 1,947 | 0,141 | 0,141 | совпали |
| unigraph_3 | 52471840 | 31,277 | 2,549 | 12,268 | 12,282 | совпали |
| xz | 358834 | 0,172 | 1,961 | 0,088 | 0,088 | совпали |
| xz_field_sensitive_alias | 205164 | 0,146 | 0,964 | 0,151 | 0,152 | совпали |
| arch | 5339563 | 10,991 | 5,719 | 1,922 | 1,924 | совпали |
| avrora | 21532 | 0,523 | 2,384 | 0,220 | 0,220 | совпали |
| django | 615946 | 0,115 | 0,509 | 0,226 | 0,226 | совпали |
| generations | 12 | 0,006 | 0,451 | 0,013 | 0,013 | совпали |
| jiaozi | 14435 | 2,613 | 2,245 | 1,164 | 1,164 | совпали |
| jsonpath | 59764 | 14,366 | 9,805 | 1,465 | 1,464 | совпали |
| leela | 662466 | 0,318 | 2,087 | 0,152 | 0,152 | совпали |
| nab_field_sensitive_alias | 262566 | 0,135 | 0,892 | 0,152 | 0,152 | совпали |
| unigraph_1 | 376578 | 0,040 | 0,561 | 0,070 | 0,070 | совпали |
| gson | 56325 | 5,282 | 2,067 | 2,555 | 2,554 | совпали |
| Сумма (15, без gson) | | 61,594 | 33,176 | 1,857 | | GPU быстрее на 4 |

В этой серии GPU потратил на 46,14% меньше полного времени по сумме медиан. Он выиграл на четырёх графах из 15 — unigraph_3, arch, jiaozi и jsonpath. На остальных 11 быстрее CPU. На unigraph_3 экономия составила 28,728 с, тогда как на всём наборе из 15 задач она равна 28,418 с. Если исключить unigraph_3, суммы медиан составят 30,316 с у CPU и 30,627 с у GPU. На этих 14 задачах GPU затратил на 1,02% больше времени. Такой небольшой разрыв по двум парам не позволяет утверждать устойчивое преимущество одной из реализаций.

Все 60 546 058 координат пар FastMatrix совпали с GPU и FLPQ_Data на всех 15 сопоставимых задачах и на дополнительном gson. Сравнение CPU с GPU проведено после установки и включает прогрев отдельным процессом. Для оценки самой правки использовано только сравнение двух GPU-библиотек выше. Разница между результатами отдельных серий не является оценкой ускорения.

## Вывод и следующий эксперимент

Принята одна правка в механизме обнуления. На этом оборудовании она сократила число ожиданий на 14,16% и полное время каталога на 1,84%. Сокращение вызовов воспроизводится в профилях всех 17 задач. Ускорение на каждом графе не подтверждено. Воспроизводимость на других версиях Thrust, других устройствах, в условиях фиксированных частот и с Compute Sanitizer не проверялась.

Для следующего опыта [разбор последовательности запусков](profile-disjoint-output.py) по [17 сохранённым трассам новой библиотеки](product-rows-disjoint.jsonl) показал 7 378 вызовов SpDisjointMergeFunctor на 15 задачах. Перед каждым на том же потоке CPU стоят два ядра заполнения в том же потоке CUDA, каждое с немедленным cudaStreamSynchronize. Всего это 14 756 ожиданий. Первые заняли 0,814 с, вторые 6,832 с. Перекрытие с самими ядрами составило 0,020 и 0,906 с соответственно. На apache приходится 5,559 с вторых ожиданий. Сумма времени API в профиле не даёт прогноза ускорения.

[Специальное слияние](../../src/cfra/cuBool/cubool/sources/cuda/kernels/spmerge.cuh#L39) сначала создаёт векторы смещений и столбцов, затем записывает все смещения, включая конечное, и помещает каждый столбец на позицию, равную сумме его рангов в двух строках. Для двух отсортированных непересекающихся множеств эти позиции попарно различны и покрывают всю объединённую строку. [CFRA](../../src/cfra/src/incremental_algo/incremental_algo.cpp#L724) передаёт этот признак после первой итерации, когда дельта получена вычитанием уже известных пар. [cuBool](../../src/cfra/cuBool/cubool/sources/cuda/cuda_matrix_ewiseadd.cu#L59) отдельно обрабатывает пустые операнды и проверяет переполнение суммы. Гипотеза — исключить предварительные заполнения только в этом пути, проверив полное покрытие массивов и корректность времени жизни элементов. В этой версии слияние не менялось, эффект не измерен.

## Воспроизведение

Для проверки уже записанных результатов достаточно проверяющих скриптов в конце. Повторный запуск полного опыта требует прежних бинарных файлов, FLPQ_Data, CUDA 12.4 с Thrust 2.3.2, Nsight Systems, сборки FastMatrix и локальных утилит диагностики. Команды для WSL Ubuntu выполнялись из корня проекта в разные моменты. Для новой серии нужны свободные пути. Каталоги с сохранённой базой и результатами не перезаписывать.

Сначала на 811a9e8 проверены SHA, сделана копия и пройдены тесты.

```bash
e=experiments/2026-12-11-cfra-architecture
d=data/flpq-all/architecture-2026-12-11
out=data/flpq-all/architecture-2026-12-11/product-rows
base=build/gpu-rows-base
trial=build/gpu-rows-trial
export PATH=/usr/local/cuda-12.4/bin:$PATH
(
set -euo pipefail
installed=src/cfra/build-gpu-cuda124
lib=cuBool/cubool/libcubool.so
test ! -e "$out" && test ! -e "$base" && test ! -e "$trial" || exit 1
sha256sum -c "$e/product-output-installed.sha256"
mkdir -p "$out/base-src" "$base/cuBool/cubool"
git rev-parse HEAD > "$out/base-source.txt"
ns=src/cfra/cuBool/deps/nsparse-um/include/nsparse
sha256sum "$ns"/{spgemm.h,detail/count_nz.h,detail/csr_output.h} > "$out/headers.sha256"
git archive HEAD src/cfra/src src/cfra/cuBool/cubool/include | tar -xf - -C "$out/base-src"
cp "$installed/cfra" "$base/cfra"
cp "$installed/$lib" "$base/$lib"
sha256sum "$base/cfra" "$base/$lib" | tee "$out/base.sha256"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
{
python3 "$e/check-small-merge.py" "$base/$lib" > "$out/base-merge.json"
python3 "$e/check-row-scan.py" "$base/$lib" > "$out/base-scan.json"
python3 "$e/check-witnesses.py" "$installed" > "$out/base-witness.json"
python3 "$e/check-status-codes.py" "$base/$lib"
python3 "$e/check-shared-right.py" "$base/$lib" --mixed
python3 scripts/check-gpu-mxm-boundaries.py "$base/$lib" "$out/base-mxm.json" > "$out/base-mxm.log"
python3 scripts/check-edge-cases.py --gpu-build "$installed" --out "$out/base-edge" > "$out/base-edge.log"
echo "baseline checks complete"
} > "$out/basecheck.log" 2>&1
tail -3 "$out/basecheck.log"
)
```

На b7aca67 собрана библиотека и отдельно проверены обе ветки инициализации.

```bash
set -euo pipefail
lib=cuBool/cubool/libcubool.so
CFRA_BUILD_DIR="$PWD/$trial" bash scripts/build-wsl-gpu.sh > "$out/build.log" 2>&1
sha256sum "$trial/cfra" "$trial/$lib" | tee "$out/candidate.sha256"
flags=(-ccbin /usr/bin/g++-11 -std=c++14 -O3 -arch=sm_86 --expt-relaxed-constexpr --expt-extended-lambda)
inc=src/cfra/cuBool/deps/nsparse-um/include
nvcc "${flags[@]}" -I"$inc" "$e/check-product-output.cu" -o "$out/check-product-output" > "$out/coverage-build.log" 2>&1 || { head -45 "$out/coverage-build.log"; exit 1; }
flock data/flpq-all/overnight-count-host-bins.lock "$out/check-product-output" --rows | tee "$out/coverage.log"
mkdir -p "$out/fallback"
cp -r "$inc/nsparse" "$out/fallback/"
sed -i 's/^#if THRUST_VERSION == 200302/#if 0/' "$out/fallback/nsparse/detail/"{csr_output,count_nz}.h
nvcc "${flags[@]}" -I"$out/fallback" "$e/check-product-output.cu" -o "$out/check-fallback" > "$out/fallback-build.log" 2>&1
flock data/flpq-all/overnight-count-host-bins.lock "$out/check-fallback" --rows | tee "$out/fallback.log"
cmp "$out/coverage.log" "$out/fallback.log"
nvcc "${flags[@]}" -I"$inc" "$e/check-merge-output.cu" -o "$out/check-merge-output" > "$out/coverage-merge-build.log" 2>&1
flock data/flpq-all/overnight-count-host-bins.lock "$out/check-merge-output" | tee "$out/coverage-merge.log"
```

Парные прогоны, отдельное профилирование и микротест. Для анализа и установки использованы скрипты этой публикации.

```bash
git rev-parse HEAD > "$out/trial-source.txt"
export ROW_CACHE_OUT="$out" ROW_CACHE_BASE="$base" ROW_CACHE_TRIAL="$trial" ROW_CACHE_SHA="$e/product-output-installed.sha256" ROW_CACHE_SAME_EXE=1
(
trap 'rc=$?; echo "$rc" > "$out/full.exit"; if ((rc)); then tail -20 "$out/full.log"; fi' EXIT
bash "$e/run-row-cache.sh" tests exact paired repeat control extra confirm recheck profile extended > "$out/full.log" 2>&1
(
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$e/product-output-installed.sha256" "$out/base.sha256" "$out/candidate.sha256"
test "$(wc -l < "$out/confirm/results.jsonl")" = 34
python3 - "$e" "$out" > "$out/selection.txt" <<'PY'
import json,sys,runpy
from pathlib import Path
m=runpy.run_path(sys.argv[1]+'/verify-row-cache.py')
all_rows=[]
chosen=set()
for k in m['PASSES']:
    rows=[json.loads(line) for line in (Path(sys.argv[2])/k/'results.jsonl').read_text().splitlines()]
    chosen.update(m['affected'](rows))
    all_rows.extend(rows)
chosen.update(m['affected'](all_rows))
graphs=[g for g in m['group'](all_rows) if g in chosen]
print('review1', *graphs)
print('review2', *graphs[::-1])
PY
cat "$out/selection.txt"
while read -r stage graphs; do
    if [[ -z "$graphs" ]]; then continue; fi
    python3 -u "$e/compare-unified-catalog.py" --baseline "$base/cfra" --candidate "$base/cfra" --candidate-library-dir "$trial/cuBool/cubool" --graphs $graphs --out "$out/$stage" > "$out/$stage.log"
    sha256sum -c "$out/base.sha256" "$out/candidate.sha256"
done < "$out/selection.txt"
)
flock data/flpq-all/overnight-count-host-bins.lock python3 "$e/bench-merge-output.py" --product "$base/$lib" "$trial/$lib" > "$out/micro.jsonl"
)
```

Для двух задач, превысивших оба порога после 12 пар, выполнен дополнительный блок из шести обходов. Манифест каждой серии побайтово совпал с [основным](product-rows-paired-builds.json). Сырые строки склеены в порядке запусков в product-rows-stability.jsonl.

```bash
(
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$e/product-output-installed.sha256" "$out/base.sha256" "$out/candidate.sha256"
for n in 1 2 3 4 5 6; do
    graphs="airflow xz_field_sensitive_alias"
    if ((n % 2 == 0)); then graphs="xz_field_sensitive_alias airflow"; fi
    python3 -u "$e/compare-unified-catalog.py" --baseline "$base/cfra" --candidate "$base/cfra" --candidate-library-dir "$trial/cuBool/cubool" --graphs $graphs --out "$out/stability$n" > "$out/stability$n.log"
    cmp "$out/paired/manifest.json" "$out/stability$n/manifest.json"
    test "$(wc -l < "$out/stability$n/results.jsonl")" = 4
done
cat "$out"/stability{1..6}/results.jsonl > "$out/stability.jsonl"
sha256sum -c "$e/product-output-installed.sha256" "$out/base.sha256" "$out/candidate.sha256"
)
```

В каталог протокола под префиксом product-rows- скопированы base.sha256, candidate.sha256, micro.jsonl, а для каждого этапа results.jsonl и manifest.json с именами ЭТАП.jsonl и ЭТАП-builds.json. В coverage.json собраны тексты журналов проверок, SHA исходников и заголовков. Файлы SQLite и бинарные файлы оставлены локально. Первая команда анализа прежней трассы выполнена ещё до изменения кода.

```powershell
$e='experiments/2026-12-11-cfra-architecture'
$d='data/flpq-all/architecture-2026-12-11'
$p="$d/product-rows"
python -X utf8 "$e/verify-merge-output.py" --rows --prior "$d/product-output" > "$e/product-rows-prior.jsonl"
python -X utf8 "$e/verify-row-cache.py" --extract "$p" > "$e/product-rows-elapsed.jsonl"
python -X utf8 "$e/verify-row-cache.py" --collect "$p" > "$e/product-rows-tests.json"
python -X utf8 "$e/verify-merge-output.py" --rows --extract "$p" > "$e/product-rows-api.jsonl"
python -X utf8 "$e/verify-merge-output.py" --rows --before-install
```

Установка принятой версии в WSL и сравнение с FastMatrix.

```bash
set -euo pipefail
installed=src/cfra/build-gpu-cuda124
bash "$e/install-merge-output.sh" --rows > "$out/finalize.log" 2>&1 || { tail -22 "$out/finalize.log"; exit 1; }
sha256sum -c "$out/installed.sha256"
env -u LD_LIBRARY_PATH -u LD_PRELOAD ldd "$installed/cfra" | grep libcubool
ulimit -c 0
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
cpuout=$d/fastmatrix-product-rows
tools="$PWD/build/fastmatrix-diagnostics"
cfg=/root/cfpq-homka/CFG_bench
lib=/root/cfpq-homka/local/lib
test ! -e "$cpuout" && test ! -e "$cpuout-exact" || exit 1
sha256sum -c "$out/installed.sha256"
python3 -u "$e/pair-fastmatrix.py" --cfg "$cfg" --lib "$lib" --gpu src/cfra/build-gpu-cuda124 --out "$cpuout" --repeats 2 --timeout 300 --cpu-as-mib 6400 --graphs atom airflow luindex unigraph_3 xz xz_field_sensitive_alias arch avrora django generations jiaozi jsonpath leela nab_field_sensitive_alias unigraph_1 gson > "$out/cpu.log" 2>&1 || { tail -12 "$out/cpu.log"; exit 1; }
sha256sum -c "$out/installed.sha256"
python3 -u "$e/check-fastmatrix-exports.py" --timings "$cpuout" --extractor "$tools/pairs_extractor" --checker "$tools/check-large-reference" --lib "$lib" --out "$cpuout-exact" --candidate-tag product-rows > "$out/cpu-exact.log" 2>&1 || { tail -12 "$out/cpu-exact.log"; exit 1; }
sha256sum -c "$out/installed.sha256"
wc -l "$cpuout/results.jsonl" "$cpuout-exact/results.jsonl"
```

После переноса installed.sha256, обоих результатов FastMatrix и их манифестов выполнены сбор проверок штатной сборки и проверка итогов. Для двух заключительных проверок достаточно файлов репозитория.

```powershell
python -X utf8 "$e/verify-row-cache.py" --collect "$p" --installed > "$e/product-rows-tests.json"
python -X utf8 "$e/profile-disjoint-output.py" "$p" > "$e/product-rows-disjoint.jsonl"
python -X utf8 "$e/verify-merge-output.py" --rows
python -X utf8 "$e/summarize-fastmatrix.py" "$e/fastmatrix-product-rows"
```
