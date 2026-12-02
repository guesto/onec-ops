"""Живые тесты на настоящей платформе 1С.

По умолчанию выключены: без ONEC_OPS_LIVE_PLATFORMS все тесты каталога
пропускаются, и обычный ``pytest`` (CI) их не запускает. Как включить —
tests/live/README.md.
"""

from __future__ import annotations

import os
import platform as py_platform
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pytest

from onec_ops.lib.config import find_latest_platform, platform_version

ENV_PLATFORMS = "ONEC_OPS_LIVE_PLATFORMS"
ENV_WORKDIR = "ONEC_OPS_LIVE_WORKDIR"
ENV_ASSETS = "ONEC_OPS_LIVE_ASSETS"
ENV_EXTENSION = "ONEC_OPS_LIVE_EXTENSION"
ENV_EPF_EXPECT = "ONEC_OPS_LIVE_EPF_EXPECT"
ENV_REPORT = "ONEC_OPS_LIVE_REPORT"
COMMAND_TIMEOUT = 1800

LIVE_DIR = Path(__file__).parent
_VERSION_DIR = re.compile(r"\d+\.\d+\.\d+\.\d+")


def _installed_platforms() -> list[Path]:
    """Все версии в стандартном каталоге установки (для значения ``auto``)."""
    try:
        latest = find_latest_platform()
    except Exception:  # noqa: BLE001 — платформ нет вообще
        return []
    version_dir = next(p for p in latest.parents if _VERSION_DIR.fullmatch(p.name))
    relative = latest.relative_to(version_dir)
    found = [
        child / relative
        for child in version_dir.parent.iterdir()
        if _VERSION_DIR.fullmatch(child.name) and (child / relative).is_file()
    ]
    return sorted(found, key=lambda p: platform_version(p) or ())


def live_platforms() -> list[Path]:
    """Платформы из ONEC_OPS_LIVE_PLATFORMS (через os.pathsep) или ``auto``."""
    value = os.environ.get(ENV_PLATFORMS, "").strip()
    if not value:
        return []
    if value.lower() == "auto":
        return _installed_platforms()
    return [Path(item).expanduser() for item in value.split(os.pathsep) if item.strip()]


def platform_id(path: Path) -> str:
    version = platform_version(path)
    return ".".join(map(str, version)) if version else path.parent.name


@dataclass
class Workspace:
    """Каталоги и состояние прогона одной платформы."""

    platform: Path
    version: tuple[int, ...]
    root: Path
    logs: Path
    done: set[str] = field(default_factory=set)

    @property
    def ib(self) -> Path:
        return self.root / "ib"

    @property
    def ib2(self) -> Path:
        return self.root / "ib2"

    def require(self, *steps: str) -> None:
        """Пропускает тест, если не прошёл шаг, от которого он зависит."""
        missing = [step for step in steps if step not in self.done]
        if missing:
            pytest.skip(f"не прошёл шаг: {', '.join(missing)}")

    def run(self, step: str, *args: str, timeout: int = COMMAND_TIMEOUT) -> Result:
        """Запускает onec-ops с этой платформой; журнал — logs/<шаг>.log."""
        log_file = self.logs / f"{step}.log"
        command = [
            sys.executable,
            "-m",
            "onec_ops",
            "--platform",
            str(self.platform),
            "--log-level",
            "DEBUG",
            "--log-file",
            str(log_file),
            *args,
        ]
        return run_command(command, timeout=timeout)


@dataclass
class Result:
    command: list[str]
    returncode: int
    stdout: str
    stderr: str
    seconds: float

    @property
    def output(self) -> str:
        return self.stdout + self.stderr

    def explain(self) -> str:
        tail = "\n".join(self.output.splitlines()[-30:])
        return f"$ {' '.join(self.command[2:])}\nкод {self.returncode}\n{tail}"


def run_command(command: list[str], timeout: int = COMMAND_TIMEOUT) -> Result:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    for name in ("ONEC_OPS_PLATFORM", "ONEC_OPS_IB_USER", "ONEC_OPS_IB_PASSWORD"):
        env.pop(name, None)
    started = time.monotonic()
    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        check=False,
    )
    return Result(
        command,
        completed.returncode,
        completed.stdout,
        completed.stderr,
        time.monotonic() - started,
    )


def pytest_collection_modifyitems(config, items):
    if live_platforms():
        return
    skip = pytest.mark.skip(reason=f"живые тесты выключены: задайте {ENV_PLATFORMS}")
    for item in items:
        if LIVE_DIR in Path(str(item.fspath)).parents:
            item.add_marker(skip)


def pytest_generate_tests(metafunc):
    if "platform_path" not in metafunc.fixturenames:
        return
    platforms = live_platforms()
    if not platforms:
        metafunc.parametrize(
            "platform_path",
            [pytest.param(None, marks=pytest.mark.skip(reason="нет платформ"))],
            scope="module",
        )
        return
    metafunc.parametrize(
        "platform_path", platforms, ids=[platform_id(p) for p in platforms], scope="module"
    )


@pytest.fixture(scope="session")
def live_root(tmp_path_factory) -> Path:
    """Корень прогона. В пути есть «onec-ops-live» — для conf.cfg (run-epf)."""
    configured = os.environ.get(ENV_WORKDIR)
    if configured:
        stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
        root = Path(configured).expanduser() / f"onec-ops-live-{stamp}"
        root.mkdir(parents=True)
        return root
    return tmp_path_factory.mktemp("onec-ops-live")


@pytest.fixture(scope="module")
def ws(platform_path: Path, live_root: Path, request) -> Workspace:
    if not platform_path.is_file():
        pytest.skip(f"платформа не найдена: {platform_path}")
    name = platform_id(platform_path)
    module = Path(str(request.fspath)).stem
    root = live_root / module / name
    logs = root / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    workspace = Workspace(platform_path, platform_version(platform_path) or (), root, logs)
    return workspace


@pytest.fixture(scope="session")
def assets() -> Path | None:
    """Тестовые файлы: ONEC_OPS_LIVE_ASSETS или эталонный набор tests/live/data."""
    value = os.environ.get(ENV_ASSETS)
    return Path(value).expanduser() if value else LIVE_DIR / "data"


def asset(assets: Path | None, name: str) -> Path:
    if assets is None:
        pytest.skip(f"нет тестовых файлов: задайте {ENV_ASSETS}")
    path = assets / name
    if not path.is_file():
        pytest.skip(f"нет файла {path}")
    return path


# --- Сводная таблица «шаг × платформа» ---------------------------------------

_RESULTS_KEY = pytest.StashKey[dict]()
_LABEL = {"passed": "PASS", "failed": "FAIL", "skipped": "SKIP", "xfailed": "KNOWN"}


def _step_and_platform(item) -> tuple[str, str] | None:
    callspec = getattr(item, "callspec", None)
    if callspec is None or callspec.params.get("platform_path") is None:
        return None
    module = Path(str(item.fspath)).stem.removeprefix("test_")
    step = f"{module}: {item.originalname.removeprefix('test_')}"
    source = callspec.params.get("source")
    if source is not None:
        step += f" ← {platform_id(source)}"
    return step, platform_id(callspec.params["platform_path"])


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    key = _step_and_platform(item)
    if key is None or LIVE_DIR not in Path(str(item.fspath)).parents:
        return
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        if hasattr(report, "wasxfail"):
            label = "KNOWN"
        else:
            label = _LABEL.get(report.outcome, report.outcome)
        results = item.config.stash.setdefault(_RESULTS_KEY, {})
        results[key] = label


def _report_markdown(config) -> str | None:
    results: dict = config.stash.get(_RESULTS_KEY, {})
    if not results:
        return None
    steps = list(dict.fromkeys(step for step, _ in results))
    platforms = sorted(
        {name for _, name in results},
        key=lambda name: [int(x) if x.isdigit() else 0 for x in name.split(".")],
    )
    lines = [
        "# onec-ops: живые тесты",
        "",
        f"- Дата: {datetime.now().astimezone():%Y-%m-%d %H:%M}",
        f"- ОС: {py_platform.platform()}",
        f"- Python: {py_platform.python_version()}",
        f"- onec-ops: {_onec_ops_version()}",
        f"- DISPLAY: {os.environ.get('DISPLAY') or 'нет'}",
        "",
        "| Шаг | " + " | ".join(platforms) + " |",
        "| --- |" + " --- |" * len(platforms),
    ]
    for step in steps:
        cells = [results.get((step, name), "—") for name in platforms]
        lines.append(f"| {step} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def _onec_ops_version() -> str:
    """Версия так, как её видит запускаемый onec-ops (не из каталога репозитория:
    там может лежать устаревший onec_ops.egg-info)."""
    result = subprocess.run(
        [sys.executable, "-m", "onec_ops", "--version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=Path.home(),
        check=False,
    )
    return result.stdout.strip() or "неизвестна"


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    text = _report_markdown(config)
    if text is None:
        return
    target = os.environ.get(ENV_REPORT)
    if target:
        Path(target).expanduser().write_text(text, encoding="utf-8")
    terminalreporter.write_sep("=", "onec-ops: шаг × платформа")
    terminalreporter.write_line(text)
    if target:
        terminalreporter.write_line(f"Отчёт: {target}")
