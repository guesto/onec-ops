# onec-ops 1.1.0

Новые команды и опции платформы 8.5.4 — закрыт эпик «Поддержка платформы
8.5.4» ([#30](https://github.com/guesto/onec-ops/issues/30), issue #35–#38).
Интерфейс 1.0.0 не менялся: только добавления.

## Новое

- **`checksum`** — контрольная сумма `.cf`/`.cfe` через
  `ibcmd config checksum` без информационной базы
  ([#37](https://github.com/guesto/onec-ops/issues/37)). Платформа 8.5.4+.
- **`dump-config --jobs N`** — многопоточная выгрузка XML (`-JobsCount`
  без `-Server`) ([#35](https://github.com/guesto/onec-ops/issues/35)).
  Платформа 8.5.4+.
- **`open-enterprise` и `run-epf`: `--disable-extension NAME` и
  `--disable-all-extensions`** — запуск клиента без расширений, ключ
  `/DisableExtensions` ([#36](https://github.com/guesto/onec-ops/issues/36)).
  Ключ принят платформами 8.3.27, 8.5.1 и 8.5.4 (проверено вживую).
- **`unpack-cf` и `build-cf`** — конвертация XML ↔ `.cf`/`.cfe` без
  информационной базы через `ibcmd config export/import`
  ([#38](https://github.com/guesto/onec-ops/issues/38)). Платформа 8.5.4+.

## Поведение

- На платформах до 8.5.4 команды `checksum`, `unpack-cf` и `build-cf`
  отказывают до запуска с подсказкой указать `--platform`; `dump-config
  --jobs` — аналогично, с текстом ответа платформы.
- Найдена ошибка платформы: `ibcmd config checksum` падает с
  ошибкой сегментирования на `.epf`/`.erf` в 8.5.4 под Linux
  (8.5.4.2072); на `.cf`/`.cfe` работает. onec-ops сообщает об этом как об
  ошибке платформы.

## Проверка

- Unit-тесты (Linux, Windows в CI): 946 passed, покрытие ~98%.
- Живые тесты на Linux (2026-12-17): 8.3.27.2490, 8.5.1.1621, 8.5.4.2072 —
  новые шаги PASS на всех платформах (на до-8.5.4 — корректные отказы).
- Живые тесты на Windows 11 (2026-12-17, повторный прогон): 8.3.27.2490,
  8.5.1.1621, 8.5.4.2072 — **111 passed, 9 skipped**: все шаги PASS,
  кроме `run-epf` (SKIP — защита от опасных действий не отключена на стенде).

Полный список изменений: [CHANGELOG.md](CHANGELOG.md), ТЗ:
[docs/v1.1.0.md](docs/v1.1.0.md).
