# Команды onec-ops

Справочник всех команд. Правила безопасности и выбор команды — в
[SKILL.md](../SKILL.md); сценарии — в [workflows.md](workflows.md);
ошибки — в [troubleshooting.md](troubleshooting.md).

## Оглавление

- [Общие параметры](#общие-параметры) · [Коды возврата и вывод](#коды-возврата-и-вывод) · [Пользователь ИБ](#пользователь-иб)
- ИБ: [create-ib](#create-ib) · [dump-dt](#dump-dt) · [restore-dt](#restore-dt)
- Конфигурация: [dump-config](#dump-config) · [load-config](#load-config) · [dump-cf](#dump-cf) · [load-cf](#load-cf) · [update-db](#update-db)
- Проверка: [check-modules](#check-modules) · [check-config](#check-config)
- Расширения: [list-extensions](#list-extensions) · [check-extension](#check-extension) · [delete-extension](#delete-extension)
- Обработки и отчёты: [run-epf](#run-epf) · [dump-epf](#dump-epf) · [load-epf](#load-epf)
- Хранилище: [repo-create](#repo-create) · [repo-bind](#repo-bind) · [repo-update](#repo-update) · [repo-add-user](#repo-add-user) · [repo-unbind](#repo-unbind) · [repo-delete](#repo-delete)
- GUI: [open-designer](#open-designer) · [open-enterprise](#open-enterprise)
- Навык: [install-skill](#install-skill)

## Общие параметры

Указываются до или после имени команды:

```text
--ib IB                 ИБ (для всех команд, кроме create-ib): каталог с 1Cv8.1CD,
                        сервер/имя или Srvr=…;Ref=…; (см. «Клиент-серверная ИБ»)
--ib-user NAME          Пользователь ИБ (/N), см. «Пользователь ИБ»
--ib-password PWD       Пароль пользователя ИБ (/P)
--os-auth               Аутентификация ОС (/WA+), экспериментально
--platform PATH         Путь к 1cv8
--config PATH           TOML-конфиг (по умолчанию — см. «Конфиг» ниже)
--log-level LEVEL       DEBUG / INFO / WARNING / ERROR (по умолчанию INFO)
--log-file PATH         Дублировать журнал в файл
--dry-run               Проверить аргументы и показать команду 1С без запуска
--timeout SEC           Таймаут запуска 1С (по умолчанию 600)
```

Путь к платформе выбирается так: `--platform` → переменная
`ONEC_OPS_PLATFORM` → ключ `platform` в TOML-конфиге → самая новая
установленная версия: `/opt/1cv8/x86_64/<версия>/1cv8` (Linux) или
`C:\Program Files\1cv8\<версия>\bin\1cv8.exe` (Windows). Версии
сравниваются как числа, выбранная пишется в журнал на уровне INFO.

Относительный путь к платформе из CLI, окружения или конфига вычисляется
от текущего рабочего каталога. Платформа должна быть файлом, а в Linux —
также иметь право исполнения; каталог отклоняется и при `--dry-run`.

Конфиг по умолчанию:

- Linux: `~/.config/onec-ops/config.toml` (или `$XDG_CONFIG_HOME/onec-ops/config.toml`);
- Windows: `%LOCALAPPDATA%\onec-ops\onec-ops\config.toml` — имя `onec-ops`
  повторяется дважды.

Фактический путь на этой машине показывают `onec-ops --help` (у `--config`) и
`--dry-run` (строка «Конфиг (по умолчанию): … — найден / не найден»). Он же
выводится в ошибке «Платформа 1С не найдена».

```toml
# config.toml
platform = "/opt/1cv8/x86_64/8.3.25.1374/1cv8"
# Путь Windows — в одинарных кавычках: в двойных обратная косая считается экранированием
# platform = 'C:\Program Files\1cv8\8.5.1.1343\bin\1cv8.exe'
```

### Версия платформы

Версия берётся из пути к `1cv8`: ближайший каталог вида `8.5.4.2072`
(`/opt/1cv8/x86_64/<версия>/1cv8`, `C:\Program Files\1cv8\<версия>\bin\1cv8.exe`).
От неё зависят две проверки до запуска 1С:

- `dump-config --format` на 8.5.4 и новее: `plain` — ошибка, `hierarchical`
  не передаётся (плоский формат в 8.5.4 удалён);
- `load-config`: выгрузка в формате новее, чем читает платформа, — ошибка
  (2.22 из 8.5.4 на 8.5.1–8.5.3, 2.21 из 8.5.1 на 8.3).

Если версии в пути нет (нестандартная установка), обе проверки пропускаются
и решает сама 1С.

Проверено вживую: живые тесты проходят на 8.3.27.2490, 8.5.1.1621 и
8.5.4.2072 под Linux и Windows 11 (1.0.0rc1, 2026-12-12, на Linux включая
`run-epf`); серверная ИБ на кластере 8.5.4 + PostgreSQL 18 под Linux.
На 8.5.4 не проверялись GUI-команды и сервер хранилища. Полная таблица —
в README проекта.

## Коды возврата и вывод

| Код | Значение |
| --- | --- |
| 0 | Успех |
| 1 | Ошибка проверки или 1С: текст 1С (из `/Out`) — после строки «1С завершилась с ненулевым кодом». У `check-modules` и `check-config` замечания идут после строки «Найдены замечания 1С:» |
| 2 | Ошибка аргументов (argparse): неизвестный или отсутствующий параметр |
| 130 | Прервано пользователем (Ctrl+C) |

Журнал пишется в stderr (и в `--log-file`). В stdout пишут только
`list-extensions` (имена расширений), `run-epf` (сообщения обработки) и
`checksum` (контрольная сумма). Пароли в журнале заменены на `***`.

## Пользователь ИБ

Все команды с `--ib` принимают пользователя ИБ — общие параметры, которые
можно указывать до или после имени действия:

```text
--ib-user NAME          Пользователь ИБ (/N)
--ib-password PWD       Пароль пользователя ИБ (/P)
```

Вместо параметров можно задать переменные окружения `ONEC_OPS_IB_USER` и
`ONEC_OPS_IB_PASSWORD`; параметр CLI важнее переменной. Ключи `/N` и `/P`
вставляются сразу после `/F <ib>`, пароль маскируется в журнале. Без пароля
(или с пустым `--ib-password ""`) передаётся только `/N`; `--ib-password`
без пользователя — ошибка. Для `create-ib` параметры запрещены, переменные
окружения игнорируются.

Если в ИБ есть пользователи, без `--ib-user` 1С сразу завершается с кодом 1:
«Пользователь ИБ не идентифицирован». Это относится и к пользователю без
пароля — его имя всё равно нужно передать.

```sh
onec-ops --ib ./base --ib-user Пользователь --ib-password secret dump-cf --to ./base.cf
ONEC_OPS_IB_USER=Пользователь ONEC_OPS_IB_PASSWORD=secret onec-ops --ib ./base dump-config --to ./xml
```

### Аутентификация ОС

> **Экспериментально.** Вживую не проверено ни на Windows с доменом, ни на
> Linux (там нужен Kerberos). Без `--os-auth` поведение команд не меняется.

```text
--os-auth               Вход по учётной записи ОС (/WA+), без /N и /P
```

Для пользователя ИБ с флажком «Аутентификация операционной системы» и
указанной учётной записью ОС (Windows: `\\ДОМЕН\Пользователь` или
`\\КОМПЬЮТЕР\Пользователь`). Ключ `/WA+` вставляется сразу после `/F <ib>`.
`--os-auth` нельзя сочетать с `--ib-user` / `--ib-password`, переменные `ONEC_OPS_IB_USER` /
`ONEC_OPS_IB_PASSWORD` при нём не используются. Для `create-ib` запрещён.
Если учётная запись ОС не сопоставлена пользователю ИБ, 1С отвечает
«Пользователь ИБ не идентифицирован». На Linux аутентификация ОС требует
отдельной настройки платформы (Kerberos) и в onec-ops не проверялась.

```sh
onec-ops --ib ./base --os-auth dump-cf --to ./base.cf
```

## Клиент-серверная ИБ

`--ib` распознаёт серверную ИБ в двух формах:

- `сервер/имя` — `localhost/onec_srv`, `srv1c:1541/onec_srv`. Если каталог
  с таким относительным путём существует, значение считается файловой ИБ;
  запись, начинающаяся с `.` или `~`, тоже путь.
- строка соединения `Srvr=…;Ref=…;` (ключи без учёта регистра, значения в
  кавычках или без) — однозначна всегда. `File=…;` даёт файловую ИБ.

1С запускается с `/S сервер/имя` вместо `/F <каталог>`; ключи входа
(`/N`, `/P`, `/WA+`) встают сразу после `/S`. Наличие базы onec-ops не
проверяет: ошибки соединения и лицензии сообщает 1С (текст из `/Out`).
Проверено на кластере 8.5.4.2072 с PostgreSQL 18 под Linux; Windows и
MS SQL вживую не проверялись. Серверу 1С нужна своя лицензия, клиентская не
подходит (см. troubleshooting). Удалять серверные ИБ onec-ops не умеет.
Журнал регистрации серверной ИБ лежит на сервере 1С, поэтому `run-epf` не
добавляет его ошибки к сообщению. Строка `conf.cfg`, которую предлагает
`run-epf`, для серверной ИБ имеет вид `DisableUnsafeActionProtection=.*Ref=.имя\W.*`.

```sh
onec-ops dump-config --ib localhost/onec_srv --to ./src
onec-ops --ib 'Srvr="srv1c";Ref="erp";' --ib-user Admin dump-dt --to ./erp.dt
```

## create-ib

Создаёт информационную базу 1С.

### Синтаксис

```css
onec-ops create-ib --type {file,server} [параметры]
```

### Параметры

```typescript
--type file|server      Тип ИБ (обязательный)
--path PATH             Путь к файловой ИБ (для --type file); пробелы допустимы, двойная кавычка нет
--force                 Удалить существующую ИБ и создать заново
--yes                   Подтвердить --force без интерактива (для CI)

Для --type server:
--server SRV            Сервер 1С (кластер): localhost, srv1c:1541
--ref NAME              Имя ИБ в кластере
--dbms DBMS             PostgreSQL (по умолчанию), MSSQLServer, IBMDB2, OracleDatabase
--db-server SRV         Сервер СУБД (обязательный)
--db-name NAME          База данных в СУБД (по умолчанию как --ref)
--db-user USER          Пользователь СУБД
--db-password PWD       Пароль СУБД (или ONEC_OPS_DB_PASSWORD)
--create-db             Создать базу данных в СУБД, если её нет (CrSQLDB=Y)
--deny-scheduled-jobs   Запретить регламентные задания (SchJobDn=Y)
--cluster-user USER     Администратор кластера 1С (SUsr)
--cluster-password PWD  Пароль администратора кластера (или ONEC_OPS_CLUSTER_PASSWORD)
```

### Серверная ИБ

`CREATEINFOBASE Srvr="…";Ref="…";DBMS="…";DBSrvr="…";DB="…";…`. Особенности:

1. Без `--create-db` база данных в СУБД должна уже существовать. Если её нет,
   1С пишет в `/Out` «Сервер баз данных не обнаружен … база данных не
   существует», и onec-ops добавляет подсказку про `--create-db`. Без `/Out`
   1С, по наблюдениям, может завершиться с кодом 0 молча; onec-ops всегда
   передаёт `/Out` и на всякий случай считает ошибкой код 0 без «успешно
   завершено» (на 8.5.4.2072 с `/Out` 1С возвращает код 1).
2. ИБ с таким именем уже есть в кластере — «Указанная информационная база уже
   существует.», код 1. `--force` не поддерживается: onec-ops не удаляет
   серверные ИБ.
3. `--path`, `--ib-user`, `--ib-password`, `--os-auth` неприменимы.
4. Пароли (`DBPwd`, `SPwd`) скрываются в журнале и в тексте `/Out`: при успехе
   1С повторяет в нём строку соединения целиком.

```sh
onec-ops create-ib --type server --server localhost --ref test_srv \
  --db-server localhost --db-user postgres --create-db
```

### Поведение

1. Без --force при существующей ИБ — ошибка.
2. С --force без --yes в TTY — запрос Y/n.
3. С --force без --yes в non-TTY — ошибка с подсказкой --force --yes.
4. С --force --yes — удаление каталога через shutil.rmtree и создание заново.
5. Dry-run выполняет проверки и подтверждение, но существующую ИБ не удаляет.

### Примеры

```typescript
# Новая ИБ
onec-ops create-ib --type file --path /tmp/test-ib

# Перезапись с подтверждением
onec-ops create-ib --type file --path /tmp/test-ib --force

# Перезапись без подтверждения (CI)
onec-ops create-ib --type file --path /tmp/test-ib --force --yes
```

### Что создаётся

После успешного запуска в каталоге --path появляется:

- 1Cv8.1CD — основной файл базы
- 1Cv8Log/ — каталог журнала регистрации
- служебные .cfl-файлы


## dump-config

Выгружает конфигурацию 1С в XML для хранения в Git или переноса между ИБ.

### Синтаксис

```sh
onec-ops dump-config --ib PATH --to PATH [--format {hierarchical,plain}]
                     [--jobs N]
                     [--extension NAME | --all-extensions]
                     [--object NAME ... | --list-file FILE]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--to PATH               Каталог выгрузки (обязательный)
--object NAME           Выгрузить только этот объект, можно повторять
--list-file FILE        Файл со списком объектов (UTF-8, по одному в строке)
--format FORMAT         hierarchical (по умолчанию) или plain (до 8.5.4)
--jobs N                Многопоточная выгрузка: число потоков ≥ 1 (только платформа 8.5.4+)
--extension NAME        Выгрузить одно расширение
--all-extensions        Выгрузить все расширения
```

### Частичная выгрузка

- Имя объекта: `Catalog.Клиенты` или `Catalog.Клиенты.ObjectModule` (только модуль).
- В каталоге не будет `Configuration.xml` и `ConfigDumpInfo.xml`.
- Пустой список отклоняется до запуска 1С: платформа выгрузила бы всю конфигурацию.
- `--object` и `--list-file` взаимоисключающие, с `--all-extensions` не сочетаются.
- Несуществующий объект: код 1, ничего не выгружено.

```sh
onec-ops dump-config --ib ./base1c --to ./xml --object Catalog.Клиенты --object Document.Заказ
onec-ops dump-config --ib ./base1c --to ./xml --list-file ./objects.txt
onec-ops dump-config --ib ./base1c --to ./xml --object Catalog.Справочник1 --extension onec
```

### Поведение

1. Для файловой ИБ проверяет наличие `1Cv8.1CD`; каталог `--to` должен быть доступен для записи.
2. Создаёт каталог `--to`, включая родительские каталоги, если его нет.
3. При непустом каталоге выводит WARNING о возможной перезаписи файлов.
4. `--extension` и `--all-extensions` взаимоисключающие.
5. Передаёт 1С `/DumpConfigToFiles` и `-Format Hierarchical|Plain`; пути становятся абсолютными.
6. С платформы 8.5.4 плоского формата нет, а `-Format` 1С молча пропускает:
   `--format plain` отклоняется до запуска 1С, `--format hierarchical` не передаётся.
   Версия платформы берётся из пути к `1cv8` (каталог вида `8.5.4.2072`).
7. `--jobs N` передаётся как `-JobsCount N` (многопоточная выгрузка работает
   на компьютере клиента с 8.5.4). Если версия платформы известна и раньше
   8.5.4, команда отклоняется до запуска 1С: платформа ответила бы «Ключ
   -jobCount может использоваться только совместно с ключем выгрузки на
   сервере». При неизвестной версии ключ передаётся, решает сама 1С.

### Примеры

```sh
# Основная конфигурация, формат hierarchical
onec-ops dump-config --ib ./base1c --to ./xml

# Плоская структура (платформа до 8.5.4)
onec-ops dump-config --ib ./base1c --to ./xml --format plain

# Одно расширение или все расширения
onec-ops dump-config --ib ./base1c --to ./extension --extension MyExtension
onec-ops dump-config --ib ./base1c --to ./extensions --all-extensions

# Многопоточная выгрузка (платформа 8.5.4+)
onec-ops dump-config --ib ./base1c --to ./xml --jobs 8

# Показать команду без запуска 1С
onec-ops --ib ./base1c --dry-run dump-config --to ./xml
```

### Что создаётся

В каталоге `--to` появляются XML-файлы конфигурации или расширений.
При dry-run подготавливается каталог, но XML-файлы не выгружаются.

## load-config

Загружает конфигурацию или расширения 1С из XML-выгрузки.

### Синтаксис

```sh
onec-ops load-config --ib PATH --from PATH [--extension NAME | --all-extensions]
                     [--update-db-cfg] [--file PATH ... | --list-file FILE]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--from PATH             Каталог XML-выгрузки (обязательный)
--file PATH             Загрузить только этот файл, путь относительно --from, можно повторять
--list-file FILE        Файл со списком файлов (UTF-8, по одному в строке)
--extension NAME        Загрузить одно расширение
--all-extensions        Загрузить все расширения
--update-db-cfg         Обновить конфигурацию БД после загрузки
```

### Частичная загрузка

- Каждый файл должен существовать внутри `--from`, иначе код 1 до запуска 1С.
- `Configuration.xml` в `--from` не требуется.
- `-updateConfigDumpInfo` не передаётся: `ConfigDumpInfo.xml` в исходниках не меняется.
- Пустой список отклоняется до запуска 1С: платформа загрузила бы весь каталог.
- `--file` и `--list-file` взаимоисключающие, с `--all-extensions` не сочетаются.

```sh
onec-ops load-config --ib ./base1c --from ./xml --file Catalogs/Клиенты/Ext/ObjectModule.bsl
onec-ops load-config --ib ./base1c --from ./xml --list-file ./files.txt --update-db-cfg
```

### Поведение

1. Для файловой ИБ проверяет наличие `1Cv8.1CD` и существование каталога `--from`.
2. Для основной конфигурации проверяет `Configuration.xml` в корне `--from`.
   При `--extension NAME` или `--all-extensions` эта проверка пропускается;
   для всех расширений передавайте общий каталог выгрузки с подкаталогами расширений.
3. `--extension` и `--all-extensions` взаимоисключающие.
4. Передаёт 1С `/LoadConfigFromFiles` и `-updateConfigDumpInfo` (при полной загрузке).
5. С `--update-db-cfg` добавляет `/UpdateDBCfg` после параметров загрузки.
6. Все пути становятся абсолютными; dry-run сохраняет проверки и пропускает запуск 1С.
7. До запуска 1С сравнивает версию формата выгрузки (атрибут `version` в
   `Configuration.xml`, в каталогах расширений или в XML-файлах частичной загрузки)
   с версией платформы из пути к `1cv8`. Выгрузка 2.22 (8.5.4) на 8.5.1–8.5.3 и
   2.21 (8.5.1) на 8.3 — ошибка с подсказкой про `--platform`: 1С ответила бы
   «Неизвестная версия формата». Неизвестные версии проверяет сама 1С.

### Примеры

```sh
# Основная конфигурация
onec-ops load-config --ib ./base1c --from ./xml

# Загрузка с обновлением конфигурации БД
onec-ops load-config --ib ./base1c --from ./xml --update-db-cfg

# Одно расширение или все расширения
onec-ops load-config --ib ./base1c --from ./extension --extension MyExtension
onec-ops load-config --ib ./base1c --from ./extensions --all-extensions

# Показать команду без запуска 1С (XML-каталог должен пройти валидацию)
onec-ops --ib ./base1c --dry-run load-config --from ./xml --update-db-cfg
```

### Результат

Конфигурация загружается в указанную ИБ. Без `--update-db-cfg` конфигурация БД
не обновляется. Dry-run не изменяет ИБ.

Общие параметры можно указывать до или после имени действия.

## dump-cf

Выгружает конфигурацию `.cf` или расширение `.cfe` с выбором `--extension NAME`.

### Синтаксис

```sh
onec-ops dump-cf --ib PATH --to PATH [--extension NAME]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--to PATH            Путь к .cf или .cfe (обязательный)
--extension NAME        Имя расширения: обязательно для .cfe, запрещено для .cf
```

### Поведение

1. Для файловой ИБ проверяет наличие файла `1Cv8.1CD`.
2. Создаёт родительский каталог выходного файла, включая недостающих родителей.
3. Предупреждает о перезаписи существующего файла; каталог вместо файла — ошибка.
4. Передаёт 1С `/DumpCfg` и при выборе расширения `-Extension NAME`; пути абсолютные.
   `.cfe` без `--extension` и `.cf` с этой опцией — ошибки; другой суффикс — WARNING.
5. Dry-run выполняет проверки и пропускает запуск 1С. Родительский каталог создаётся, выходной файл — нет.

### Примеры

```sh
onec-ops dump-cf --ib ./base1c --to ./files/base.cf
onec-ops dump-cf --ib ./base1c --to ./files/ext.cfe --extension TestExt
onec-ops --dry-run dump-cf --ib ./base1c --to ./files/base.cf
```

## load-cf

Загружает конфигурацию `.cf` или расширение `.cfe` с выбором `--extension NAME`.

### Синтаксис

```sh
onec-ops load-cf --ib PATH --from PATH [--extension NAME] [--update-db-cfg]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--from PATH          Путь к .cf или .cfe (обязательный)
--extension NAME        Имя расширения: обязательно для .cfe, запрещено для .cf
--update-db-cfg         Обновить конфигурацию БД после загрузки
```

### Поведение

1. Для файловой ИБ проверяет наличие файла `1Cv8.1CD`.
2. Проверяет существование входного файла и размер больше нуля. Каталог не принимается.
3. С `--update-db-cfg` добавляет `/UpdateDBCfg` после параметров загрузки.
4. Передаёт 1С `/LoadCfg` и при выборе расширения `-Extension NAME`; пути абсолютные.
   `.cfe` без `--extension` и `.cf` с этой опцией — ошибки; другой суффикс — WARNING.
5. Dry-run выполняет проверки и пропускает запуск 1С.
6. После загрузки `.cfe` проверяет список расширений (`/DumpDBCfgList`).
   1С не всегда регистрирует расширение под именем из `--extension`: на
   8.3.27, 8.5.1 и 8.5.4 (Linux и Windows) с `--update-db-cfg` на непустой
   конфигурации она берёт имя из самого файла. Если расширения с именем
   `--extension` (без учёта регистра) в базе нет, команда завершается с
   кодом 1 и называет расширения в базе. Загрузка при этом уже выполнена.
7. Платформа 8.5.4.2072 под Linux падает (код −11, SIGSEGV) на `/LoadCfg`
   с `.cf`, выгруженным той же 8.5.4; `.cf` из 8.5.1 загружается. Ручной
   запуск `1cv8 DESIGNER … /LoadCfg` падает так же. Под Windows 11 та же
   сборка загружает такой `.cf` без ошибки. При отрицательном коде
   onec-ops называет сигнал и подсказывает обход — `load-config` из XML или
   `.dt`, см. [troubleshooting](troubleshooting.md#load-cf-код--11-на-854).

### Примеры

```sh
onec-ops load-cf --ib ./base1c --from ./files/base.cf
onec-ops load-cf --ib ./base1c --from ./files/ext.cfe --extension TestExt
onec-ops load-cf --ib ./base1c --from ./files/base.cf --update-db-cfg
onec-ops load-cf --ib ./base1c --from ./files/ext.cfe --extension TestExt --update-db-cfg
onec-ops --dry-run load-cf --ib ./base1c --from ./files/base.cf
```

Формат `.cfu` (файл обновления конфигурации) не поддерживается.

## open-designer

Открывает интерактивный Конфигуратор.

### Синтаксис

```sh
onec-ops open-designer --ib PATH [--ib-user NAME] [--ib-password PWD] [--no-wait]
```

### Параметры

```text
--ib IB                 ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--ib-user NAME          Пользователь ИБ (общий параметр)
--ib-password PWD       Пароль пользователя ИБ (общий параметр)
--no-wait               Вернуть управление сразу после запуска процесса
```

### Поведение

1. Проверяет существующую файловую ИБ.
2. В Linux требует реальный DISPLAY: отсутствие или неработающий X-сервер — ошибка.
3. Проверяет X-сервер через `xdpyinfo -display`; без xdpyinfo предупреждает и продолжает.
4. При признаке sandbox (владелец `/tmp/.X11-unix` не root) возвращает понятную ошибку.
5. По умолчанию ждёт закрытия окна с таймаутом 600 с, изменяемым через `--timeout`.
6. `--no-wait` использует Popen: PID в журнале, stdout/stderr в DEVNULL.
7. Dry-run сохраняет проверку ИБ, пропускает проверки GUI и не запускает процессы.
8. В Windows запускается напрямую, без проверки DISPLAY и Linux sandbox.

Передаёт `DESIGNER /F <ib>` и необязательные `/N`, `/P`. Пароль маскируется в журнале команды.

### Примеры

```sh
onec-ops open-designer --ib ./base1c
onec-ops open-designer --ib ./base1c --no-wait
onec-ops --ib ./base1c --dry-run open-designer
```


## open-enterprise

Открывает интерактивный клиент 1С:Предприятие.

### Синтаксис

```sh
onec-ops open-enterprise --ib PATH [--ib-user NAME] [--ib-password PWD] [--execute PATH] [--c PARAM]
                         [--disable-extension NAME ... | --disable-all-extensions] [--no-wait]
```

### Параметры

```text
--ib IB                 ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--ib-user NAME          Пользователь ИБ (общий параметр)
--ib-password PWD       Пароль пользователя ИБ (общий параметр)
--execute PATH          Обработка для запуска через /Execute (абсолютный путь)
--c PARAM               Параметр запуска /C
--disable-extension NAME  Не применять расширение NAME (/DisableExtensions); можно повторять
--disable-all-extensions  Не применять расширения вообще (/DisableExtensions -AllExtensions)
--no-wait               Вернуть управление сразу после запуска процесса
```

### Поведение

1. Проверяет существующую файловую ИБ.
2. В Linux требует реальный DISPLAY: отсутствие или неработающий X-сервер — ошибка.
3. Проверяет X-сервер через `xdpyinfo -display`; без xdpyinfo предупреждает и продолжает.
4. При признаке sandbox (владелец `/tmp/.X11-unix` не root) возвращает понятную ошибку.
5. По умолчанию ждёт закрытия окна с таймаутом 600 с, изменяемым через `--timeout`.
6. `--no-wait` использует Popen: PID в журнале, stdout/stderr в DEVNULL.
7. Dry-run сохраняет проверку ИБ, пропускает проверки GUI и не запускает процессы.
8. В Windows запускается напрямую, без проверки DISPLAY и Linux sandbox.

Передаёт `ENTERPRISE /F <ib>` и необязательные `/N`, `/P`. Для обработки добавляет `/Execute <абсолютный путь>`, для параметра — `/C`. Пароль маскируется в журнале команды.

`--disable-extension` и `--disable-all-extensions` взаимно исключают друг
друга и передаются как `/DisableExtensions <имя1,имя2>` или
`/DisableExtensions -AllExtensions`. Ключ принят платформами 8.3.27, 8.5.1 и
8.5.4 (проверено вживую, 2026-12-17); имена расширений, которых в базе нет, 1С
молча пропускает. Удобно, чтобы понять, виновато ли расширение в ошибке.

### Примеры

```sh
onec-ops open-enterprise --ib ./base1c
onec-ops open-enterprise --ib ./base1c --no-wait
onec-ops open-enterprise --ib ./base1c --execute ./task.epf --c "параметр"
onec-ops open-enterprise --ib ./base1c --disable-all-extensions
onec-ops open-enterprise --ib ./base1c --disable-extension Патч_1С --disable-extension Самописка
onec-ops --ib ./base1c --dry-run open-enterprise
```

## run-epf

Выполняет внешнюю обработку в режиме 1С:Предприятие и ждёт завершения клиента.
Для проверок данных, заполнения тестовых баз и прогона кода без окна.

### Синтаксис

```sh
onec-ops run-epf --ib PATH --epf PATH [--param STRING] [--ib-user NAME] [--ib-password PWD] [--os-auth]
               [--disable-extension NAME ... | --disable-all-extensions] [--timeout SEC]
```

### Параметры

```text
--ib IB                 ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--epf PATH              Обработка .epf (обязательный)
--param STRING          Параметр запуска /C, в обработке — ПараметрЗапуска (синоним --c)
--ib-user NAME          Пользователь ИБ (общий параметр)
--ib-password PWD       Пароль пользователя ИБ (общий параметр)
--os-auth               Аутентификация ОС (общий параметр)
--disable-extension NAME  Не применять расширение NAME (/DisableExtensions); можно повторять
--disable-all-extensions  Не применять расширения вообще (/DisableExtensions -AllExtensions)
--timeout SEC           Таймаут, по умолчанию 120 с (у остальных команд 600)
--skip-protection-check Не проверять conf.cfg при запуске без --ib-user / --os-auth
```

### Поведение

1. Проверяет ИБ и файл `.epf`.
2. Без `--ib-user` и `--os-auth` проверяет `DisableUnsafeActionProtection` в `conf.cfg`
   платформы (каталог версии, каталог из его `ConfLocation` и общий каталог
   `1cv8`). Если защита для базы не
   отключена, сразу завершается с кодом 1 и инструкцией: окно «Предупреждение
   безопасности» неизбежно, ждать таймаута незачем. В `--dry-run` — только WARNING.
   `--skip-protection-check` отключает проверку.
3. Передаёт `ENTERPRISE /F <ib> [/N /P | /WA+] /DisableStartupDialogs /DisableStartupMessages
   [/DisableExtensions …] /Execute <абсолютный путь> [/C <параметр>] /Out <временный файл>`.
   Опции отключения расширений — как у [open-enterprise](#open-enterprise).
4. Окружение выбирается как у пакетных команд: Windows и Linux с `DISPLAY` —
   напрямую (окно видно на экране), Linux без `DISPLAY` — `xvfb-run`.
5. Ждёт, пока клиент завершится. Обработка должна сама вызвать
   `ЗавершитьРаботуСистемы(Ложь)`, иначе команда завершится по таймауту.
6. Сообщения 1С из `/Out` (в том числе `Сообщить()`) выводит в stdout. Код 1С
   при этом всегда 0: успех или ошибку обработки сообщайте текстом.
7. По таймауту — код 1, всё дерево процессов 1С завершено. В ошибке: сообщения
   обработки, подсказка о возможных окнах и ошибки журнала регистрации базы
   (`1Cv8Log/*.lgp`) с момента запуска. Журнал в формате SQLite (`.lgd`) не читается.

Клиент без экрана не может ответить ни на одно окно:

- «Предупреждение безопасности» при открытии обработки. Не появляется, если у
  пользователя ИБ снят флажок «Защита от опасных действий» или защита для базы
  отключена в `conf.cfg`. Как это сделать: [troubleshooting](troubleshooting.md#предупреждение-безопасности).
- Окно ошибки при исключении в коде. Оборачивайте код в `Попытка`.

### Примеры

```sh
onec-ops --ib ./test-ib --ib-user Тест run-epf --epf ./check.epf
onec-ops --ib ./test-ib --ib-user Тест run-epf --epf ./fill.epf --param "2026-11-01" --timeout 600
onec-ops --ib ./test-ib --ib-user Тест run-epf --epf ./check.epf --disable-all-extensions
onec-ops --ib ./test-ib --dry-run run-epf --epf ./check.epf
```

## dump-epf

Разбирает внешнюю обработку `.epf` или отчёт `.erf` в XML для версионирования.

### Синтаксис

```sh
onec-ops dump-epf --ib PATH --epf PATH --to PATH
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--epf PATH              Входной файл .epf или .erf (обязательный)
--to PATH               Каталог XML-выгрузки (обязательный)
```

### Поведение

1. Проверяет существование непустого входного файла и суффикс `.epf`/`.erf` без учёта регистра.
2. Проверяет доступность каталога для записи; недостающие родительские каталоги создаёт.
3. При непустом каталоге выгрузки выводит WARNING о возможной перезаписи.
4. Передаёт `/DumpExternalDataProcessorOrReportToFiles <каталог> <файл.epf|erf>`.
   Порядок аргументов: сначала каталог XML, затем файл обработки/отчёта.
5. Все пути становятся абсолютными; таймаут по умолчанию 600 секунд.
6. Dry-run сохраняет проверки, создаёт каталог, показывает команду и пропускает запуск 1С.

### Примеры

```sh
onec-ops dump-epf --ib ./base1c --epf ./ПроверкаСвязи.epf --to ./xml
onec-ops dump-epf --ib ./base1c --epf ./Отчёт.erf --to ./report-xml
onec-ops --ib ./base1c --dry-run dump-epf --epf ./ПроверкаСвязи.epf --to ./xml
```

### Что создаётся

После реального запуска 1С в `--to` появляются XML-файлы обработки или отчёта.
Dry-run XML не создаёт.

## load-epf

Собирает обработку `.epf` или отчёт `.erf` из корневого XML-файла.

### Синтаксис

```sh
onec-ops load-epf --ib PATH --root PATH --epf PATH
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--root PATH             Корневой XML-файл (обязательный)
--epf PATH              Выходной .epf или .erf (обязательный)
```

### Поведение

1. Проверяет существование непустого корневого `.xml` без учёта регистра суффикса.
2. Проверяет родительский каталог выходного файла на доступность записи.
3. Создаёт недостающие родительские каталоги; каталог вместо выходного файла — ошибка.
4. Передаёт `/LoadExternalDataProcessorOrReportFromFiles <root.xml> <файл.epf|erf>`.
   Порядок аргументов: сначала корневой XML, затем выходной файл.
5. Все пути становятся абсолютными; таймаут по умолчанию 600 секунд.
6. Dry-run выполняет проверки и подготовку каталогов, но выходной файл не создаёт.

### Примеры

```sh
onec-ops load-epf --ib ./base1c --root ./xml/ПроверкаСвязи.xml --epf ./build/ПроверкаСвязи.epf
onec-ops load-epf --ib ./base1c --root ./report-xml/Отчёт.xml --epf ./build/Отчёт.erf
onec-ops --ib ./base1c --dry-run load-epf --root ./xml/ПроверкаСвязи.xml --epf ./build/test.epf
```

### Результат

При успешном реальном запуске 1С создаёт файл обработки или отчёта.
Для dry-run нужен существующий XML: dry-run `dump-epf` XML-файлы не выгружает.

## dump-dt

Выгружает информационную базу в файл `.dt` для резервного копирования или переноса.

### Синтаксис

```sh
onec-ops dump-dt --ib PATH --to PATH
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--to PATH               Путь к выходному .dt (обязательный)
```

### Поведение

1. Для файловой ИБ проверяет наличие `1Cv8.1CD` и доступность родительского каталога для записи.
   Если каталог ещё не создан, проверяет ближайший существующий родительский каталог.
2. Создаёт недостающие родительские каталоги. Каталог вместо выходного файла — ошибка.
3. При существующем файле выводит WARNING о перезаписи.
4. Расширение, отличное от `.dt`, вызывает WARNING; регистр суффикса не важен.
5. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs /DumpIB <файл.dt>`.
   Пути становятся абсолютными, таймаут по умолчанию 600 секунд.
6. Dry-run выполняет проверки и создаёт родительские каталоги, но `.dt` не создаёт.

### Примеры

```sh
onec-ops dump-dt --ib ./base1c --to ./backups/base.dt
onec-ops --ib ./base1c --dry-run dump-dt --to /tmp/backup.dt
```

### Результат

При успешном реальном запуске 1С создаёт файл бэкапа `.dt`.

## restore-dt

Восстанавливает данные и конфигурацию из `.dt` в существующую файловую ИБ.
Текущие данные и конфигурация целевой базы будут перезаписаны.

### Синтаксис

```sh
onec-ops restore-dt --ib PATH --from PATH [--force] [--yes]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--from PATH             Существующий непустой .dt (обязательный)
--force                 Разрешить перезапись существующей ИБ
--yes                   Подтвердить --force без интерактива (для CI)
```

### Поведение

1. Для файловой ИБ проверяет наличие `1Cv8.1CD`; файл `--from` должен существовать и быть непустым.
2. Требует расширение `.dt` без учёта регистра; другое расширение — ошибка.
3. Предупреждает о перезаписи данных и конфигурации целевой базы.
4. Без `--force` или с одним `--force` в TTY запрашивает подтверждение `Y`.
   Отказ, пустой ответ или конец ввода отменяют восстановление.
5. В non-TTY без пары `--force --yes` — ошибка с подсказкой указать оба флага.
6. С `--force --yes` выводит WARNING и продолжает без запроса.
   Один `--yes` не отменяет интерактивное подтверждение.
7. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs /RestoreIB <файл.dt>`.
   Пути становятся абсолютными, таймаут по умолчанию 600 секунд.
8. Dry-run сохраняет проверки и подтверждение, показывает команду, но 1С не запускает.

### Примеры

```sh
# Восстановление с подтверждением
onec-ops restore-dt --ib ./base1c --from ./backups/base.dt
onec-ops restore-dt --ib ./base1c --from ./backups/base.dt --force

# Без интерактива (CI)
onec-ops restore-dt --ib ./base1c --from ./backups/base.dt --force --yes

# Проверка команды с уже существующим непустым .dt
onec-ops --ib ./base1c --dry-run restore-dt --from ./backups/base.dt --force --yes
```

### Результат

При успешном реальном запуске 1С восстанавливает целевую базу из бэкапа.
Dry-run `dump-dt` файл бэкапа не создаёт: для `restore-dt` подготовьте `.dt` заранее.

## repo-create

Создаёт хранилище конфигурации на основе существующей файловой ИБ: в каталоге
или на сервере хранилища.

### Синтаксис

```sh
onec-ops repo-create --ib PATH --storage PATH [--user NAME] [--password PWD]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--storage PATH|URL      Каталог хранилища или адрес сервера (обязательный)
--user NAME             Администратор хранилища (по умолчанию «Администратор»)
--password PWD          Пароль администратора (опционально)
```

### Поведение

1. Проверяет ИБ и доступность родительского каталога хранилища для записи.
   Если родители ещё не созданы, проверяет ближайший существующий каталог.
2. Предупреждает (WARNING), если каталог хранилища уже существует и непустой.
   Файл вместо каталога — ошибка.
3. Создаёт недостающие каталоги, включая сам каталог хранилища.
4. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs /ConfigurationRepositoryCreate <storage>`
   и непустые учётные данные через `/ConfigurationRepositoryN` и `/ConfigurationRepositoryP`.
5. Пути становятся абсолютными; пароль маскируется в журнале команды.
6. Dry-run выполняет проверки и создаёт каталог, но само хранилище не создаёт.

### Примеры

```sh
onec-ops repo-create --ib ./base1c --storage ./storage1c
onec-ops repo-create --ib ./base1c --storage ./storage1c --user admin --password secret
onec-ops --ib ./base1c --dry-run repo-create --storage ./storage1c
```

### Серверное хранилище

Все команды `repo-*` принимают в `--storage` адрес сервера хранилища вместо каталога:
`tcp://сервер[:порт]/имя` (`crserver`, порт по умолчанию 1542) или
`http://` / `https://` (веб-публикация хранилища, вида
`http://сервер/путь/repo.1ccr/имя`). Адрес передаётся в
`/ConfigurationRepositoryF` как есть. onec-ops проверяет только, что в адресе есть
сервер и имя хранилища; проверки каталога (существование, пустота, права,
создание в `repo-create`) для адреса не выполняются. Несуществующее хранилище,
неверный пароль или недоступный сервер — код 1 с сообщением 1С.

```sh
onec-ops repo-create --ib ./base1c --storage tcp://localhost:1542/main --password secret
onec-ops repo-add-user --ib ./base1c --storage tcp://localhost:1542/main \
    --storage-user Администратор --storage-password secret --user dev --rights LockObjects
onec-ops repo-bind --ib ./base2c --storage tcp://localhost:1542/main \
    --storage-user dev --storage-password devpw
onec-ops repo-update --ib ./base2c --storage http://localhost/storage/repo.1ccr/main \
    --storage-user dev --storage-password devpw
```

## repo-bind

Подключает существующую файловую ИБ к хранилищу конфигурации (каталог или сервер).

### Синтаксис

```sh
onec-ops repo-bind --ib PATH --storage PATH
                   [--storage-user NAME] [--storage-password PWD] [--force]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--storage PATH|URL      Непустой каталог хранилища или адрес сервера (обязательный)
--storage-user NAME     Пользователь хранилища (опционально)
--storage-password PWD  Пароль пользователя хранилища (опционально)
--force                 Перезаписать конфигурацию базы (-forceReplaceCfg)
```

### Поведение

1. Проверяет ИБ и существующий непустой каталог хранилища.
2. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs /ConfigurationRepositoryF <storage>`,
   учётные данные и последним — `/ConfigurationRepositoryBindCfg` с ключами
   (`--force` добавляет `-forceBindAlreadyBindedUser -forceReplaceCfg`): 1С читает ключи только сразу после команды.
3. Непустые учётные данные передаёт через `/ConfigurationRepositoryN` и
   `/ConfigurationRepositoryP`; `--force` добавляет `-forceReplaceCfg`.
4. Пути становятся абсолютными; пароль маскируется в журнале команды.
5. Dry-run сохраняет проверки и показывает команду без запуска 1С.

### Примеры

```sh
onec-ops repo-bind --ib ./other-base1c --storage ./storage1c --storage-user admin
onec-ops repo-bind --ib ./other-base1c --storage ./storage1c --storage-user admin --storage-password secret --force
onec-ops --ib ./other-base1c --dry-run repo-bind --storage ./storage1c --storage-user admin
```

Dry-run `repo-create` создаёт только каталог: для подключения нужно
хранилище, предварительно созданное реальным запуском 1С.

## repo-update

Обновляет конфигурацию существующей файловой ИБ из хранилища (каталог или сервер).

### Синтаксис

```sh
onec-ops repo-update --ib PATH --storage PATH
                     [--storage-user NAME] [--storage-password PWD]
                     [--version N] [--force]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--storage PATH|URL      Каталог хранилища или адрес сервера (обязательный)
--storage-user NAME     Пользователь хранилища (опционально)
--storage-password PWD  Пароль пользователя хранилища (опционально)
--version N             Целочисленный номер версии (по умолчанию последняя)
--force                 Получить новые объекты (-force)
```

### Поведение

1. Проверяет ИБ и существование каталога хранилища.
2. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs /ConfigurationRepositoryF <storage>`,
   учётные данные и последним — `/ConfigurationRepositoryUpdateCfg` с ключами
   (`--version N` добавляет `-v N`, `--force` — `-force`): 1С читает ключи только сразу после команды.
3. Непустые учётные данные передаёт через `/ConfigurationRepositoryN` и
   `/ConfigurationRepositoryP`; ненулевой `--version N` добавляет `-v N`,
   `--force` добавляет `-force`.
4. Пути становятся абсолютными; пароль маскируется в журнале команды.
5. Dry-run выполняет проверки и показывает команду без запуска 1С.

### Примеры

```sh
onec-ops repo-update --ib ./base1c --storage ./storage1c --storage-user admin
onec-ops repo-update --ib ./base1c --storage ./storage1c --version 5 --force
onec-ops --ib ./base1c --dry-run repo-update --storage ./storage1c
```

## repo-add-user

Добавляет пользователя в хранилище конфигурации (каталог или сервер) от имени
администратора хранилища.

### Синтаксис

```sh
onec-ops repo-add-user --ib PATH --storage PATH --user NAME --rights RIGHTS
                       [--password PWD] [--storage-user NAME]
                       [--storage-password PWD] [--restore-deleted]
```

### Параметры

```text
--ib IB                 ИБ (каталог или серверная): подключённая к этому хранилищу
                        или не подключённая ни к какому (обязательный)
--storage PATH|URL      Каталог хранилища или адрес сервера (обязательный)
--user NAME             Имя нового пользователя (обязательный)
--password PWD          Пароль нового пользователя (опционально)
--rights RIGHTS         ReadOnly | LockObjects | ManageConfigurationVersions |
                        Administration (обязательный)
--storage-user NAME     Администратор хранилища (опционально)
--storage-password PWD  Пароль администратора хранилища (опционально)
--restore-deleted       Восстановить ранее удалённого пользователя (-RestoreDeletedUser)
```

### Поведение

1. Проверяет ИБ, существование каталога хранилища и непустое имя `--user`;
   значение `--rights` проверяет argparse.
2. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs /ConfigurationRepositoryF <storage>`,
   учётные данные администратора через `/ConfigurationRepositoryN` и
   `/ConfigurationRepositoryP`, затем
   `/ConfigurationRepositoryAddUser -User <имя> [-Pwd <пароль>] -Rights <права>`.
3. Без `--password` ключ `-Pwd` не передаётся: пользователь создаётся без пароля.
4. Пути становятся абсолютными; оба пароля (`/ConfigurationRepositoryP`, `-Pwd`)
   маскируются в журнале команды.
5. Dry-run выполняет проверки и показывает команду без запуска 1С.

Если `--ib` подключена к другому хранилищу, 1С завершается с кодом 1
(«Конфигурация связана с другим хранилищем»). Повторное добавление
существующего пользователя также завершается с кодом 1.

### Примеры

```sh
onec-ops repo-add-user --ib ./base1c --storage ./storage1c --storage-user Администратор \
    --user Разработчик2 --password secret --rights LockObjects
onec-ops repo-bind --ib ./base2c --storage ./storage1c \
    --storage-user Разработчик2 --storage-password secret
onec-ops --ib ./base1c --dry-run repo-add-user --storage ./storage1c --user Тестер --rights ReadOnly
```

Так к одному хранилищу подключаются несколько баз: у каждой свой пользователь.

## repo-unbind

Отключает файловую ИБ от хранилища конфигурации (файлового или серверного).

### Синтаксис

```sh
onec-ops repo-unbind --ib PATH [--storage-user NAME] [--storage-password PWD] [--force]
```

### Параметры

```text
--ib IB                 Существующая ИБ: каталог с 1Cv8.1CD или серверная (обязательный)
--storage-user NAME     Пользователь хранилища (опционально)
--storage-password PWD  Пароль пользователя хранилища (опционально)
--force                 Отключить без аутентификации в хранилище,
                        игнорируя захваченные и изменённые объекты (-force)
```

### Поведение

1. `--storage` не нужен: база помнит, к какому хранилищу подключена.
2. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs`, учётные данные через
   `/ConfigurationRepositoryN` и `/ConfigurationRepositoryP`, затем
   `/ConfigurationRepositoryUnbindCfg [-force]`.
3. Без учётных данных и без `--force` 1С завершается с кодом 1
   («Соединение с хранилищем конфигурации не установлено»).
4. Неподключённая база — код 0 без сообщений.
5. Пароль маскируется в журнале команды; dry-run показывает команду без запуска 1С.

### Примеры

```sh
onec-ops repo-unbind --ib ./base2c --storage-user dev --storage-password devpw
onec-ops repo-unbind --ib ./base2c --force
```

## repo-delete

Удаляет файловое хранилище конфигурации. У 1С и crserver нет команды
удаления хранилища, поэтому `repo-delete` удаляет каталог и 1С не запускает.

### Синтаксис

```sh
onec-ops repo-delete --storage PATH [--yes]
```

### Параметры

```text
--storage PATH          Каталог файлового хранилища (обязательный)
--yes                   Удалить без подтверждения (для CI)
```

### Поведение

1. Каталог должен существовать, не быть символической ссылкой и содержать
   `1cv8ddb.1CD`; иначе — ошибка, ничего не удаляется.
2. Адрес сервера (`tcp://`, `http://`, `https://`) — ошибка с подсказкой:
   серверное хранилище — подкаталог с его именем в каталоге данных crserver
   (ключ `-d`), удаляйте его вручную при остановленном сервере.
3. Предупреждает, что история версий будет потеряна, а подключённые базы
   останутся привязаны к несуществующему хранилищу: отключите их заранее
   через `repo-unbind`.
4. Запрашивает подтверждение `Y`; без терминала требует `--yes`.
5. Dry-run выполняет проверки и ничего не удаляет. `--ib` и платформа 1С не нужны.

### Примеры

```sh
onec-ops repo-unbind --ib ./base1c --storage-user Администратор --storage-password secret
onec-ops repo-delete --storage ./storage1c
onec-ops repo-delete --storage ./storage1c --yes
```

## list-extensions

Печатает имена расширений конфигурации ИБ.

### Синтаксис

```sh
onec-ops list-extensions --ib PATH
```

### Поведение

1. Передаёт `DESIGNER /F <ib> /DisableStartupDialogs /DumpDBCfgList -AllExtensions`.
2. Из текста `/Out` берёт строки-идентификаторы 1С и печатает их в **stdout**
   по одному в строке; сообщения 1С (с пробелами и знаками) отбрасываются.
   Журнал выводится в stderr, поэтому stdout можно разбирать скриптом.
3. Нет расширений — пустой stdout и INFO «Расширений нет».
4. В список попадают все загруженные расширения, в том числе не применённые
   к БД (например, после неудачного `load-cf --update-db-cfg`). Применимость
   проверяйте через `check-extension`.
5. Dry-run показывает команду, stdout пустой.

```sh
onec-ops list-extensions --ib ./base1c
for ext in $(onec-ops --log-level WARNING list-extensions --ib ./base1c); do
    onec-ops dump-cf --ib ./base1c --to "./$ext.cfe" --extension "$ext"
done
```

## check-extension

Проверяет, можно ли применить расширение к конфигурации ИБ. ИБ не изменяется.

### Синтаксис

```sh
onec-ops check-extension --ib PATH (--extension NAME | --all-extensions)
```

### Поведение

1. Требует ровно одно: `--extension NAME` (непустое) или `--all-extensions`.
2. Передаёт `/CheckCanApplyConfigurationExtensions -Extension NAME` или
   `-AllExtensions`.
3. Код 0 — INFO «Расширение можно применить»; код 1 — ошибка с причинами
   из `/Out`, например «onec: Не найден объект Справочник.Номенклатура».

```sh
onec-ops check-extension --ib ./base1c --extension onec
onec-ops check-extension --ib ./base1c --all-extensions
```

## delete-extension

Удаляет расширение из ИБ **вместе с данными его объектов**.

### Синтаксис

```sh
onec-ops delete-extension --ib PATH (--extension NAME | --all-extensions) [--yes]
```

### Поведение

1. Требует ровно одно: `--extension NAME` (непустое) или `--all-extensions`.
2. Пишет WARNING и запрашивает подтверждение `Y` (как `restore-dt`);
   `--yes` — без вопроса. Без TTY и без `--yes` — ошибка; другой ответ —
   «Отменено пользователем».
3. Передаёт `/DeleteCfg -Extension NAME` или `-AllExtensions`.
4. Несуществующее расширение — код 1: «расширение конфигурации с указанным
   именем не найдено».
5. Dry-run запрашивает подтверждение так же, но 1С не запускает.

```sh
onec-ops delete-extension --ib ./base1c --extension onec
onec-ops delete-extension --ib ./test-ib --all-extensions --yes
```

## update-db

Применяет к базе данных конфигурацию, уже загруженную в ИБ (`/UpdateDBCfg`).
Нужна после `load-cf` / `load-config` без `--update-db-cfg`, после `repo-bind`
и `repo-update` (они меняют только конфигурацию ИБ).

### Синтаксис

```sh
onec-ops update-db --ib PATH [--extension NAME | --all-extensions]
                   [--dynamic | --no-dynamic] [--warnings-as-errors]
```

### Параметры

```text
--extension NAME        Применить только это расширение (-Extension)
--all-extensions        Применить все расширения (-AllExtensions)
--dynamic               Динамическое обновление (-Dynamic+)
--no-dynamic            Запретить динамическое обновление (-Dynamic-)
--warnings-as-errors    Предупреждения считать ошибками (-WarningsAsErrors)
```

### Поведение

1. Без выбора расширения обновляет основную конфигурацию; `--extension` и
   `--all-extensions` взаимоисключающие.
2. Без `--dynamic` / `--no-dynamic` режим выбирает платформа.
3. Пишет WARNING: объекты, удалённые из конфигурации, будут удалены из БД
   **вместе с данными**. 1С делает это без подтверждения, даже с
   `-WarningsAsErrors`; интерактивного вопроса у команды нет.
4. Код 0 и пустой ответ 1С — INFO «Изменений нет: конфигурация БД актуальна»;
   иначе — изменения 1С в журнале («Новый объект», «Объект удален») и INFO
   «Конфигурация БД обновлена».
5. Dry-run показывает команду и не запускает 1С.

```sh
onec-ops update-db --ib ./base1c
onec-ops update-db --ib ./base1c --extension onec --dynamic
onec-ops --ib ./base1c --dry-run update-db --all-extensions
```

## check-modules

Проверяет синтаксис модулей (`/CheckModules`). Базу не меняет, работает и на
конфигурации, ещё не применённой к базе данных.

### Синтаксис

```sh
onec-ops check-modules --ib PATH [--mode MODE ...] [--extended]
                       [--extension NAME | --all-extensions]
```

### Параметры

```text
--mode MODE             thin-client, web-client, server, external-connection, thick-client;
                        можно повторять, по умолчанию все пять
--extended              Расширенная проверка (-ExtendedModulesCheck)
--extension NAME        Проверить расширение (-Extension)
--all-extensions        Проверить все расширения (-AllExtensions)
```

### Поведение

1. Без `--mode` передаёт все пять режимов. Сам `/CheckModules` без режимов
   пропускает ошибки и возвращает 0, поэтому такой запуск невозможен.
2. Один режим видит не всё: `server` пропускает ошибку в клиентском общем модуле,
   `thin-client` пропускает ошибку в модуле объекта.
3. Код 1С 0 — код 0 и INFO «Проверка пройдена».
4. Код 1С 101 — код 1 и ERROR «Найдены замечания 1С:» с полным текстом 1С.
5. Другой код — обычная ошибка запуска, код 1.
6. С `--extended` код 1 даёт и одно предупреждение «Возможно ошибочное свойство»,
   поэтому в старом коде этот флаг часто находит замечания.
7. Для больших конфигураций увеличьте `--timeout`: по умолчанию 600 секунд.

```sh
onec-ops check-modules --ib ./base1c
onec-ops check-modules --ib ./base1c --mode server --mode thin-client --extended
onec-ops --timeout 1200 check-modules --ib ./base1c --extension onec
```

## check-config

Проверяет конфигурацию (`/CheckConfig`): логическую целостность, некорректные
ссылки и модули. Базу не меняет.

### Синтаксис

```sh
onec-ops check-config --ib PATH [--mode MODE ...] [--extended]
                      [--extension NAME | --all-extensions]
```

### Поведение

1. Всегда передаёт `-ConfigLogIntegrity` и `-IncorrectReferences`.
2. `--mode`, `--extended`, выбор расширения, коды возврата и таймаут — как у
   [check-modules](#check-modules).

```sh
onec-ops check-config --ib ./base1c
onec-ops check-config --ib ./base1c --extension onec
```

## checksum

Печатает контрольную сумму файла `.cf` или `.cfe` (`ibcmd config checksum`,
платформа 8.5.4 и новее). Информационная база не нужна, 1С не запускается —
работает ibcmd из каталога выбранной платформы. Сумма стабильна для
неизменного файла: подходит для проверки, что у клиента отданная сборка.

### Синтаксис

```sh
onec-ops checksum --file PATH
```

### Параметры

```text
--file PATH     Файл .cf или .cfe (обязательный)
```

### Поведение

1. Команда `ibcmd config checksum` появилась в платформе 8.5.4. Если версия
   видна из пути к платформе и она раньше 8.5.4, onec-ops отказывает до
   запуска: ibcmd ответил бы «Указана неполная команда». При нестандартном
   пути без номера версии решает сам ibcmd.
2. ibcmd ищется рядом с исполняемым файлом платформы (`ibcmd` в каталоге
   версии, на Windows — `ibcmd.exe` рядом с `1cv8.exe`); его отсутствие —
   ошибка до запуска.
3. В stdout печатается одна строка — 64 шестнадцатеричных символа.
4. На файлах `.epf`/`.erf` ibcmd падает с ошибкой сегментирования в 8.5.4
   под Linux (проверено на 8.5.4.2072): onec-ops сообщает об этом как об
   ошибке платформы, а не запускает расчёт. См. troubleshooting.
5. `--ib`, `--ib-user`, `--ib-password`, `--os-auth` неприменимы: команда
   работает с файлом.

```sh
onec-ops checksum --file ./build/base.cf
onec-ops --platform /opt/1cv8/x86_64/8.5.4.2072/1cv8 checksum --file ./ext.cfe
```

## unpack-cf

Выгружает `.cf`/`.cfe` в каталог XML (`ibcmd config export`) без информационной
базы. Платформа 8.5.4+: на 8.5.1 и 8.3.27 ibcmd требует базу автономного
сервера, onec-ops отказывает до запуска с подсказкой про `--platform`.

### Синтаксис

```sh
onec-ops unpack-cf --from PATH --to DIR
```

### Параметры

```text
--from PATH     Файл .cf или .cfe (обязательный)
--to DIR        Каталог для XML; создаётся, включая родительские каталоги
--threads N     Число потоков ibcmd, ≥ 1 (по умолчанию — число логических ядер)
```

### Поведение

1. Если версия платформы видна из пути и раньше 8.5.4 — отказ до запуска
   (см. выше). При неизвестной версии решает сам ibcmd.
2. ibcmd ищется рядом с исполняемым файлом платформы (на Windows —
   `ibcmd.exe` рядом с `1cv8.exe`); его отсутствие — ошибка до запуска.
3. Выгрузка идёт как есть: `ConfigDumpInfo.xml` и формат XML — на стороне
   ibcmd. Для выгрузки из ИБ используйте `dump-config`.
4. `--ib`, `--ib-user`, `--ib-password`, `--os-auth` неприменимы.

```sh
onec-ops unpack-cf --from ./build/base.cf --to ./xml
onec-ops unpack-cf --from ./build/ext.cfe --to ./xml-ext
onec-ops unpack-cf --from ./build/base.cf --to ./xml --threads 8
```

## build-cf

Собирает `.cf`/`.cfe` из каталога (или архива) XML (`ibcmd config import`)
без информационной базы. Платформа 8.5.4+; версионные ограничения и поиск
ibcmd — как у [unpack-cf](#unpack-cf).

### Синтаксис

```sh
onec-ops build-cf --from DIR --to PATH
```

### Параметры

```text
--from DIR      Каталог (или архив) с XML конфигурации (обязательный)
--to PATH       Файл .cf или .cfe (обязательный)
--threads N     Число потоков ibcmd, ≥ 1 (по умолчанию — число логических ядер)
```

### Поведение

1. Проверки версии платформы и ibcmd — как у unpack-cf.
2. Собранный файл перезаписывается без вопросов, если существует.
3. Для загрузки в ИБ собранный файл используйте с `load-cf`.
4. `--ib`, `--ib-user`, `--ib-password`, `--os-auth` неприменимы.

```sh
onec-ops build-cf --from ./xml --to ./build/base.cf
onec-ops build-cf --from ./xml-ext --to ./build/ext.cfe
onec-ops build-cf --from ./xml --to ./build/base.cf --threads 8
```

## clean-cache

Удаляет каталоги пользовательского кэша клиента 1С — стандартное лечение
«глюков клиента» после динамических обновлений конфигурации. Платформа,
лицензия и дисплей не нужны: команда работает с файлами профиля
пользователя и 1С не запускает.

### Синтаксис

```sh
onec-ops clean-cache [--ib IB] [--force] [--yes] [--dry-run]
```

### Параметры

```text
--ib IB       Только кэш этой базы (файловая — путь; серверная — сервер/имя
              или Srvr=…;Ref=…;). Без --ib — кэш всех баз
--force       Чистить, даже если запущены клиенты 1С
--yes         Удалить без подтверждения (для CI)
--dry-run     Показать, что будет удалено, без удаления
```

### Поведение

1. Чистятся только каталоги кэша — подкаталоги с GUID баз в корне кэша
   (Windows: `%LOCALAPPDATA%\1C\1cv8\`, Linux: `~/.1cv8/1C/1cv8/`). GUID базы
   при `--ib` берётся из `ibases.v8i` (Windows: `%APPDATA%\1C\1CEStart\`,
   Linux: `~/.1C/1cestart/`); совпадение — по пути файловой ИБ или
   серверу/имени серверной.
2. Не трогает ничего, кроме GUID-каталогов: `conf` (там могут лежать
   файлы лицензий), `standalone-server`, настройки `*.pfl`, список баз
   `ibases.v8i`. Данные баз не пострадают — кэш клиент пересоздаст.
3. Запущенные процессы клиента (`1cv8`, `1cv8c`) — отказ с подсказкой
   закрыть клиентов; `--force` продолжает. В неинтерактивной среде нужны
   `--force --yes`.
4. Кэш выбранной базы может отсутствовать — это не ошибка. Неизвестная
   `--ib` — ошибка со списком зарегистрированных баз.
5. `--ib-user` / `--ib-password` / `--os-auth` неприменимы: к базе команда
   не подключается.

```sh
onec-ops clean-cache --dry-run
onec-ops clean-cache --ib ./base1c
onec-ops clean-cache --force --yes
```

## install-skill

Копирует навык (`SKILL.md`, `references/`, `agents/`) из установленного пакета
в каталоги агентов. 1С не запускает, `--ib` не нужен.

### Синтаксис

```sh
onec-ops install-skill [--agent AGENT ...] [--project DIR | --target DIR]
                       [--check] [--dry-run]
```

### Параметры

```text
--agent AGENT   claude, codex, kimi, opencode или agents (~/.agents). Можно повторять
--project DIR   Установить в проект: DIR/.claude/skills/onec-ops и т. п.
                (opencode — DIR/.opencode/skills/onec-ops)
--target DIR    Явный каталог навыка
--check         Только проверить копии, ничего не менять
--dry-run       Показать, куда будет установлено
```

### Поведение

1. Без `--agent` выбирает агентов, чьи каталоги уже есть: `~/.claude`,
   `~/.codex`, `~/.kimi-code`, `~/.config/opencode`, `~/.agents`. С `--project` —
   те же каталоги в проекте, для opencode — `.opencode`. Не нашлось ни одного — ошибка с подсказкой про `--agent`.
2. Домашние каталоги берутся из `CLAUDE_CONFIG_DIR`, `CODEX_HOME`,
   `KIMI_CODE_HOME`, если они заданы.
3. Заменяет только `SKILL.md`, `references/` и `agents/`; другие файлы в
   каталоге навыка остаются. Актуальную копию не трогает.
4. Отказывается писать в каталог с другим навыком или в непустой каталог без
   `SKILL.md`. Копию из симлинков на репозиторий пропускает: она обновляется
   через `git pull`.
5. `--check` печатает «актуально», «устарело», «не установлен» или «ссылки на
   репозиторий» для каждого каталога. Код возврата 1, если есть устаревшие или
   неустановленные копии.
6. После обновления перезапустите Codex; в Kimi Code — `/reload`; opencode
   лучше перезапустить (документация не говорит, подхватывает ли он навыки на ходу).

```sh
onec-ops install-skill
onec-ops install-skill --agent claude --agent codex
onec-ops install-skill --project . --agent claude
onec-ops install-skill --check
```
