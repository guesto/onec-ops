# onec-ops

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://github.com/guesto/onec-ops/actions/workflows/test.yml/badge.svg)](https://github.com/guesto/onec-ops/actions/workflows/test.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Release](https://img.shields.io/github/v/release/guesto/onec-ops?include_prereleases&label=release)](https://github.com/guesto/onec-ops/releases)

CLI-утилита и Agent Skill для автоматизации пакетных операций 
1С:Предприятие. Работает как для человека в терминале, так и для 
ИИ-агентов (Codex, Claude Code, Kimi Code, opencode).

Подробнее о проекте и пример задачи агенту: https://guesto.ru/onec-ops/

## Статус

**Текущая версия: v1.2.0** (2026-12-19) — очистка пользовательского кэша
клиента (`clean-cache`) и многопоточная конвертация (`--threads`).
Предыдущая: v1.1.0 (2026-12-17) — новые команды платформы 8.5.4.

Реализовано:
- Кроссплатформенный запуск 1С (Linux DISPLAY / xvfb-run, Windows).
- `create-ib --type file|server` — создание файловой или клиент-серверной ИБ.
- Клиент-серверные ИБ во всех командах: `--ib сервер/имя` или `--ib 'Srvr=…;Ref=…;'`.
- Платформа 8.5.4: проверены пакетные команды на файловой и серверной ИБ;
  `--format` и формат XML-выгрузки 2.22 учитываются до запуска 1С.
- `dump-config` / `load-config` — выгрузка и загрузка конфигурации в XML, в том числе частичная; многопоточная выгрузка `dump-config --jobs N` (платформа 8.5.4+).
- `check-modules` / `check-config` — проверка модулей и конфигурации.
- `dump-cf` / `load-cf` — конфигурация `.cf` и расширения `.cfe` с `--extension`.
- `open-designer` / `open-enterprise` — открыть Конфигуратор или клиент 1С.
- `dump-epf` / `load-epf` — разборка и сборка внешних обработок `.epf` и отчётов `.erf` в XML.
- `run-epf` — выполнить обработку в режиме Предприятия без окна и вывести её сообщения.
- `dump-dt` / `restore-dt` — резервное копирование и восстановление базы через `.dt`.
- `repo-create` / `repo-bind` / `repo-update` / `repo-add-user` — хранилище конфигурации: файловое или на сервере хранилища (`tcp://`, `http://`).
- `repo-unbind` / `repo-delete` — отключение базы от хранилища и удаление файлового хранилища.
- `list-extensions` / `check-extension` / `delete-extension` — список, проверка и удаление расширений.
- `update-db` — применение загруженной конфигурации к базе данных.
- `checksum` — контрольная сумма `.cf`/`.cfe` через `ibcmd config checksum` (платформа 8.5.4+), без информационной базы.
- `unpack-cf` / `build-cf` — конвертация XML ↔ `.cf`/`.cfe` без информационной базы через `ibcmd config export/import` (платформа 8.5.4+), в том числе многопоточно (`--threads N`).
- `open-enterprise` / `run-epf`: запуск клиента без расширений (`--disable-extension`, `--disable-all-extensions`, ключ `/DisableExtensions`).
- `clean-cache` — очистка пользовательского кэша клиента 1С (всех баз или одной через `--ib`), без запуска платформы.
- `install-skill` — установка и проверка Agent Skill у агентов.
- Пакет в PyPI: `pipx install onec-ops`.

См. [roadmap.md](roadmap.md) для плана релизов.

## Требования

- **Python 3.11+**
- **Платформа 1С:Предприятие 8.3 или 8.5** (толстый клиент `1cv8`), включая 8.5.4.
  Что проверено вживую — в разделе
  [«Платформы и проверенные версии»](#платформы-и-проверенные-версии).
- **Linux**: `xvfb` — опционально, для headless-режима (CI, Docker).
- **Windows**: платформа 1С установлена стандартно.

### Важно про клиент 1С

Для пакетных операций Конфигуратора нужен **толстый клиент `1cv8`**. 
Тонкий клиент `1cv8c` **не поддерживает** `CREATEINFOBASE`, 
`DumpConfigToFiles`, `LoadConfigFromFiles`, `DumpIB` и работу 
с хранилищем, поэтому не подходит для автоматизации.

## Платформы и проверенные версии

**8.5.4 готова к работе: блокирующих issue нет.** Все задачи совместимости
(#31, #32, #33) закрыты в v0.11.1–v0.12.2. Открыты только перепроверка
`run-epf` на 8.5.4 (#34, известной ошибки нет) и новые возможности 8.5.4
(#35–#38). Падение `load-cf` под Linux — ошибка самой платформы, у неё есть
обход (см. ограничения ниже).

Unit-тесты (CI на Linux и Windows) мокают запуск 1С; ниже — что запускалось
на настоящей платформе. «Живые тесты» — набор [tests/live](tests/live/README.md):
33 шага на файловой ИБ (`create-ib`, `dump-config` / `load-config`,
`check-modules`, `check-config`, `update-db`, `dump-cf` / `load-cf`,
`dump-dt` / `restore-dt`, расширения `.cfe`, `dump-epf` / `load-epf`,
`run-epf`, файловое хранилище от `repo-create` до `repo-delete`) и
перекрёстная загрузка XML между платформами.

| Платформа | ОС | Проверено вживую |
| --- | --- | --- |
| 8.3.27.2490 | Windows 11 | Живые тесты (1.1.0, 2026-12-17): все шаги PASS, кроме `run-epf` (SKIP). |
| 8.5.1.1621 | Windows 11 | Живые тесты (1.1.0, 2026-12-17): все шаги PASS, кроме `run-epf` (SKIP). |
| 8.5.4.2072 | Windows 11 | Живые тесты (1.1.0, 2026-12-17): все шаги PASS, кроме `run-epf` (SKIP); `load-cf` под Windows не падает. |
| 8.3.27.2490 | Linux | Живые тесты (1.0.0rc1, 2026-12-12): все шаги PASS, включая `run-epf`. Шаги 1.1.0 (`checksum`, `dump_config_jobs`, `convert_cf`) — PASS (2026-12-17), корректные отказы до запуска. |
| 8.5.1.1621 | Linux | Живые тесты (1.0.0rc1, 2026-12-12): все шаги PASS, включая `run-epf`. Шаги 1.1.0 — PASS (2026-12-17), корректные отказы до запуска. |
| 8.5.4.2072 | Linux | Живые тесты (1.0.0rc1, 2026-12-12): все шаги PASS, включая `run-epf`; `load-cf` с `.cf` из 8.5.4 — падение платформы, см. ниже. Шаги 1.1.0 — PASS (2026-12-17). |
| 8.5.4.2072 + PostgreSQL 18 | Linux | Серверная ИБ (v0.12.0): `create-ib --type server`, `dump-config`, `check-modules`, `dump-cf`, `dump-dt`, `list-extensions` на `localhost/имя` и `Srvr=…;Ref=…;`. |
| 8.5.1.1529 | Linux | Живые тесты (v0.13.0, 2026-12-02; 1.0.0rc1, 2026-12-08): все шаги PASS, кроме `run-epf` (SKIP); сервер хранилища crserver по `tcp://` и `http://` (v0.11.0). |
| 8.5.1.1343 | Linux | Основной стенд v0.1–v0.10, в том числе `run-epf` с отключённой защитой от опасных действий. |
| 8.5.1.1522 | Windows 10 | `create-ib`, `dump-config`, `load-config`, `dump-epf`, `load-epf` (пользователь, через opencode). |

XML-выгрузка старой платформы загружается на новой (8.3.27 → 8.5.1 → 8.5.4);
новую на старой `load-config` останавливает до запуска 1С.

Прогон 1.2.0 (2026-12-18, Linux): шаг `clean_cache` (dry-run и отказ для
неизвестной базы) — PASS на 8.3.27.2490, 8.5.1.1621 и 8.5.4.2072; живая
чистка одной базы проверена на реальном профиле. Полный набор 1.2.0 на
Windows не запускался (CI unit/сборка на Windows — PASS).

`run-epf` в живых тестах: на Linux (1.0.0rc1, 2026-12-12) проходит на всех
трёх платформах — защита от опасных действий для тестовых баз отключена
строкой `DisableUnsafeActionProtection` в `conf.cfg`
([#34](https://github.com/guesto/onec-ops/issues/34)); на Windows-стенде
шаг пропущен (SKIP). На 8.5.4 пока не проверялись GUI-команды и сервер
хранилища 8.5.4; MS SQL не проверялся. Общий список задач по 8.5.4 —
[#30](https://github.com/guesto/onec-ops/issues/30).

### Известные ограничения

- **Формат XML-выгрузки.** 8.5.4 выгружает в формате 2.22, который 8.5.1–8.5.3
  не читают; выгрузка 2.21 из 8.5.1 на 8.5.4 загружается. `load-config`
  останавливается до запуска 1С и подсказывает `--platform`. Держите одну
  платформу для выгрузки и загрузки.
- **Плоский формат.** В 8.5.4 его нет: `dump-config --format plain` отклоняется
  до запуска 1С, плоскую выгрузку нужно делать на 8.5.1.
- **Версия по пути.** Обе проверки работают, только если версия видна в пути
  к `1cv8` (`…/8.5.4.2072/1cv8`); при нестандартной установке решает сама 1С.
- **`load-cf` на 8.5.4.2072 (Linux).** Платформа падает (код −11, SIGSEGV) при
  загрузке `.cf`, выгруженного той же 8.5.4; `.cf` из 8.5.1 загружается. Ручной
  запуск `1cv8` падает так же. Обход — XML (`dump-config` / `load-config`) или `.dt`.
  Под Windows 11 та же сборка загружает такой `.cf` без ошибки.
- **Серверные ИБ.** onec-ops не удаляет и не пересоздаёт их (`create-ib --force`
  только для файловых), не администрирует кластер (`rac` / `ras`) и не читает
  журнал регистрации сервера.

## Установка

### Для использования

    pipx install onec-ops

Обновление:

    pipx upgrade onec-ops

Изменения из `main`, которые ещё не вошли в релиз на PyPI (для проверки до релиза):

    pipx install --force git+https://github.com/guesto/onec-ops.git

Если пакет раньше ставился из GitHub (до v0.9.3), `pipx upgrade` остаётся на
старом источнике, и `onec-ops` падает с `No module named 'scripts'`.
Переустановите из PyPI:

    pipx uninstall onec-ops
    pipx install onec-ops

Если `onec-ops` не находится, а `pipx` работает, каталог программ pipx не
прописан в PATH: выполните `pipx ensurepath` и откройте терминал заново.
Запуск через `python3 onec-ops` не работает.

После установки или обновления поставьте навык агентам (см. «Agent Skill»):

    onec-ops install-skill

### Для разработки

    git clone https://github.com/guesto/onec-ops.git
    cd onec-ops
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"

## Использование

### Создание файловой ИБ

    onec-ops create-ib --type file --path /path/to/ib

Создаёт файловую информационную базу 1С в указанном каталоге. 
Если каталога нет — он будет создан.

### Перезапись существующей ИБ

По умолчанию `create-ib` не трогает существующую базу. Если нужно 
удалить её и создать заново:

    onec-ops create-ib --type file --path /path/to/ib --force

Команда запросит интерактивное подтверждение (нужно ввести `Y`). 
В неинтерактивной среде (CI, Docker) используйте явный флаг `--yes`:

    onec-ops create-ib --type file --path /path/to/ib --force --yes

### Клиент-серверная ИБ

Во всех командах `--ib` принимает серверную ИБ как `сервер/имя` или строку
соединения `Srvr=…;Ref=…;` (1С запускается с `/S`):

    onec-ops dump-config --ib localhost/onec_srv --to /path/to/xml
    onec-ops dump-config --ib 'Srvr=srv1c:1541;Ref=onec_srv;' --to /path/to/xml

Создание серверной ИБ (база данных в СУБД должна существовать, или добавьте
`--create-db`; пароль можно передать в `ONEC_OPS_DB_PASSWORD`):

    onec-ops create-ib --type server --server localhost --ref test_srv \
      --db-server localhost --db-user postgres --create-db

Проверено на кластере 8.5.4.2072 с PostgreSQL 18 под Linux. Удалять серверные
ИБ onec-ops не умеет. Подробнее:
[справочник](references/commands.md#клиент-серверная-иб).

### Выгрузка конфигурации в XML

    onec-ops dump-config --to /path/to/xml --ib /path/to/ib

По умолчанию используется формат `hierarchical`; для плоской структуры
добавьте `--format plain` (только до платформы 8.5.4: в 8.5.4 плоский формат
удалён, и onec-ops откажет до запуска 1С). Каталог создаётся автоматически; если он
непустой, команда предупреждает о возможной перезаписи файлов.

### Загрузка конфигурации из XML

    onec-ops load-config --from /path/to/xml --ib /path/to/ib --update-db-cfg

Каталог должен существовать и содержать `Configuration.xml`. Флаг
`--update-db-cfg` обновляет конфигурацию БД после загрузки. Выгрузку,
сделанную более новой платформой (формат 2.22 из 8.5.4 на 8.5.1), команда
отклоняет до запуска 1С и подсказывает выбрать платформу через `--platform`. Для обеих
команд `--ib` указывает на существующую ИБ: каталог с `1Cv8.1CD` или серверную.

Для работы с одним расширением укажите `--extension NAME`, со всеми —
`--all-extensions`. Эти параметры взаимоисключающие. При загрузке расширений
`Configuration.xml` в корне не требуется. Для всех расширений передавайте
общий каталог выгрузки с подкаталогами расширений.

В командах XML и CF пустое имя `--extension ""` или имя только из пробелов
отклоняется до запуска 1С, в том числе при подстановке пустой переменной скрипта.

    onec-ops --ib /path/to/ib --dry-run dump-config --to /path/to/xml
    onec-ops --ib /path/to/ib --dry-run load-config --from /path/to/xml --update-db-cfg

Dry-run требует существующей ИБ и корректного каталога загрузки,
показывает команду с абсолютными путями и пропускает запуск 1С.
Подробнее: [справочник команд](references/commands.md).

### Частичная выгрузка и загрузка

    onec-ops dump-config --ib /path/to/ib --to /path/to/xml --object Catalog.Клиенты
    onec-ops load-config --ib /path/to/ib --from /path/to/xml --file Catalogs/Клиенты/Ext/ObjectModule.bsl

Объекты и файлы также задаются списком `--list-file`. Частичная загрузка не
обновляет `ConfigDumpInfo.xml`.

### Проверка модулей и конфигурации

    onec-ops check-modules --ib /path/to/ib
    onec-ops check-config --ib /path/to/ib --extension Имя

По умолчанию проверяются все пять режимов, `--mode` сужает набор. Замечания дают
код 1 и строку «Найдены замечания 1С:».

### Обновление конфигурации БД

    onec-ops update-db --ib /path/to/ib
    onec-ops update-db --ib /path/to/ib --extension Имя --dynamic

Применяет к БД конфигурацию, уже загруженную в ИБ: после `load-cf` /
`load-config` без `--update-db-cfg`, после `repo-bind` и `repo-update`.
`--all-extensions` — все расширения, `--dynamic` / `--no-dynamic` —
динамическое обновление, `--warnings-as-errors` — строгий режим.
Объекты, удалённые из конфигурации, удаляются из БД вместе с данными
без подтверждения — для рабочей базы сначала сделайте `dump-dt`.

### Конфигурация в .cf

    onec-ops dump-cf --ib /path/to/ib --to /path/to/base.cf
    onec-ops load-cf --ib /path/to/ib --from /path/to/base.cf --update-db-cfg

### Расширения в .cfe

    onec-ops dump-cf --ib /path/to/ib --to /path/to/ext.cfe --extension Имя
    onec-ops load-cf --ib /path/to/ib --from /path/to/ext.cfe --extension Имя --update-db-cfg

Список, проверка и удаление расширений:

    onec-ops list-extensions --ib /path/to/ib
    onec-ops check-extension --ib /path/to/ib --extension Имя
    onec-ops delete-extension --ib /path/to/ib --extension Имя

`list-extensions` печатает имена в stdout по одному в строке. `check-extension`
(`--extension Имя` или `--all-extensions`) не меняет ИБ: код 0 — расширение
можно применить, код 1 — причины 1С в выводе. `delete-extension` удаляет
расширение вместе с данными его объектов и требует подтверждения `Y`;
`--yes` — без вопроса (CI).

Команды выгрузки создают родительские каталоги и предупреждают о перезаписи
существующего файла. Команды загрузки требуют существующий непустой файл.
Для файлов `.cfe` параметр `--extension Имя` обязателен; для `.cf` он запрещён.
Другие суффиксы допускаются с предупреждением. Файлы обновления `.cfu`
не поддерживаются.
`--update-db-cfg` обновляет конфигурацию БД после загрузки; без этого флага
передаётся только операция загрузки. Обе команды требуют `--ib`.

Для проверки команды без запуска 1С:

    onec-ops --ib /path/to/ib --dry-run dump-cf --to /tmp/base.cf
    onec-ops --ib /path/to/ib --dry-run load-cf --from /path/to/ext.cfe --extension Имя --update-db-cfg

Dry-run сохраняет проверки входного файла и ИБ. Для выгрузки он подготавливает
родительский каталог, но файл не создаёт. Подробности — в
[справочнике команд](references/commands.md).

### Открыть Конфигуратор или клиент 1С

    onec-ops open-designer --ib /path/to/ib
    onec-ops open-enterprise --ib /path/to/ib --ib-user Администратор
    onec-ops open-enterprise --ib /path/to/ib --execute /path/to/task.epf --c "параметр"
    onec-ops open-designer --ib /path/to/ib --no-wait

В Linux GUI-команды требуют реальный работающий DISPLAY и недоступны в
headless-окружениях (CI, Docker, sandbox Codex). X-сервер проверяется через
`xdpyinfo`; если утилита отсутствует, выводится WARNING. При признаке sandbox
команда завершается с подсказкой выполнить её в терминале пользователя.
В Windows запуск выполняется напрямую в графической сессии, DISPLAY не нужен.

По умолчанию команда ждёт закрытия окна, с таймаутом 600 секунд (`--timeout`).
Флаг `--no-wait` запускает процесс через Popen и возвращает управление сразу;
stdout/stderr направляются в DEVNULL, в журнал записывается PID.
Пользователь ИБ задаётся общими `--ib-user` / `--ib-password` (см. «Пользователь ИБ»);
прежние `--user` / `--password` удалены в 0.13.0.

    onec-ops --ib /path/to/ib --dry-run open-designer
    onec-ops --ib /path/to/ib --dry-run open-enterprise --execute ./task.epf --no-wait

Dry-run проверяет существующую ИБ, показывает команду с абсолютными путями,
пропускает проверки DISPLAY и sandbox и не запускает GUI.

### Внешние обработки и отчёты (.epf / .erf)

    onec-ops dump-epf --ib /path/to/ib --epf /path/to/file.epf --to /path/to/xml
    onec-ops load-epf --ib /path/to/ib --root /path/to/xml/file.xml --epf /path/to/file.epf

Для отчётов используйте те же команды с файлом `.erf`:

    onec-ops dump-epf --ib /path/to/ib --epf /path/to/report.erf --to /path/to/report-xml
    onec-ops load-epf --ib /path/to/ib --root /path/to/report-xml/report.xml --epf /path/to/report.erf

`dump-epf` требует существующий непустой файл `.epf` или `.erf` (регистр
суффикса не важен). Каталог XML создаётся автоматически; при непустом
каталоге выводится WARNING о возможной перезаписи.
`load-epf` принимает корневой непустой `.xml` и создаёт родительские каталоги
для выходного файла. Каталоги назначения проверяются на доступность записи.
Обе команды требуют существующую ИБ (каталог с `1Cv8.1CD` или серверную) и поддерживают dry-run:

    onec-ops --ib /path/to/ib --dry-run dump-epf --epf /path/to/file.epf --to /tmp/epf-dump
    onec-ops --ib /path/to/ib --dry-run load-epf --root /path/to/file.xml --epf /tmp/test.epf

Dry-run выполняет валидацию и подготавливает каталоги, но не создаёт XML или
файл обработки. Для `load-epf` нужен уже существующий корневой XML-файл.

### Выполнение обработки без окна (run-epf)

    onec-ops --ib /path/to/test-ib --ib-user Тест run-epf --epf ./check.epf --param 42

Открывает обработку через `/Execute` и ждёт, пока клиент завершится; на Linux
без `DISPLAY` — через `xvfb-run`. Сообщения `Сообщить()` выводятся в stdout,
`--param` доступен в обработке как `ПараметрЗапуска`. Таймаут по умолчанию 120 с.

- Обработка сама завершает клиент: `ЗавершитьРаботуСистемы(Ложь)` в конце `ПриОткрытии`.
- Без экрана клиент не ответит на окно «Предупреждение безопасности». Нужен
  пользователь ИБ со снятым флажком «Защита от опасных действий» (Конфигуратор →
  Администрирование → Пользователи) или строка `DisableUnsafeActionProtection`
  в `conf.cfg` платформы. Без `--ib-user` и `--os-auth` команда проверяет `conf.cfg` и сразу
  печатает готовую строку для этой базы. Пошагово:
  [references/troubleshooting.md](references/troubleshooting.md#предупреждение-безопасности).
  Только для тестовых баз.
- Исключение в коде открывает окно ошибки; оборачивайте код в `Попытка`.
  По таймауту в ошибке будут сообщения обработки и ошибки журнала регистрации.

Шаблон модуля обработки — в [references/workflows.md](references/workflows.md#выполнить-код-обработки-без-окна).

### Бэкап и восстановление базы (.dt)

    onec-ops dump-dt --ib /path/to/ib --to /path/to/backups/base.dt
    onec-ops restore-dt --ib /path/to/ib --from /path/to/backups/base.dt

Обе команды требуют существующую ИБ (каталог с `1Cv8.1CD` или серверную).
`dump-dt` создаёт родительские каталоги, если их нет, и предупреждает
о перезаписи существующего файла. Расширение, отличное от `.dt`, вызывает WARNING.
`restore-dt` требует существующий непустой файл с расширением `.dt`.

Восстановление перезаписывает данные и конфигурацию целевой ИБ.
Без `--force` и с одним `--force` команда запрашивает подтверждение `Y`.
Для CI используйте оба флага `--force --yes`:

    onec-ops restore-dt --ib /path/to/ib --from /path/to/backups/base.dt --force --yes

В non-TTY без этой пары флагов восстановление завершается ошибкой.
Флаг `--yes` без `--force` не отменяет запрос подтверждения.

    onec-ops --ib /path/to/ib --dry-run dump-dt --to /tmp/backup.dt
    onec-ops --ib /path/to/ib --dry-run restore-dt --from /tmp/backup.dt --force --yes

Dry-run проверяет ИБ и пути, для выгрузки создаёт родительские каталоги,
но не создаёт `.dt` и не запускает 1С. Для dry-run восстановления нужен
уже существующий непустой `.dt`; подтверждение действует так же, как при запуске.

### Хранилище конфигурации

    onec-ops repo-create --ib /path/to/ib --storage /path/to/storage
    onec-ops repo-bind --ib /path/to/other-ib --storage /path/to/storage --storage-user Администратор
    onec-ops repo-update --ib /path/to/other-ib --storage /path/to/storage --storage-user Администратор
    onec-ops repo-add-user --ib /path/to/ib --storage /path/to/storage --storage-user Администратор --user Разработчик2 --rights LockObjects

Все команды хранилища, кроме `repo-delete`, требуют существующую ИБ (каталог с `1Cv8.1CD` или серверную).
`repo-create` создаёт каталог хранилища вместе с недостающими родительскими
каталогами и предупреждает, если он уже непустой. Администратор по умолчанию —
«Администратор»; для других учётных данных задайте `--user NAME --password PWD`.

`repo-bind` требует существующий непустой каталог хранилища. Флаг `--force`
передаёт `-forceReplaceCfg` и разрешает перезапись конфигурации базы.
`repo-update` требует существующий каталог и по умолчанию получает последнюю
версию; `--version N` выбирает версию, `--force` получает новые объекты.
Для обеих команд учётные данные задаются опциональными `--storage-user NAME`
и `--storage-password PWD`. Пароль маскируется в журнале команды.

`repo-add-user` добавляет пользователя от имени администратора хранилища
(`--storage-user` / `--storage-password`). `--rights` обязателен: `ReadOnly`,
`LockObjects`, `ManageConfigurationVersions` или `Administration`;
`--password` задаёт пароль нового пользователя, `--restore-deleted`
восстанавливает удалённого. Одного пользователя можно подключить только
к одной базе, поэтому для каждой следующей базы заведите своего пользователя.
`--ib` должна быть подключена к этому хранилищу или не подключена ни к какому.

    onec-ops repo-update --ib /path/to/other-ib --storage /path/to/storage --version 5 --force
    onec-ops --ib inputs/base1c --dry-run repo-create --storage inputs/storage1c
    onec-ops --ib inputs/base1c --dry-run repo-bind --storage inputs/storage1c --storage-user admin
    onec-ops --ib inputs/base1c --dry-run repo-update --storage inputs/storage1c

Dry-run проверяет ИБ и пути, показывает команду с абсолютными путями, но
не запускает 1С. Для `repo-create` он создаёт только каталог: для последующего
`repo-bind` нужно уже существующее непустое хранилище.
Вместо каталога `--storage` принимает адрес сервера хранилища (`crserver`)
`tcp://сервер[:порт]/имя_хранилища` или веб-публикации `http://` / `https://`
(например, `http://localhost/storage/repo.1ccr/имя_хранилища`).
Адрес передаётся в `/ConfigurationRepositoryF` без изменений и проверяется
только на форму (сервер и имя хранилища); проверки каталога для него не выполняются.

    onec-ops repo-create --ib /path/to/ib --storage tcp://localhost:1542/main
    onec-ops repo-bind --ib /path/to/other-ib --storage tcp://localhost:1542/main --storage-user Разработчик2
    onec-ops repo-update --ib /path/to/other-ib --storage http://localhost/storage/repo.1ccr/main --storage-user Разработчик2

`repo-unbind` отключает базу от хранилища: адрес не нужен, `--force` отключает
без аутентификации. `repo-delete` удаляет файловое хранилище (каталог с
`1cv8ddb.1CD`) после подтверждения или с `--yes`, 1С не запускает. Серверное
хранилище программно не удаляется: это подкаталог в каталоге данных crserver.

    onec-ops repo-unbind --ib /path/to/other-ib --storage-user Разработчик2
    onec-ops repo-delete --storage /path/to/storage

Подробнее: [справочник команд](references/commands.md#repo-create).

### Общие параметры

Все команды поддерживают:

    --ib IB                Существующая ИБ (для всех команд, кроме create-ib):
                           каталог файловой ИБ, сервер/имя или Srvr=…;Ref=…;
    --ib-user NAME         Пользователь ИБ (/N) для всех команд с --ib
    --ib-password PWD      Пароль пользователя ИБ (/P)
    --os-auth              Аутентификация ОС (/WA+), экспериментально
    --platform PATH        Путь к 1cv8 (по умолчанию — из конфига или ОС)
    --config PATH          Путь к TOML-конфигу (по умолчанию см. `onec-ops --help`)
    --log-level LEVEL      DEBUG / INFO / WARNING / ERROR
    --log-file PATH        Файл журнала
    --dry-run              Показать команду без запуска 1С
    --timeout SEC          Таймаут запуска 1С (по умолчанию 600)

### Пользователь ИБ

Если в ИБ есть пользователи, передайте пользователя для любой команды с `--ib`:

    onec-ops --ib /path/to/ib --ib-user Пользователь --ib-password secret dump-cf --to /tmp/base.cf

Пароль удобнее передавать через окружение — он не попадёт в историю shell:

    export ONEC_OPS_IB_USER=Пользователь
    export ONEC_OPS_IB_PASSWORD=secret
    onec-ops --ib /path/to/ib dump-config --to /tmp/xml

Параметры CLI важнее переменных окружения. Без пользователя 1С отвечает
«Пользователь ИБ не идентифицирован» (код 1) — даже если у пользователя нет
пароля. У `repo-create` и `repo-add-user` параметры `--user` / `--password`
означают пользователя хранилища, а не ИБ.

Если пользователь ИБ входит по учётной записи ОС (флажок «Аутентификация
операционной системы»), передайте `--os-auth` вместо имени и пароля
(экспериментально: вживую не проверено ни на Windows с доменом, ни на Linux
с Kerberos):

    onec-ops --ib /path/to/ib --os-auth dump-cf --to /tmp/base.cf

`--os-auth` нельзя сочетать с `--ib-user` / `--ib-password`. С ним `run-epf`
не требует `--ib-user`. OpenID не поддержан.

### Пример с dry-run

    onec-ops --dry-run create-ib --type file --path /tmp/test-ib

Показывает команду, но не запускает 1С.

## Agent Skill

Навык учит агента (Claude Code, Codex, Kimi Code, opencode) пользоваться `onec-ops`:
какую команду выбрать, какие команды разрушают данные, как читать ошибки 1С.
Навык входит в пакет `onec-ops` и ставится командой `install-skill`.

Пакет навыка — три пути, которые устанавливаются вместе:

    SKILL.md        # точка входа
    references/     # commands.md, workflows.md, troubleshooting.md
    agents/         # метаданные для Codex (openai.yaml)

Ссылки в `SKILL.md` ведут только в `references/`, поэтому навык работает
и в копии, отдельно от репозитория.

### Claude Code — в проекте onec-ops

Каталог `.claude/` не хранится в git. После `git clone` создайте ссылки:

    mkdir -p .claude/skills/onec-ops
    ln -sfn ../../../SKILL.md .claude/skills/onec-ops/SKILL.md
    ln -sfn ../../../references .claude/skills/onec-ops/references
    ln -sfn ../../../agents .claude/skills/onec-ops/agents

Ссылки на `references/` и `agents/` обязательны: без них агент видит
`SKILL.md`, но не открывает справочники. Навык обновляется вместе с `git pull`.

### Установка командой install-skill

    onec-ops install-skill

Команда копирует навык из установленного пакета каждому агенту, чей каталог
уже есть: `~/.claude/skills/onec-ops`, `~/.codex/skills/onec-ops`,
`~/.kimi-code/skills/onec-ops`, `~/.config/opencode/skills/onec-ops`,
`~/.agents/skills/onec-ops`. Каталоги берутся
из `CLAUDE_CONFIG_DIR`, `CODEX_HOME` и `KIMI_CODE_HOME`, если они заданы.
Выбрать агентов явно, поставить в проект или в свой каталог:

    onec-ops install-skill --agent claude --agent codex
    onec-ops install-skill --project . --agent claude
    onec-ops install-skill --target ~/my-skills/onec-ops

Полный справочник — [references/commands.md](references/commands.md#install-skill).
Ниже — особенности агентов и ручная установка из клона репозитория.

### Claude Code — для всех проектов

    onec-ops install-skill --agent claude

Вручную из репозитория:

    mkdir -p ~/.claude/skills/onec-ops
    cp -r SKILL.md references agents ~/.claude/skills/onec-ops/

### Codex

Codex не следует симлинкам — нужна копия, её и делает `install-skill`:

    onec-ops install-skill --agent codex

Перезапустите Codex.

### Kimi Code

Kimi Code берёт навыки из `~/.kimi-code/skills/` (каталог переезжает
вместе с `KIMI_CODE_HOME`) и общего для разных агентов `~/.agents/skills/`:

    onec-ops install-skill --agent kimi

Для одного проекта — `onec-ops install-skill --project . --agent kimi`, копия
ляжет в `.kimi-code/skills/onec-ops/`: навыки проекта важнее пользовательских. Kimi Code требует в
frontmatter `name` и `description`, в onec-ops оба поля есть. Работа
через симлинки не проверялась — ставьте копию. Изменения в каталогах
навыков подхватываются командой `/reload`, без перезапуска.

### opencode

opencode берёт навыки из `~/.config/opencode/skills/` (на Windows —
`%USERPROFILE%\.config\opencode\skills\`), а также из общих `~/.claude/skills/`
и `~/.agents/skills/`:

    onec-ops install-skill --agent opencode

Для одного проекта — `onec-ops install-skill --project . --agent opencode`, копия
ляжет в `.opencode/skills/onec-ops/`. Идентификатор навыка — имя каталога,
`onec-ops`; модель видит навык по полю `description`. Навык вызывается
инструментом `skill` сам или по упоминанию `@onec-ops` в запросе. Проверено
пользователем на Windows 10 с моделью DeepSeek и 1С 8.5.1.1522:
`load-config`, `load-epf`, `dump-epf`, `create-ib`, `dump-config`.

### Обновление копий

Копии не обновляются сами. После `pipx upgrade onec-ops` повторите:

    onec-ops install-skill

Проверить установленные копии, ничего не меняя (код 1, если есть устаревшие):

    onec-ops install-skill --check

Копию из симлинков на репозиторий (Claude Code в проекте onec-ops) команда
пропускает: она обновляется через `git pull`.

### Проверка

В новом чате агента спросите «какие навыки ты видишь?» — в списке
должен быть `onec-ops`. В Kimi Code навык также вызывается напрямую
командой `/skill:onec-ops`, в opencode — упоминанием `@onec-ops`. Затем дайте задачу, например «выгрузи
конфигурацию базы ./base в .cf»: агент должен выбрать навык и предложить
`onec-ops --ib ./base dump-cf --to ./base.cf`.

## Codex: sandbox

В Linux-окружении с режимом `workspace-write` Codex может изолировать `/tmp`
через tmpfs, из-за чего Xvfb не запускается. Если диагностика подтверждает
эту причину, добавьте настройки для доверенного проекта в
`<путь-к-проекту>/.codex/config.toml`:

    sandbox_mode = "danger-full-access"
    approval_policy = "on-request"

Локальные настройки проекта загружаются только для доверенных проектов.
В `~/.codex/config.toml` таблица `[projects."<путь-к-проекту>"]` задаёт
`trust_level`; настройки sandbox размещайте в конфиге самого проекта.
См. [официальную документацию Codex](https://learn.chatgpt.com/docs/config-file/config-basic).

Или запустите Codex из каталога проекта с флагами:

    codex --sandbox danger-full-access --ask-for-approval on-request

**Внимание:** `danger-full-access` даёт Codex полный доступ к системе.
Используйте только для доверенных проектов. После изменения проверьте
применение настроек; если сессия сохраняет прежнюю изоляцию, начните новую.

Диагностика, проверка и ограничения:
[references/troubleshooting.md](references/troubleshooting.md).

## Стабильность и версии

onec-ops следует [Semantic Versioning](https://semver.org/lang/ru/). До 1.0.0
интерфейс менялся в минорных версиях (так, в 0.13.0 удалены
`--user` / `--password` у GUI-команд); с 1.0.0 действуют правила ниже.

**Стабильный интерфейс** — то, на что можно опираться в скриптах и CI:

- имена команд, их параметры и общие параметры, значения по умолчанию;
- коды возврата: 0 — успех, 1 — ошибка проверки или 1С, 2 — ошибка
  аргументов, 130 — прервано пользователем;
- stdout: пишут только `list-extensions` (имена расширений), `run-epf`
  (сообщения обработки) и `checksum` (контрольная сумма); журнал — в stderr;
- переменные окружения `ONEC_OPS_PLATFORM`, `ONEC_OPS_IB_USER`,
  `ONEC_OPS_IB_PASSWORD`, `ONEC_OPS_DB_PASSWORD`, `ONEC_OPS_CLUSTER_PASSWORD`;
- ключ `platform` в TOML-конфиге и путь конфига по умолчанию;
- состав пакета навыка (`SKILL.md`, `references/`, `agents/`) и `install-skill`.

**Не входит в гарантии:**

- тексты сообщений и журнала (их можно читать глазами, но не разбирать);
- модули Python внутри пакета `onec_ops`: это не библиотека, импортировать
  их из своего кода не стоит;
- экспериментальные возможности — сейчас это `--os-auth`;
- переменные живых тестов `ONEC_OPS_LIVE_*`.

**Как меняются версии.** Патч (`1.0.x`) — исправления без изменения
интерфейса. Минорная (`1.x.0`) — новые команды и параметры, старые сценарии
работают как прежде. Мажорная (`x.0.0`) — удаление или переименование команд
и параметров, смена кодов возврата. Перед удалением параметр минимум одну
минорную версию помечен устаревшим: WARNING в журнале и раздел «Deprecated»
в [CHANGELOG.md](CHANGELOG.md).

**Поддерживаемые окружения:** Python 3.11–3.14; Linux и Windows; платформа
1С 8.3.27, 8.5.1 и 8.5.4 — на них перед релизом проходят живые тесты
([tests/live](tests/live/README.md)). Другие сборки 8.3 и 8.5 обычно
работают, но перед релизом не проверяются.

## Разработка

    pytest -v                          # тесты и покрытие, порог 90%
    ruff check onec_ops tests           # линтер
    ruff format --check onec_ops tests  # форматирование

Все unit-тесты мокают `subprocess.run` — реальные запуски 1С 
в тестах отсутствуют. CI запускает их на Linux и Windows, поэтому поведение
настоящей платформы на Windows он не подтверждает. Для этого есть живые
тесты на настоящей 1С, по умолчанию выключенные:

    ONEC_OPS_LIVE_PLATFORMS=auto pytest tests/live --no-cov -rs

Подробнее: [tests/live/README.md](tests/live/README.md).

Подробнее: [CONTRIBUTING.md](CONTRIBUTING.md).

## Roadmap

См. [roadmap.md](roadmap.md).

## Лицензия

MIT — см. [LICENSE](LICENSE).
