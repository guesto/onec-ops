# Changelog

Все значимые изменения в проекте onec-ops.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/).
Проект использует [Semantic Versioning](https://semver.org/lang/ru/).

## [Unreleased]

## [1.2.0] — 2026-12-19

### Added

- Команда `clean-cache`: очистка пользовательского кэша клиента 1С
  (каталоги GUID в профиле пользователя) — всех баз или одной через `--ib`
  (GUID берётся из `ibases.v8i`). Настройки (`ibases.v8i`, `conf`, `*.pfl`)
  не трогает; платформа и лицензия не нужны. Issue #58.
- Опция `--threads N` у `unpack-cf` и `build-cf`: многопоточная конвертация
  через ibcmd (по умолчанию — число логических ядер). Issue #54.

## [1.1.0] — 2026-12-17

### Added

- Команда `checksum`: контрольная сумма `.cf`/`.cfe` через `ibcmd config checksum`
  (`ibcmd` рядом с выбранной платформой, информационная база не нужна).
  Платформа 8.5.4+: на более ранних версиях отказ до запуска с подсказкой
  про `--platform`. Issue #37.
- Опция `dump-config --jobs N`: многопоточная выгрузка XML (`-JobsCount` без
  `-Server`, платформа 8.5.4+; на более ранних — отказ до запуска 1С).
  Issue #35.
- Опции `--disable-extension NAME` (можно повторять) и
  `--disable-all-extensions` у `open-enterprise` и `run-epf` — ключ
  `/DisableExtensions` запуска клиента без расширений. Ключ принят платформами
  8.3.27, 8.5.1 и 8.5.4 (проверено вживую); несуществующие имена 1С молча
  пропускает. Issue #36.
- Команды `unpack-cf` (`.cf`/`.cfe` → XML, `ibcmd config export`) и
  `build-cf` (XML → `.cf`/`.cfe`, `ibcmd config import`) без информационной
  базы. Платформа 8.5.4+: на более ранних ibcmd требует базу автономного
  сервера. Issue #38.

### Changed

- Живые тесты 1.1.0 прошли на Windows 11 (2026-12-17): 8.3.27.2490,
  8.5.1.1621, 8.5.4.2072 — 111 passed, 9 skipped, все шаги PASS, кроме
  `run-epf` (SKIP); матрица README обновлена. Первый прогон на этом стенде
  без лицензии показал, что ibcmd без лицензии молча ждёт до таймаута, —
  зафиксировано в troubleshooting.

## [1.0.0] — 2026-12-12

Первый стабильный релиз. Интерфейс команд, опций, кодов возврата,
переменных `ONEC_OPS_*` и ключей конфига не менялся с 1.0.0rc1 и с этой
версии подчиняется правилам из README, «Стабильность и версии».

### Changed

- Живые тесты `tests/live` прошли на кандидате 1.0.0rc1: Windows 11
  (2026-12-12, прогон выполнен Codex) — 8.3.27.2490, 8.5.1.1621, 8.5.4.2072,
  все шаги PASS, кроме
  `run-epf` (SKIP), перекрёстный XML — PASS; Linux (2026-12-12, прогон
  выполнен Kimi Code) — те же платформы, все шаги PASS (108 passed),
  включая `run-epf` (защита от опасных действий отключена строкой в
  `/opt/1cv8/conf/conf.cfg`); полный прогон на Linux выполнен и в Claude
  Code. README: матрица проверенных версий обновлена по этим прогонам.
- Классификатор PyPI: «5 - Production/Stable».

## [1.0.0rc1] — 2026-12-08

Кандидат в первый стабильный релиз. Интерфейс команд, опций, кодов возврата,
переменных `ONEC_OPS_*` и ключей конфига не менялся с 0.13.0 и с этой версии
подчиняется правилам из README, «Стабильность и версии».

### Fixed

- `run-epf`: подсказка про «Предупреждение безопасности» называла `conf.cfg`
  каталога версии платформы, хотя при стандартной установке (Linux и Windows)
  там записан только `ConfLocation`, а настройки 1С читает из указанного в нём
  каталога (`/opt/1cv8/conf`, `C:\Program Files\1cv8\conf`). Теперь
  onec-ops следует `ConfLocation`: читает `DisableUnsafeActionProtection` и из
  этого каталога и предлагает дописать строку туда.

### Changed

- Живые тесты `tests/live` прошли на Windows 11 на 8.3.27.2490, 8.5.1.1621 и
  8.5.4.2072 (по 33 шага, без падений, `run-epf` пропущен) и на Linux на
  8.5.1.1529. README: матрица проверенных версий по результатам прогонов.
- Документация: 1С ставит расширение под именем из `.cfe` вместо
  `--extension` (с `--update-db-cfg` на непустой конфигурации) и на 8.3.27;
  падение `load-cf` на 8.5.4.2072 — только под Linux, под Windows 11 не
  воспроизводится; раздел «Предупреждение безопасности» — какой `conf.cfg`
  править.
- Классификатор PyPI: «4 - Beta».
- CHANGELOG: ссылки сравнения версий для 0.9.3–1.0.0rc1 (были только до 0.9.2).

## [0.13.0] — 2026-12-02

### Removed

- `open-designer` / `open-enterprise`: устаревшие `--user` / `--password`
  (с v0.5.3 синонимы `--ib-user` / `--ib-password`). Опции скрыты из справки;
  при их использовании — ошибка с подсказкой, код 1.

### Added

- `load-cf` после загрузки `.cfe` сверяет `--extension` со списком
  расширений базы: 1С не всегда регистрирует расширение под этим именем (на
  8.5.1 и 8.5.4 с `--update-db-cfg` на непустой конфигурации берёт имя из файла). Если
  расширения с таким именем нет, код 1 и имена расширений в базе.
- `load-cf`: при отрицательном коде (1С убита сигналом, например SIGSEGV на
  8.5.4.2072) — имя сигнала и обход через XML или `.dt`.
- Живые тесты `tests/live` на настоящей 1С: пакетные команды на файловой ИБ
  для каждой платформы и перекрёстная загрузка XML, таблица «шаг × платформа»;
  эталонные данные в `tests/live/data`. По умолчанию выключены.
- README: раздел «Стабильность и версии» — что входит в стабильный
  интерфейс, правила SemVer и устаревания, поддерживаемые окружения.
- SECURITY.md: как сообщить об уязвимости, обращение с паролями.

### Changed

- Документация: поддержка платформы 8.5.4 и матрица проверенных версий
  (README, «Платформы и проверенные версии»), известные ограничения
  (формат выгрузки 2.22 → 8.5.1, плоский формат, падение `load-cf` на
  8.5.4.2072), раздел «Платформа 8.5.4» в troubleshooting.
- Навык и справочник: `--ib` принимает серверную ИБ во всех описаниях
  параметров; сняты устаревшие ограничения «только файловые ИБ» и «только
  файловое хранилище».

## [0.12.2] — 2026-12-02

### Added

- `load-config` до запуска 1С сравнивает версию формата XML-выгрузки
  (атрибут `version` у `MetaDataObject` в `Configuration.xml`, в каталогах
  расширений при `--all-extensions` или в XML-файлах частичной загрузки) с
  версией платформы из пути к `1cv8`. Выгрузка 2.22 (8.5.4) на платформе
  8.5.1–8.5.3 и 2.21 (8.5.1) на 8.3 останавливается с подсказкой про
  `--platform` вместо ошибки 1С «Неизвестная версия формата». Неизвестные
  версии формата и платформы не проверяются (#33).

## [0.12.1] — 2026-12-02

### Fixed

- `dump-config --format` передаёт 1С `-Format Hierarchical` / `-Format Plain`:
  платформа 8.5.1 отклоняла `hierarchical` и `plain` в нижнем регистре
  («Недопустимое значение формата XML выгрузки»).
- Платформа 8.5.4+: плоский формат удалён, а `-Format` 1С молча пропускает
  (с `Plain` получалась иерархическая выгрузка с кодом 0). `--format plain`
  теперь отклоняется до запуска 1С с подсказкой про `--platform`,
  `--format hierarchical` не передаётся. Версия платформы берётся из пути
  к `1cv8` (каталог вида `8.5.4.2072`); если её нет в пути, `-Format`
  передаётся как раньше (#32).

## [0.12.0] — 2026-12-01

### Added

- Клиент-серверные ИБ. `--ib` принимает, кроме каталога файловой ИБ, запись
  `сервер/имя` (`localhost/base`, `srv:1541/base`) и строку соединения
  `Srvr=…;Ref=…;`; для них 1С запускается с `/S сервер/имя` вместо `/F`, а
  `--ib-user` / `--ib-password` / `--os-auth` встают сразу после `/S`.
  Запись `сервер/имя` считается каталогом, если такой каталог существует;
  `Srvr=…;Ref=…;` однозначна всегда. Журнал регистрации серверной ИБ
  (подсказка `run-epf`) не читается: он лежит на сервере 1С.
- `create-ib --type server`: `--server`, `--ref`, `--dbms` (по умолчанию
  PostgreSQL), `--db-server`, `--db-name` (по умолчанию как `--ref`),
  `--db-user`, `--db-password` (или `ONEC_OPS_DB_PASSWORD`), `--create-db`
  (`CrSQLDB=Y`), `--deny-scheduled-jobs` (`SchJobDn=Y`), `--cluster-user`,
  `--cluster-password` (или `ONEC_OPS_CLUSTER_PASSWORD`). Если базы данных в
  СУБД нет, а `--create-db` не указан, к ошибке 1С добавляется подсказка;
  код 0 без отметки «успешно завершено» в `/Out` тоже считается ошибкой.

### Fixed

- Сообщение о файловой ИБ без `1Cv8.1CD` показывает значение `--ib` в том
  виде, в каком оно задано, и подсказывает формы серверной ИБ.
- Пароли внутри строки соединения (`DBPwd=`, `SPwd=`, `Pwd=`) скрываются в журнале
  и в тексте `/Out` (CREATEINFOBASE повторяет там строку соединения).

### Removed

- Заглушка `create-ib --type server` с устаревшим текстом «запланирована в v0.3.1».

## [0.11.1] — 2026-11-27

### Fixed

- Путь к платформе по умолчанию больше не зашит на 8.5.1.1343 (#31). Если путь
  не задан через `--platform`, `ONEC_OPS_PLATFORM` или `platform` в конфиге,
  выбирается самая новая установленная версия в `/opt/1cv8/x86_64/`
  (Windows: `C:\Program Files\1cv8`); выбранная версия пишется в журнал.

## [0.11.0] — 2026-11-21

### Added

- Общий параметр `--os-auth` (экспериментально): вход в ИБ через аутентификацию ОС (`/WA+`
  сразу после `/F <ib>`) для всех команд с `--ib`. Нельзя сочетать с
  `--ib-user` / `--ib-password` (и устаревшими `--user` / `--password`
  GUI-команд); `ONEC_OPS_IB_USER` / `ONEC_OPS_IB_PASSWORD` при нём не
  используются; для `create-ib` — ошибка.
- `run-epf --os-auth` не требует `--ib-user` и не проверяет `conf.cfg`,
  как и запуск с `--ib-user`.
- Навык, README, справочник и troubleshooting: аутентификация ОС.
  Ограничение «`/WA` не поддержан» снято, OpenID по-прежнему не поддержан.
- Аутентификация ОС проверена только тестами с моками: вживую на Windows
  с доменом и на Linux (Kerberos) не проверялась.
- Серверное хранилище конфигурации: `repo-create`, `repo-bind`, `repo-update`
  и `repo-add-user` принимают в `--storage` адрес `tcp://сервер[:порт]/имя`
  (`crserver`) или `http://` / `https://`. Адрес передаётся в
  `/ConfigurationRepositoryF` как есть, проверки каталога для него пропускаются;
  адрес без сервера или имени хранилища — ошибка до запуска 1С. Проверено
  вживую на crserver 8.5.1.1529 по tcp:// и через веб-публикацию http://.

- `repo-unbind` — отключить базу от хранилища (`/ConfigurationRepositoryUnbindCfg`,
  `--force` → `-force`); адрес хранилища не нужен.
- `repo-delete` — удалить файловое хранилище (каталог с `1cv8ddb.1CD`) после
  подтверждения или с `--yes`; 1С не запускается. Для адреса сервера — ошибка
  с подсказкой: у 1С и crserver нет команды удаления хранилища.


### Fixed

- `repo-bind --force` больше не падает с «Конфигурация не пустая!» на непустой
  базе (#27): ключи `-forceBindAlreadyBindedUser -forceReplaceCfg` стояли после
  `/ConfigurationRepositoryP` и игнорировались 1С. Теперь
  `/ConfigurationRepositoryBindCfg` и `/ConfigurationRepositoryUpdateCfg` идут
  последними, сразу со своими ключами (для `repo-update` — `-v`, `-force`).

## [0.10.0] — 2026-11-18

### Added

- `run-epf` — выполнить внешнюю обработку в режиме 1С:Предприятие (`/Execute`)
  и дождаться завершения клиента. На Linux без `DISPLAY` — через `xvfb-run`.
  Сообщения обработки (`Сообщить()`, файл `/Out`) выводятся в stdout, `--param`
  (синоним `--c`) передаётся в `/C`. Таймаут по умолчанию 120 с.
- При таймауте `run-epf` добавляет к ошибке подсказку о возможных окнах
  («Предупреждение безопасности», окно ошибки, нет `ЗавершитьРаботуСистемы`)
  и ошибки из журнала регистрации базы (`1Cv8Log/*.lgp`) с момента запуска.
- `run-epf` без `--ib-user` читает `DisableUnsafeActionProtection` в
  `conf.cfg` платформы. Если защита для базы не отключена, команда сразу
  завершается с инструкцией и готовой строкой для `conf.cfg`, не дожидаясь
  таймаута. `--skip-protection-check` отключает проверку.
- Навык и справочник: раздел о `run-epf`, шаблон модуля обработки,
  неполадки «run-epf не завершается» и «Предупреждение безопасности».

## [0.9.5] — 2026-11-18

### Added

- `install-skill --agent opencode`: `~/.config/opencode/skills/onec-ops`, в
  проекте — `.opencode/skills/onec-ops`; opencode определяется по наличию
  `~/.config/opencode`.
- README: раздел «opencode», агент в списках поддерживаемых.
- README и troubleshooting: переход со старой установки из GitHub
  (`No module named 'scripts'`) и `pipx ensurepath`, если `onec-ops` не в PATH.

## [0.9.4] — 2026-11-18

### Fixed

- `create-ib` на Windows: строка соединения `File="<путь>"` доходит до 1С без
  экранирования кавычек (раньше 1С отвечала «Неверные или отсутствующие
  параметры соединения»).
- Документация: путь конфига на Windows —
  `%LOCALAPPDATA%\onec-ops\onec-ops\config.toml`.

### Added

- Фактический путь конфига: в `--help` у `--config`, в журнале `--dry-run` и в
  ошибке «Платформа 1С не найдена» (с отметкой, найден ли файл).

## [0.9.3] — 2026-11-18

### Added

- Публикация в PyPI: `pipx install onec-ops`. Workflow `publish.yml` публикует
  по тегу `vX.Y.Z` через Trusted Publishing и проверяет, что тег совпадает с версией.
- `onec-ops install-skill`: копирует навык из пакета агентам (Claude Code, Codex,
  Kimi Code, `~/.agents`), `--project`, `--target`, `--dry-run`; `--check`
  показывает устаревшие копии.
- `onec-ops --version` и запуск `python -m onec_ops`.
- CI: задача `package` собирает wheel, проверяет состав и `install-skill`
  на Linux и Windows.

### Changed

- Пакет `scripts` переименован в `onec_ops`, модуль CLI — `onec_ops/cli.py`.
- Сборка через hatchling, навык входит в wheel как `onec_ops/skill/`.
- Данные автора и ссылки проекта в `pyproject.toml`.
- README и CONTRIBUTING: установка из PyPI, навык через `install-skill`.

### Removed

- Запуск файлом `python scripts/onec_ops.py`: используйте `onec-ops` или
  `python -m onec_ops`.

## [0.9.2] — 2026-11-16

### Added

- README: установка навыка в Kimi Code (`~/.kimi-code/skills/`, `~/.agents/skills/`,
  каталог проекта) и вызов `/skill:onec-ops`.

### Changed

- README: проверка актуальности копий навыка охватывает все каталоги агентов.

## [0.9.1] — 2026-11-16

### Fixed

- `description` в `SKILL.md` взят в кавычки: «: » в описании больше не ломает
  разбор YAML (`quick_validate.py`: `mapping values are not allowed here`).
- Тест навыка проверяет, что значения frontmatter с «: » или « #» взяты в кавычки.

## [0.9.0] — 2026-11-06

### Added

- CI на Linux и Windows, Python 3.11–3.14, с проверкой формата и запуска CLI.
  Запускается и на пуш в `release/**`. Упавшие тесты видны аннотацией.
- Порог покрытия 90%, точная версия Ruff, `.pre-commit-config.yaml`,
  `.git-blame-ignore-revs`, `CONTRIBUTING.md`.

### Fixed

- `onec-ops --help` больше не падает с `UnicodeEncodeError`, если в кодировке вывода
  нет кириллицы, например при выводе в канал на Windows.

### Changed

- Код отформатирован через `ruff format`.
- Всего 572 теста, покрытие 98%.

## [0.8.4] — 2026-11-06

### Added

- Команды `check-modules` и `check-config`. По умолчанию проверяются все пять
  режимов: `/CheckModules` без режимов пропускает ошибки и возвращает 0. Замечания
  (код 1С 101) дают код 1 и строку «Найдены замечания 1С:».
- Частичная выгрузка `dump-config --object | --list-file` и загрузка
  `load-config --file | --list-file`. Пустой список и сочетание с `--all-extensions`
  отклоняются до запуска 1С.
- 65 новых проверок; всего 571 тест, покрытие 98%.

### Fixed

- `create-ib` создаёт базу по пути с пробелом. Путь с двойной кавычкой отклоняется
  понятным сообщением.

## [0.8.3] — 2026-10-24

### Fixed

- Пустой или состоящий из пробелов `--extension` отклоняется в командах
  `dump-config`, `load-config`, `dump-cf` и `load-cf`, вместо молчаливого выбора
  основной конфигурации или передачи пустого имени платформе.
- Относительный путь к платформе из CLI, окружения или TOML приводится
  к абсолютному: `--platform ./1cv8` больше не ищет файл через `PATH`.
- Каталог больше не принимается за исполняемый файл платформы, в том числе
  при `--dry-run`.
- Ошибки открытия журнала и подготовки каталога новой ИБ выводятся
  понятным сообщением с кодом 1 вместо Python traceback.

### Added

- 19 регрессионных проверок валидации аргументов, путей платформы и файловых
  ошибок; всего 506 тестов, покрытие 98%.

## [0.8.2] — 2026-10-23

### Fixed

- `load-config --all-extensions` принимает каталог, созданный
  `dump-config --all-extensions`: `Configuration.xml` находится в подкаталогах
  расширений и больше не требуется в корне.
- Ошибки чтения и разбора TOML-конфига, а также неверный тип `platform`
  выводятся с путём файла и кодом 1 вместо Python traceback.

### Changed

- Версия Python-пакета синхронизирована с релизом: `0.8.2`.

### Added

- 8 регрессионных проверок загрузки всех расширений и некорректного конфига;
  всего 487 тестов, покрытие 98%.

## [0.8.1] — 2026-10-23

### Fixed

- При таймауте и Ctrl+C оставались работать `1cv8` и `Xvfb` (убивалась только
  обёртка `xvfb-run`), зависший `1cv8` держал ИБ. Теперь 1С запускается в своей
  группе процессов, и завершается вся группа.
- Ошибка запуска платформы (`OSError`) выводилась трейсбеком — теперь
  «Не удалось запустить 1С: …».
- README и `references/commands.md` обещали `.cfu` в несуществующем релизе v0.2.4.

### Added

- Тесты выбора платформы: `--platform` → `ONEC_OPS_PLATFORM` → конфиг → по умолчанию.

## [0.7.0] — 2026-10-23

Выпущен после 0.8.0.

### Added

- Команда `update-db` — применение загруженной конфигурации к БД (`/UpdateDBCfg`):
  `--extension` / `--all-extensions`, `--dynamic` / `--no-dynamic`, `--warnings-as-errors`.
- Skill: `update-db` в списке разрушающих команд; после `repo-bind` / `repo-update` —
  `update-db`; сценарий «Изменения из хранилища в БД».

## [0.8.0] — 2026-10-23

### Changed

- `SKILL.md` переписан: `description` со всеми группами операций, правила
  безопасности для агента, коды возврата, таблица всех команд с `--ib`.
- Пакет навыка самодостаточен: ссылки только на `references/`.
- `references/commands.md`: оглавление, общие параметры, коды возврата.
- `references/troubleshooting.md`: оглавление и разделы о платформе,
  дисплее, таймауте, подтверждении, расширениях.
- README: установка навыка в Claude Code и Codex, обновление копий,
  установка утилиты через pipx из GitHub.

### Added

- `references/workflows.md` — типовые сценарии.
- `tests/test_skill.py` — проверка дрейфа между CLI и навыком.

### Fixed

- `create-ib --force --dry-run` удалял существующую ИБ: dry-run больше не удаляет каталог.
- Сообщение о `--type server` ссылалось на несуществующий релиз v0.1.1.

## [0.6.0] — 2026-10-23

### Added

- Команда `list-extensions` — список расширений ИБ в stdout.
- Команда `check-extension` — проверка, можно ли применить расширение.
- Команда `delete-extension` — удаление расширения с подтверждением (`--yes` для CI).
- `run_1c` возвращает текст `/Out` (`OneCCompletedProcess.out_text`).

## [0.5.3] — 2026-10-23

### Added

- Общие параметры `--ib-user` / `--ib-password` — пользователь ИБ (`/N`, `/P`)
  для всех команд с `--ib`, включая пакетные.
- Переменные окружения `ONEC_OPS_IB_USER` / `ONEC_OPS_IB_PASSWORD`.

### Deprecated

- `--user` / `--password` у `open-designer` и `open-enterprise` — используйте
  `--ib-user` / `--ib-password`.

## [0.5.2] — 2026-10-22

### Added

- Сообщения 1С из `/Out` в журнале и в тексте ошибки CLI: пакетные `DESIGNER`/`CREATEINFOBASE`
  получают `/Out <временный файл>` (UTF-8 с BOM), файл удаляется после запуска.

## [0.5.1] — 2026-10-22

### Added

- Команда `repo-add-user` — добавление пользователя в хранилище конфигурации.
- Опции: `--rights`, `--password`, `--restore-deleted`.
- Маскирование пароля `-Pwd` в журнале команды.

## [0.5.0] — 2026-10-20

### Added

- Команда `repo-create` — создание хранилища конфигурации.
- Команда `repo-bind` — подключение базы к хранилищу.
- Команда `repo-update` — обновление из хранилища.

### Known Limitations

- Только файловое хранилище (без `crserver`, tcp://, http://).
- Один пользователь хранилища = одна база (`repo-add-user` — v0.5.1).

## [0.4.0] — 2026-10-19

### Added

- Команда `dump-dt` — выгрузка базы в .dt.
- Команда `restore-dt` — восстановление базы из .dt.
- Опции: --force, --yes для безопасного восстановления.

## [0.3.0] — 2026-10-11

### Added

- Команда `dump-epf` — разборка внешней обработки/отчёта .epf/.erf в XML.
- Команда `load-epf` — сборка внешней обработки/отчёта .epf/.erf из XML.

## [0.2.3] — 2026-10-10

### Added

- Команда `open-designer` — открыть Конфигуратор 1С.
- Команда `open-enterprise` — открыть клиент 1С.
- Опции: `--user`, `--password`, `--no-wait`.
- Для `open-enterprise`: `--execute`, `--c`.
- Проверки DISPLAY через xdpyinfo и признака sandbox Codex; запуск через Popen.

## [0.2.2] — 2026-10-06

### Changed

- `dump-cf` и `load-cf` работают с конфигурацией `.cf` и расширениями `.cfe` через `--extension`.
- Для `.cfe` требуется `--extension`; для `.cf` эта опция запрещена. Другие суффиксы вызывают WARNING.
- Исправлена семантика форматов: `.cfu` — обновление конфигурации, `.cfe` — расширение.

### Removed

- Команды `dump-cfu` и `load-cfu`, их действия и тесты.

## [0.2.1] — 2026-10-06

### Added

- Команда `dump-cf` — выгрузка конфигурации в .cf.
- Команда `load-cf` — загрузка конфигурации из .cf.
- Команда `dump-cfu` — выгрузка расширения в .cfu.
- Команда `load-cfu` — загрузка расширения из .cfu.

## [0.2.0] — 2026-10-06

### Added

- Команда `dump-config` — выгрузка конфигурации в XML.
- Команда `load-config` — загрузка конфигурации из XML.
- Опции `--format`, `--extension`, `--all-extensions`, `--update-db-cfg`.
- Общий параметр `--ib` и проверка существующей файловой ИБ.

## [0.1.0] — 2026-10-03

### Added

- Кроссплатформенный runner (Linux DISPLAY/xvfb-run, Windows direct).
- Команда `create-ib --type file` — создание файловой ИБ.
- Безопасный `--force` с интерактивным подтверждением Y/n.
- Флаг `--yes` для неинтерактивной среды (CI).
- Проверка окружения: DISPLAY, xvfb-run, платформа 1С.
- Таймаут 600 с, UTF-8-декодирование, маскирование паролей.
- `xvfb-run -a -s "-nolisten unix"` для работы без прав root.
- Agent Skill: SKILL.md, agents/openai.yaml, references/commands.md.
- Установка через pipx как глобальная команда `onec-ops`.
- 20 unit-тестов, покрытие 73%.

### Known Limitations

- Codex в sandbox-режиме не может запускать 1С (X11 заблокирован).
  Решение: `sandbox_mode = "danger-full-access"` в `~/.codex/config.toml`.
- `create-ib --type server` — заглушка (v0.1.1 отложен).

[Unreleased]: https://github.com/guesto/onec-ops/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/guesto/onec-ops/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/guesto/onec-ops/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/guesto/onec-ops/compare/v1.0.0rc1...v1.0.0
[1.0.0rc1]: https://github.com/guesto/onec-ops/compare/v0.13.0...v1.0.0rc1
[0.13.0]: https://github.com/guesto/onec-ops/compare/v0.12.2...v0.13.0
[0.12.2]: https://github.com/guesto/onec-ops/compare/v0.12.1...v0.12.2
[0.12.1]: https://github.com/guesto/onec-ops/compare/v0.12.0...v0.12.1
[0.12.0]: https://github.com/guesto/onec-ops/compare/v0.11.1...v0.12.0
[0.11.1]: https://github.com/guesto/onec-ops/compare/v0.11.0...v0.11.1
[0.11.0]: https://github.com/guesto/onec-ops/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/guesto/onec-ops/compare/v0.9.5...v0.10.0
[0.9.5]: https://github.com/guesto/onec-ops/compare/v0.9.4...v0.9.5
[0.9.4]: https://github.com/guesto/onec-ops/compare/v0.9.3...v0.9.4
[0.9.3]: https://github.com/guesto/onec-ops/compare/v0.9.2...v0.9.3
[0.9.2]: https://github.com/guesto/onec-ops/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/guesto/onec-ops/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/guesto/onec-ops/compare/v0.8.4...v0.9.0
[0.8.4]: https://github.com/guesto/onec-ops/compare/v0.8.3...v0.8.4
[0.8.3]: https://github.com/guesto/onec-ops/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/guesto/onec-ops/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/guesto/onec-ops/compare/v0.7.0...v0.8.1
[0.7.0]: https://github.com/guesto/onec-ops/compare/v0.8.0...v0.7.0
[0.8.0]: https://github.com/guesto/onec-ops/compare/v0.6.0...v0.8.0
[0.6.0]: https://github.com/guesto/onec-ops/compare/v0.5.3...v0.6.0
[0.5.3]: https://github.com/guesto/onec-ops/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/guesto/onec-ops/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/guesto/onec-ops/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/guesto/onec-ops/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/guesto/onec-ops/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/guesto/onec-ops/compare/v0.2.3...v0.3.0
[0.2.3]: https://github.com/guesto/onec-ops/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/guesto/onec-ops/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/guesto/onec-ops/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/guesto/onec-ops/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/guesto/onec-ops/releases/tag/v0.1.0
