# Живые тесты на настоящей 1С

Обычные тесты мокают запуск 1С. Здесь onec-ops запускается как отдельный
процесс на настоящей платформе: создаёт файловые базы во временном каталоге
и проходит пакетные команды. По умолчанию выключены — в CI и при обычном
`pytest` все тесты каталога пропускаются.

## Запуск

```bash
# все версии из /opt/1cv8/x86_64 (Windows: C:\Program Files\1cv8)
ONEC_OPS_LIVE_PLATFORMS=auto pytest tests/live --no-cov -rs

# конкретные платформы (разделитель — «:» в Linux, «;» в Windows)
ONEC_OPS_LIVE_PLATFORMS=/opt/1cv8/x86_64/8.3.27.1859/1cv8:/opt/1cv8/x86_64/8.5.4.2072/1cv8 \
  pytest tests/live --no-cov -rs
```

PowerShell:

```powershell
$env:ONEC_OPS_LIVE_PLATFORMS = "auto"
$env:ONEC_OPS_LIVE_REPORT = "$HOME\onec-ops-live.md"
pytest tests/live --no-cov -rs
```

`--no-cov` обязателен: onec-ops работает в отдельном процессе, и порог
покрытия на этом наборе не выполняется.

В конце печатается таблица «шаг × платформа»: `PASS`, `FAIL`, `SKIP`,
`KNOWN` (известная ошибка платформы, например `load-cf` на 8.5.4.2072 под
Linux).

## Переменные

| Переменная | Что задаёт |
| --- | --- |
| `ONEC_OPS_LIVE_PLATFORMS` | Пути к `1cv8` через `os.pathsep` или `auto`. Без неё тесты пропускаются |
| `ONEC_OPS_LIVE_WORKDIR` | Где создавать базы (по умолчанию временный каталог pytest). Журналы команд — `<каталог>/onec-ops-live-*/test_platforms/<версия>/logs/` |
| `ONEC_OPS_LIVE_REPORT` | Куда записать таблицу в Markdown |
| `ONEC_OPS_LIVE_ASSETS` | Каталог с `test.cfe` и `check.epf`. Без него шаги расширений и обработок — SKIP |
| `ONEC_OPS_LIVE_EXTENSION` | Имя расширения в `test.cfe` (по умолчанию `OnecOpsTest`) |
| `ONEC_OPS_LIVE_EPF_EXPECT` | Строка, которую `check.epf` выводит через `Сообщить()` (по умолчанию `onec-ops OK`) |

## Тестовые файлы

Сохраните их в самой старой проверяемой платформе (8.3.27), чтобы они
открывались на всех:

- `test.cfe` — простое расширение с именем из `ONEC_OPS_LIVE_EXTENSION`;
- `check.epf` — обработка, которая при открытии вызывает
  `Сообщить("onec-ops OK " + ПараметрЗапуска)` и `ЗавершитьРаботуСистемы(Ложь)`.

## run-epf

Без пользователя ИБ клиент показывает окно «Предупреждение безопасности», и
`run-epf` сразу отказывается (шаг будет SKIP). Чтобы шаг прошёл, разрешите
опасные действия только для тестовых баз — в `conf.cfg` каждой платформы
(`/opt/1cv8/x86_64/<версия>/conf/conf.cfg`,
`C:\Program Files\1cv8\<версия>\bin\conf\conf.cfg`) добавьте строку:

```text
DisableUnsafeActionProtection=.*onec-ops-live.*
```

Все тестовые базы лежат в каталоге, в имени которого есть `onec-ops-live`.

## Что проверяется

`test_platforms.py` по порядку, для каждой платформы: `create-ib` (в том числе
путь с пробелом и `--force`), `--dry-run`, `dump-config` / `load-config`,
`--format plain` (на 8.5.4 — отказ), `check-modules`, `check-config`,
`update-db`, `dump-cf` / `load-cf`, `dump-dt` / `restore-dt`, расширения,
`dump-epf` / `load-epf` / `run-epf`, файловое хранилище от `repo-create` до
`repo-delete`. Если шаг не прошёл, зависящие от него пропускаются.

`test_xml_cross.py`: XML-выгрузка каждой платформы загружается на каждой
другой. Старая выгрузка на новой платформе должна загрузиться, новая на
старой — получить отказ onec-ops до запуска 1С.

GUI-команды (`open-designer`, `open-enterprise`) здесь не проверяются.
