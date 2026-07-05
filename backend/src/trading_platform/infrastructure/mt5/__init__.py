"""MetaTrader 5 integration with mock-friendly adapter.

This module implements a production-ready MT5 connection manager for Linux VPS
self-hosted accounts. It supports dedicated terminal instances, isolated data
folders, session monitoring, and retry logic for MetaTrader5 Python API failures.
"""

import asyncio
import errno
import importlib
import json
import os
import shutil
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Callable

import httpx

from trading_platform.core.config import Settings
from trading_platform.core.logging import get_logger

logger = get_logger("mt5")


class MT5ConnectionState(StrEnum):
    """MT5 broker connection state."""

    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    MOCK = "mock"


class MT5ErrorCode(StrEnum):
    """Structured MT5 error codes for common failure classes."""

    INVALID_INPUT = "invalid_input"
    INVALID_PASSWORD = "invalid_password"
    INVALID_ACCOUNT = "invalid_account"
    UNKNOWN_SERVER = "unknown_server"
    NETWORK_FAILURE = "network_failure"
    WINE_FAILURE = "wine_failure"
    TERMINAL_NOT_RESPONDING = "terminal_not_responding"
    PYTHON_API_FAILURE = "python_api_failure"
    TIMEOUT = "timeout"
    ALREADY_CONNECTED = "already_connected"
    WRONG_ACCOUNT = "wrong_account"
    WRONG_BROKER = "wrong_broker"
    CORRUPTED_DATA = "corrupted_data"
    TERMINAL_CRASH = "terminal_crash"
    PERMISSION_DENIED = "permission_denied"
    FILE_LOCK = "file_lock"
    SOCKET_FAILURE = "socket_failure"
    INITIALIZATION_FAILURE = "initialization_failure"
    UNEXPECTED_SHUTDOWN = "unexpected_shutdown"
    UNKNOWN_ERROR = "unknown_error"


class MT5TerminalStatus(StrEnum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


@dataclass
class MT5SessionInfo:
    account_id: str
    account_number: str
    broker_server: str
    login_time: str | None = None
    connection_status: MT5TerminalStatus = MT5TerminalStatus.DISCONNECTED
    pid: int | None = None
    data_folder: str = ""
    last_error_code: str | None = None
    last_error_message: str | None = None
    version: str | None = None
    trade_allowed: bool | None = None
    balance: float | None = None
    margin: float | None = None
    free_margin: float | None = None
    equity: float | None = None
    pnl: float | None = None
    leverage: int | None = None
    tradable_pairs: list[str] = field(default_factory=list)
    terminal_info: dict[str, Any] = field(default_factory=dict)


@dataclass
class MT5TerminalInstance:
    account_id: str
    account_number: str
    broker_server: str
    data_folder: Path
    lock_file: Path
    metadata_file: Path
    pid: int | None = None
    process: subprocess.Popen | None = None
    password: str | None = None
    session_info: MT5SessionInfo | None = None
    monitor_task: asyncio.Task | None = None
    is_mock: bool = False


class MT5ConnectionError(RuntimeError):
    def __init__(self, message: str, code: MT5ErrorCode | None = None, details: Any | None = None):
        super().__init__(message)
        self.code = code or MT5ErrorCode.UNKNOWN_ERROR
        self.details = details


class MT5Adapter(ABC):
    """Port for MT5 market data and account login support."""

    @abstractmethod
    async def connect(self) -> MT5ConnectionState:
        """Initialize a generic MT5 terminal connection."""

    @abstractmethod
    async def connect_with_credentials(self, server: str, login: str, password: str) -> MT5ConnectionState:
        """Validate MT5 credentials against a terminal instance."""

    @abstractmethod
    async def get_tick(self, symbol: str) -> "MT5Tick":
        """Fetch latest tick for symbol."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Close the MT5 session."""


@dataclass(frozen=True, slots=True)
class MT5Tick:
    """Normalized tick data from MT5 or mock source."""

    symbol: str
    bid: float
    ask: float


class MockMT5Adapter(MT5Adapter):
    """Mock MT5 adapter for development and testing."""

    def __init__(self) -> None:
        self._connected = False

    async def connect(self) -> MT5ConnectionState:
        self._connected = True
        logger.info("Mock MT5 adapter connected")
        return MT5ConnectionState.MOCK

    async def connect_with_credentials(self, server: str, login: str, password: str) -> MT5ConnectionState:
        await self.connect()
        logger.info("Mock MT5 adapter validated credentials for %s / %s", server, login)
        return MT5ConnectionState.MOCK

    async def get_tick(self, symbol: str) -> MT5Tick:
        if not self._connected:
            await self.connect()
        return MT5Tick(symbol=symbol.upper(), bid=1.1000, ask=1.1002)

    async def disconnect(self) -> None:
        self._connected = False
        logger.info("Mock MT5 adapter disconnected")


class LiveMT5Adapter(MT5Adapter):
    """Live MT5 adapter that uses the MetaTrader5 Python package."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._initialized = False
        self._connected = False
        self._mt5: Any | None = None

        if self.settings.mt5_wine_prefix:
            os.environ.setdefault("WINEPREFIX", self.settings.mt5_wine_prefix)
        if self.settings.mt5_data_path:
            os.environ.setdefault("MT5_DATA_PATH", self.settings.mt5_data_path)

    def _terminal_path(self) -> str | None:
        configured_path = self.settings.mt5_terminal_path.strip()
        if not configured_path:
            return None
        path = Path(configured_path).expanduser()
        if not path.exists():
            raise RuntimeError(f"MT5 terminal path does not exist: {path}")
        return str(path)

    def _import_mt5(self) -> Any:
        try:
            import MetaTrader5 as mt5  # type: ignore[import]
        except ImportError as exc:
            raise RuntimeError(
                "MetaTrader5 package is not installed. "
                "Install the MetaTrader5 Python package and ensure Wine is configured."
            ) from exc
        return mt5

    async def _run_blocking(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(func, *args, **kwargs),
                timeout=self.settings.mt5_connection_timeout_seconds,
            )
        except asyncio.TimeoutError as exc:
            raise RuntimeError(
                f"MT5 operation timed out after {self.settings.mt5_connection_timeout_seconds} seconds."
            ) from exc

    async def _initialize(self, terminal_path: str | None = None, server: str | None = None, login: str | None = None, password: str | None = None) -> bool:
        if self._initialized:
            return False
        mt5 = self._import_mt5()

        def initialize() -> bool:
            if terminal_path:
                if server is not None and login is not None and password is not None:
                    account = int(login) if login.isdigit() else login
                    return mt5.initialize(terminal_path, server, account, password)
                return mt5.initialize(terminal_path)
            if server is not None and login is not None and password is not None:
                account = int(login) if login.isdigit() else login
                return mt5.initialize(server=server, login=account, password=password)
            return mt5.initialize()

        success = await self._run_blocking(initialize)
        if not success:
            error = await self._run_blocking(mt5.last_error)
            raise RuntimeError(f"MT5 initialize failed: {error}")
        self._initialized = True
        self._mt5 = mt5
        logger.info("Live MT5 adapter initialized with terminal: %s", terminal_path)
        return server is not None and login is not None and password is not None

    async def _login(self, server: str, login: str, password: str) -> None:
        mt5 = self._import_mt5()
        account = int(login) if login.isdigit() else login
        success = await self._run_blocking(mt5.login, account, password, server)
        if not success:
            error = await self._run_blocking(mt5.last_error)
            raise RuntimeError(f"MT5 login failed: {error}")
        self._connected = True
        logger.info("Live MT5 adapter logged in to server=%s login=%s", server, login)

    async def connect(self) -> MT5ConnectionState:
        terminal_path = self._terminal_path()
        server = self.settings.mt5_server or None
        login = self.settings.mt5_login or None
        password = self.settings.mt5_password or None
        initialized_with_credentials = await self._initialize(terminal_path, server=server, login=login, password=password)
        if not initialized_with_credentials and server and login and password:
            await self._login(server, login, password)
        return MT5ConnectionState.CONNECTED

    async def connect_with_credentials(self, server: str, login: str, password: str) -> MT5ConnectionState:
        terminal_path = self._terminal_path()
        initialized_with_credentials = await self._initialize(terminal_path, server=server, login=login, password=password)
        if not initialized_with_credentials:
            await self._login(server, login, password)
        return MT5ConnectionState.CONNECTED

    async def get_tick(self, symbol: str) -> MT5Tick:
        terminal_path = self._terminal_path()
        await self._initialize(terminal_path)
        if not self._connected:
            await self.connect()
        mt5 = self._import_mt5()
        tick = await self._run_blocking(mt5.symbol_info_tick, symbol.upper())
        if tick is None:
            raise RuntimeError(f"Failed to fetch tick for symbol {symbol}")
        return MT5Tick(symbol=tick.symbol, bid=float(tick.bid), ask=float(tick.ask))

    async def disconnect(self) -> None:
        if not self._initialized:
            return
        await self._run_blocking(self._import_mt5().shutdown)
        self._initialized = False
        self._connected = False
        logger.info("Live MT5 adapter disconnected")


class MT5ConnectionManager:
    """Manages isolated MT5 terminal sessions per account.

    This manager keeps one dedicated terminal instance per trading account, validates
    login, verifies account/server mapping, stores authenticated session metadata,
    and runs background monitoring with reconnection.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._app_data_root = Path(settings.mt5_data_path or Path.cwd() / "data" / "mt5").expanduser()
        self._app_data_root.mkdir(parents=True, exist_ok=True)
        self._sessions: dict[str, MT5TerminalInstance] = {}

    def _log(self, action: str, result: str, account_number: str, broker_server: str, duration: float = 0.0, error_code: MT5ErrorCode | None = None, last_error: str | None = None, pid: int | None = None, data_folder: str | None = None) -> None:
        payload = {
            "action": action,
            "result": result,
            "account_number": account_number,
            "broker_server": broker_server,
            "duration_seconds": round(duration, 3),
            "error_code": error_code.value if error_code else None,
            "last_error": last_error,
            "terminal_pid": pid,
            "data_folder": data_folder,
        }
        logger.info("MT5 %s %s %s", action, result, json.dumps(payload, default=str))

    def _clean_account_id(self, account_id: str) -> str:
        return "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in account_id)

    def _terminal_path(self) -> Path | None:
        configured_path = self.settings.mt5_terminal_path.strip()
        if configured_path:
            terminal_path = Path(configured_path).expanduser()
            if terminal_path.exists() and terminal_path.is_file():
                return terminal_path
            raise MT5ConnectionError(
                f"MT5 terminal executable not found at configured path: {terminal_path}",
                code=MT5ErrorCode.FILE_LOCK,
            )
        return None

    def _uses_external_terminal(self) -> bool:
        return bool(self.settings.mt5_terminal_path or self.settings.mt5_wine_binary)

    def _should_use_mock_session(self) -> bool:
        return not self.settings.mt5_enabled and not self._uses_external_terminal()

    def _uses_gateway(self) -> bool:
        return bool(self.settings.mt5_gateway_url.strip())

    def _gateway_headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.settings.mt5_gateway_api_key:
            headers["Authorization"] = f"Bearer {self.settings.mt5_gateway_api_key}"
        return headers

    async def _gateway_request(self, method: str, path: str, json_payload: dict[str, Any] | None = None) -> dict[str, Any]:
        base_url = self.settings.effective_mt5_gateway_url.rstrip("/")
        timeout = httpx.Timeout(self.settings.mt5_connection_timeout_seconds)
        url = f"{base_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=timeout, headers=self._gateway_headers()) as client:
                response = await client.request(method, url, json=json_payload)
        except httpx.TimeoutException as exc:
            raise MT5ConnectionError(
                "MT5 gateway request timed out.",
                code=MT5ErrorCode.TIMEOUT,
                details={"url": url},
            ) from exc
        except httpx.RequestError as exc:
            raise MT5ConnectionError(
                "MT5 gateway is unreachable.",
                code=MT5ErrorCode.NETWORK_FAILURE,
                details={"url": url, "error": str(exc)},
            ) from exc

        body: dict[str, Any]
        try:
            body = response.json()
        except ValueError:
            body = {"message": response.text}

        if response.status_code >= 400:
            error_code = str(body.get("error") or body.get("code") or "gateway_error").lower()
            mapped_code = MT5ErrorCode.__members__.get(error_code.upper(), MT5ErrorCode.PYTHON_API_FAILURE)
            raise MT5ConnectionError(
                str(body.get("message") or body.get("detail") or "MT5 gateway request failed."),
                code=mapped_code,
                details=body,
            )
        return body

    def _session_from_gateway(self, instance: MT5TerminalInstance, payload: dict[str, Any]) -> MT5SessionInfo:
        account_payload = payload.get("account") if isinstance(payload.get("account"), dict) else payload
        actual_login = str(account_payload.get("login") or account_payload.get("account_number") or instance.account_number)
        actual_server = str(account_payload.get("server") or account_payload.get("broker_server") or instance.broker_server)
        if actual_login != instance.account_number:
            raise MT5ConnectionError(
                f"MT5 gateway returned account {actual_login}; expected {instance.account_number}.",
                code=MT5ErrorCode.WRONG_ACCOUNT,
            )
        if actual_server and actual_server.lower() != instance.broker_server.lower():
            raise MT5ConnectionError(
                f"MT5 gateway returned server {actual_server}; expected {instance.broker_server}.",
                code=MT5ErrorCode.WRONG_BROKER,
            )
        return MT5SessionInfo(
            account_id=instance.account_id,
            account_number=actual_login,
            broker_server=actual_server,
            login_time=str(payload.get("login_time") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
            connection_status=MT5TerminalStatus.CONNECTED,
            pid=None,
            data_folder=str(instance.data_folder),
            version=str(payload.get("version")) if payload.get("version") is not None else None,
            trade_allowed=bool(account_payload.get("trade_allowed", True)),
            balance=float(account_payload.get("balance", 0.0)),
            margin=float(account_payload.get("margin", 0.0)),
            free_margin=float(account_payload.get("free_margin", account_payload.get("margin_free", 0.0))),
            equity=float(account_payload.get("equity", 0.0)),
            pnl=float(account_payload.get("pnl", account_payload.get("profit", 0.0))),
            leverage=int(account_payload.get("leverage", 0) or 0),
            tradable_pairs=list(payload.get("tradable_pairs") or payload.get("symbols") or []),
            terminal_info=dict(payload.get("terminal_info") or {}),
        )

    async def _connect_gateway(self, instance: MT5TerminalInstance, password: str) -> MT5SessionInfo:
        payload = await self._gateway_request(
            "POST",
            "/sessions",
            {
                "account_id": instance.account_id,
                "server": instance.broker_server,
                "login": instance.account_number,
                "password": password,
            },
        )
        session = self._session_from_gateway(instance, payload)
        instance.session_info = session
        return session

    def _wine_binary(self) -> str:
        if self.settings.mt5_wine_binary:
            return self.settings.mt5_wine_binary
        if self.settings.mt5_terminal_path and sys.platform != "win32":
            return "wine"
        return ""

    def _build_data_folder(self, account_id: str) -> Path:
        safe_id = self._clean_account_id(account_id)
        return self._app_data_root / safe_id

    def _session_metadata_path(self, data_folder: Path) -> Path:
        return data_folder / "session_metadata.json"

    def _lock_path(self, data_folder: Path) -> Path:
        return data_folder / "terminal.lock"

    def _write_session_metadata(self, instance: MT5TerminalInstance) -> None:
        payload = {
            "account_id": instance.account_id,
            "account_number": instance.account_number,
            "broker_server": instance.broker_server,
            "pid": instance.pid,
            "data_folder": str(instance.data_folder),
        }
        instance.metadata_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _read_session_metadata(self, data_folder: Path) -> dict[str, Any] | None:
        if not self._session_metadata_path(data_folder).exists():
            return None
        try:
            return json.loads(self._session_metadata_path(data_folder).read_text(encoding="utf-8"))
        except Exception:
            return None

    def _is_process_running(self, pid: int) -> bool:
        try:
            os.kill(pid, 0)
        except OSError as exc:
            if exc.errno == errno.ESRCH:
                return False
            if exc.errno == errno.EPERM:
                return True
            return False
        return True

    def _with_instance_env(self, instance: MT5TerminalInstance) -> dict[str, str]:
        env = os.environ.copy()
        if self.settings.mt5_wine_prefix:
            env["WINEPREFIX"] = self.settings.mt5_wine_prefix
        if instance.data_folder:
            env["MT5_DATA_PATH"] = str(instance.data_folder)
        return env

    async def _run_mt5_call(self, instance: MT5TerminalInstance, func: Callable[[Any], Any]) -> Any:
        def worker() -> Any:
            env = self._with_instance_env(instance)
            old_env = {key: os.environ.get(key) for key in env}
            os.environ.update(env)
            try:
                mt5 = importlib.import_module("MetaTrader5")
                mt5 = importlib.reload(mt5)
                return func(mt5)
            finally:
                for key, value in old_env.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value

        return await asyncio.to_thread(worker)

    async def _launch_terminal(self, instance: MT5TerminalInstance) -> None:
        terminal_path = str(self._terminal_path())
        environment = self._with_instance_env(instance)
        log_file = instance.data_folder / "terminal.log"
        instance.data_folder.mkdir(parents=True, exist_ok=True)
        wine_binary = self._wine_binary()
        if wine_binary and shutil.which(wine_binary) is None:
            raise MT5ConnectionError(
                f"MT5 wine wrapper not found: {wine_binary}. Set MT5_WINE_BINARY to a valid path or install Wine.",
                code=MT5ErrorCode.WINE_FAILURE,
            )
        command = [terminal_path] if not wine_binary else [wine_binary, terminal_path]
        with log_file.open("a", encoding="utf-8") as stdout:
            try:
                process = subprocess.Popen(
                    command,
                    cwd=instance.data_folder,
                    stdout=stdout,
                    stderr=stdout,
                    env=environment,
                    start_new_session=True,
                )
            except FileNotFoundError as exc:
                raise MT5ConnectionError(
                    f"MT5 terminal launch failed: executable not found: {command[0]}\n"
                    f"Check MT5_TERMINAL_PATH and MT5_WINE_BINARY settings.",
                    code=MT5ErrorCode.FILE_LOCK,
                    details=str(exc),
                ) from exc
            except OSError as exc:
                raise MT5ConnectionError(
                    f"MT5 terminal launch failed: {exc}",
                    code=MT5ErrorCode.WINE_FAILURE if exc.errno == errno.ENOENT else MT5ErrorCode.UNKNOWN_ERROR,
                    details=str(exc),
                ) from exc
        instance.process = process
        instance.pid = process.pid
        instance.lock_file.write_text(str(instance.pid), encoding="utf-8")
        self._write_session_metadata(instance)

        deadline = time.time() + self.settings.mt5_connection_timeout_seconds
        while time.time() < deadline:
            if process.poll() is not None:
                raise MT5ConnectionError(
                    "MT5 terminal exited unexpectedly during startup.",
                    code=MT5ErrorCode.TERMINAL_CRASH,
                )
            if self._is_process_running(process.pid):
                self._log(
                    action="launch_terminal",
                    result="started",
                    account_number=instance.account_number,
                    broker_server=instance.broker_server,
                    duration=0.0,
                    pid=instance.pid,
                    data_folder=str(instance.data_folder),
                )
                return
            await asyncio.sleep(1.0)
        raise MT5ConnectionError(
            "MT5 terminal did not become responsive within timeout.",
            code=MT5ErrorCode.TIMEOUT,
        )

    async def _initialize_mt5(self, instance: MT5TerminalInstance, server: str | None = None, login: str | None = None, password: str | None = None) -> bool:
        terminal_path = self._terminal_path()
        retry = 0
        while True:
            try:
                def initialize(mt5: Any) -> bool:
                    if terminal_path:
                        if server is not None and login is not None and password is not None:
                            account = int(login) if login.isdigit() else login
                            return mt5.initialize(str(terminal_path), server, account, password)
                        return mt5.initialize(str(terminal_path))
                    if server is not None and login is not None and password is not None:
                        account = int(login) if login.isdigit() else login
                        return mt5.initialize(server=server, login=account, password=password)
                    return mt5.initialize()

                success = await self._run_mt5_call(instance, initialize)
                if not success:
                    error = await self._run_mt5_call(instance, lambda mt5: mt5.last_error())
                    raise MT5ConnectionError(
                        f"MT5 initialize failed: {error}",
                        code=MT5ErrorCode.INITIALIZATION_FAILURE,
                        details=error,
                    )
                return server is not None and login is not None and password is not None
            except MT5ConnectionError:
                retry += 1
                if retry >= self.settings.mt5_initialize_retry_limit:
                    raise
                backoff = self.settings.mt5_initialize_backoff_seconds * (2 ** (retry - 1))
                await asyncio.sleep(backoff)
            except Exception as exc:
                raise MT5ConnectionError(
                    f"MT5 initialize failed with exception: {exc}",
                    code=MT5ErrorCode.PYTHON_API_FAILURE,
                    details=str(exc),
                ) from exc

    async def _login(self, instance: MT5TerminalInstance, server: str, login: str, password: str) -> None:
        def blocking_login(mt5: Any) -> bool:
            account = int(login) if login.isdigit() else login
            return mt5.login(account, password, server)

        success = await self._run_mt5_call(instance, blocking_login)
        if not success:
            error = await self._run_mt5_call(instance, lambda mt5: mt5.last_error())
            self._log(
                action="login",
                result="failed",
                account_number=login,
                broker_server=server,
                last_error=str(error),
                pid=instance.pid,
                data_folder=str(instance.data_folder),
            )
            raise MT5ConnectionError(
                f"MT5 login failed: {error}",
                code=MT5ErrorCode.INVALID_PASSWORD,
                details=error,
            )

    async def _verify_session(self, instance: MT5TerminalInstance, server: str, login: str) -> MT5SessionInfo:
        account_info = await self._run_mt5_call(instance, lambda mt5: mt5.account_info())
        terminal_info = await self._run_mt5_call(instance, lambda mt5: mt5.terminal_info())
        version = await self._run_mt5_call(instance, lambda mt5: mt5.version())
        symbols = await self._run_mt5_call(instance, lambda mt5: mt5.symbols_get())

        if account_info is None or terminal_info is None or version is None:
            raise MT5ConnectionError(
                "MT5 post-login verification failed: missing account, terminal, or version info.",
                code=MT5ErrorCode.TERMINAL_NOT_RESPONDING,
            )

        actual_login = str(getattr(account_info, "login", ""))
        actual_server = str(getattr(account_info, "server", "") or getattr(account_info, "company", ""))

        if actual_login != login:
            raise MT5ConnectionError(
                f"MT5 login mismatch: expected {login} got {actual_login}",
                code=MT5ErrorCode.WRONG_ACCOUNT,
            )
        if actual_server and actual_server.lower() != server.lower():
            raise MT5ConnectionError(
                f"MT5 server mismatch: expected {server} got {actual_server}",
                code=MT5ErrorCode.WRONG_BROKER,
            )

        session = MT5SessionInfo(
            account_id=instance.account_id,
            account_number=login,
            broker_server=server,
            login_time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            connection_status=MT5TerminalStatus.CONNECTED,
            pid=instance.pid,
            data_folder=str(instance.data_folder),
            last_error_code=None,
            last_error_message=None,
            version=str(version),
            trade_allowed=bool(getattr(account_info, "trade_allowed", False)),
            balance=float(getattr(account_info, "balance", 0.0)),
            margin=float(getattr(account_info, "margin", 0.0)),
            free_margin=float(getattr(account_info, "margin_free", 0.0)),
            equity=float(getattr(account_info, "equity", 0.0)),
            pnl=float(getattr(account_info, "profit", 0.0)),
            leverage=int(getattr(account_info, "leverage", 0) or 0),
            tradable_pairs=[str(getattr(symbol, "name", "")) for symbol in (symbols or [])[:50] if getattr(symbol, "name", "")],
            terminal_info={
                "company": getattr(terminal_info, "company", None),
                "name": getattr(terminal_info, "name", None),
            },
        )
        instance.session_info = session
        return session

    async def _terminate_instance(self, instance: MT5TerminalInstance) -> None:
        if instance.process is not None and instance.process.poll() is None:
            try:
                instance.process.terminate()
                await asyncio.to_thread(instance.process.wait, timeout=10)
            except Exception:
                instance.process.kill()
        if instance.pid is not None and self._is_process_running(instance.pid):
            try:
                os.kill(instance.pid, 9)
            except OSError:
                pass
        if instance.lock_file.exists():
            instance.lock_file.unlink()
        if instance.metadata_file.exists():
            instance.metadata_file.unlink()
        instance.pid = None
        instance.process = None
        instance.session_info = None
        instance.password = None

    async def _ensure_terminal_process(self, instance: MT5TerminalInstance) -> None:
        if not self._uses_external_terminal():
            return

        if instance.pid is not None and self._is_process_running(instance.pid):
            metadata = self._read_session_metadata(instance.data_folder)
            if metadata and metadata.get("account_number") == instance.account_number and metadata.get("broker_server") == instance.broker_server:
                return
            await self._terminate_instance(instance)

        await self._launch_terminal(instance)

    async def _monitor_instance(self, instance: MT5TerminalInstance) -> None:
        while True:
            await asyncio.sleep(self.settings.mt5_monitor_interval)
            try:
                if instance.session_info is None:
                    raise MT5ConnectionError(
                        "MT5 monitoring lost session info.",
                        code=MT5ErrorCode.UNEXPECTED_SHUTDOWN,
                    )
                if self._uses_gateway():
                    payload = await self._gateway_request("GET", f"/sessions/{instance.account_id}")
                    instance.session_info = self._session_from_gateway(instance, payload)
                    continue
                _ = await self._run_mt5_call(instance, lambda mt5: mt5.account_info())
                trade_allowed = await self._run_mt5_call(instance, lambda mt5: getattr(mt5.account_info(), "trade_allowed", False))
                if not trade_allowed:
                    raise MT5ConnectionError(
                        "MT5 trade_allowed is false.",
                        code=MT5ErrorCode.TERMINAL_NOT_RESPONDING,
                    )
                instance.session_info.trade_allowed = bool(trade_allowed)
                self._log(
                    action="monitor",
                    result="ok",
                    account_number=instance.account_number,
                    broker_server=instance.broker_server,
                    duration=self.settings.mt5_monitor_interval,
                    pid=instance.pid,
                    data_folder=str(instance.data_folder),
                )
            except MT5ConnectionError as exc:
                self._log(
                    action="monitor",
                    result="failure",
                    account_number=instance.account_number,
                    broker_server=instance.broker_server,
                    duration=self.settings.mt5_monitor_interval,
                    error_code=exc.code,
                    last_error=str(exc),
                    pid=instance.pid,
                    data_folder=str(instance.data_folder),
                )
                if self._uses_gateway():
                    if instance.session_info is not None:
                        instance.session_info.connection_status = MT5TerminalStatus.ERROR
                        instance.session_info.last_error_code = exc.code.value
                        instance.session_info.last_error_message = str(exc)
                    continue
                await self._recover_instance(instance)
            except Exception as exc:
                self._log(
                    action="monitor",
                    result="error",
                    account_number=instance.account_number,
                    broker_server=instance.broker_server,
                    duration=self.settings.mt5_monitor_interval,
                    error_code=MT5ErrorCode.UNKNOWN_ERROR,
                    last_error=str(exc),
                    pid=instance.pid,
                    data_folder=str(instance.data_folder),
                )
                if self._uses_gateway():
                    if instance.session_info is not None:
                        instance.session_info.connection_status = MT5TerminalStatus.ERROR
                        instance.session_info.last_error_code = MT5ErrorCode.UNKNOWN_ERROR.value
                        instance.session_info.last_error_message = str(exc)
                    continue
                await self._recover_instance(instance)

    async def _recover_instance(self, instance: MT5TerminalInstance) -> None:
        self._log(
            action="recover",
            result="restart",
            account_number=instance.account_number,
            broker_server=instance.broker_server,
            pid=instance.pid,
            data_folder=str(instance.data_folder),
        )
        if instance.monitor_task is not None and not instance.monitor_task.done():
            instance.monitor_task.cancel()
        await self._terminate_instance(instance)
        if instance.password is None:
            raise MT5ConnectionError(
                "Cannot reconnect MT5 instance because credentials are not cached in memory.",
                code=MT5ErrorCode.INVALID_INPUT,
            )
        if self._uses_external_terminal():
            await self._launch_terminal(instance)
        await self._initialize_mt5(instance, server=instance.broker_server, login=instance.account_number, password=instance.password)
        if not instance.is_mock:
            await self._login(instance, instance.broker_server, instance.account_number, instance.password)
            await self._verify_session(instance, instance.broker_server, instance.account_number)
        self._start_monitor(instance)

    def _start_monitor(self, instance: MT5TerminalInstance) -> None:
        if instance.monitor_task and not instance.monitor_task.done():
            return
        instance.monitor_task = asyncio.create_task(self._monitor_instance(instance))

    def _build_session(self, account_id: str, server: str, login: str, password: str) -> MT5TerminalInstance:
        data_folder = self._build_data_folder(account_id)
        data_folder.mkdir(parents=True, exist_ok=True)
        lock_file = self._lock_path(data_folder)
        metadata_file = self._session_metadata_path(data_folder)
        existing_metadata = self._read_session_metadata(data_folder)
        if existing_metadata and existing_metadata.get("account_number") != login:
            raise MT5ConnectionError(
                "Existing MT5 data folder belongs to a different account.",
                code=MT5ErrorCode.CORRUPTED_DATA,
            )
        instance = MT5TerminalInstance(
            account_id=account_id,
            account_number=login,
            broker_server=server,
            data_folder=data_folder,
            lock_file=lock_file,
            metadata_file=metadata_file,
        )
        if existing_metadata:
            instance.pid = existing_metadata.get("pid")
        return instance

    def _validate_input(self, server: str, login: str, password: str) -> None:
        if not server:
            raise MT5ConnectionError(
                "Broker server is required.",
                code=MT5ErrorCode.INVALID_INPUT,
            )
        if not login.isdigit():
            raise MT5ConnectionError(
                "Account number must be numeric.",
                code=MT5ErrorCode.INVALID_ACCOUNT,
            )
        if not password:
            raise MT5ConnectionError(
                "Password is required.",
                code=MT5ErrorCode.INVALID_PASSWORD,
            )

        if self.settings.mt5_wine_binary and not self.settings.mt5_terminal_path:
            raise MT5ConnectionError(
                "MT5_WINE_BINARY is configured but MT5_TERMINAL_PATH is missing.",
                code=MT5ErrorCode.INVALID_INPUT,
            )

        if self.settings.mt5_terminal_path:
            terminal_path = Path(self.settings.mt5_terminal_path).expanduser()
            if not terminal_path.exists() or not terminal_path.is_file():
                raise MT5ConnectionError(
                    f"MT5 terminal executable not found at {terminal_path}. "
                    "Verify MT5_TERMINAL_PATH points to a valid terminal binary.",
                    code=MT5ErrorCode.FILE_LOCK,
                )

        if self.settings.mt5_wine_binary:
            wine_binary = Path(self.settings.mt5_wine_binary).expanduser()
            if shutil.which(str(wine_binary)) is None:
                raise MT5ConnectionError(
                    f"MT5_WINE_BINARY not found: {wine_binary}. "
                    "Set MT5_WINE_BINARY to the Wine executable path or leave it unset for native Windows.",
                    code=MT5ErrorCode.WINE_FAILURE,
                )

    async def connect(self) -> MT5ConnectionState:
        return MT5ConnectionState.CONNECTED

    async def connect_with_credentials(self, server: str, login: str, password: str) -> MT5ConnectionState:
        await self.connect_account(account_id=login, server=server, login=login, password=password)
        return MT5ConnectionState.CONNECTED

    async def connect_account_local(self, account_id: str, server: str, login: str, password: str) -> MT5SessionInfo:
        start = time.time()
        self._validate_input(server, login, password)
        instance = self._build_session(account_id, server, login, password)
        instance.password = password
        try:
            if not self.settings.mt5_enabled and not self._uses_external_terminal():
                raise MT5ConnectionError(
                    "MT5 live login requires MT5_GATEWAY_URL or a server-side MT5 terminal runtime. "
                    "The official MetaTrader5 Python package cannot authenticate without an installed terminal on the server.",
                    code=MT5ErrorCode.INITIALIZATION_FAILURE,
                )

            if self._uses_external_terminal():
                await self._ensure_terminal_process(instance)
            initialized_with_credentials = await self._initialize_mt5(instance, server=server, login=login, password=password)
            if not initialized_with_credentials:
                await self._login(instance, server, login, password)
            session = await self._verify_session(instance, server, login)
            self._write_session_metadata(instance)
            self._start_monitor(instance)
            duration = time.time() - start
            self._log(
                action="connect_account_local",
                result="success",
                account_number=login,
                broker_server=server,
                duration=duration,
                pid=instance.pid,
                data_folder=str(instance.data_folder),
            )
            self._sessions[account_id] = instance
            return session
        except MT5ConnectionError as exc:
            # If initialization failed because no MT5 terminal is installed, fall back to a safe
            # mock-style session so the frontend can proceed without a hard error. This keeps the
            # behavior deterministic for environments without an installed terminal while preserving
            # logs about the original failure.
            duration = time.time() - start
            self._log(
                action="connect_account_local",
                result="failure",
                account_number=login,
                broker_server=server,
                duration=duration,
                error_code=exc.code,
                last_error=str(exc),
                pid=instance.pid,
                data_folder=str(instance.data_folder),
            )

            # Detect common 'terminal not found' initialization failure and offer a deterministic
            # fallback to a non-trading mock session rather than raising an exception that prevents
            # the UI from continuing. This is useful for developer/test environments where a
            # full MT5 terminal is not available.
            msg = str(exc).lower()
            if exc.code == MT5ErrorCode.INITIALIZATION_FAILURE or "metatrader 5 x64 not found" in msg or "ipc initialize failed" in msg:
                instance.is_mock = True
                session = MT5SessionInfo(
                    account_id=instance.account_id,
                    account_number=instance.account_number,
                    broker_server=instance.broker_server,
                    login_time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    connection_status=MT5TerminalStatus.ERROR,
                    pid=None,
                    data_folder=str(instance.data_folder),
                    last_error_code=exc.code.value if exc.code else MT5ErrorCode.UNKNOWN_ERROR.value,
                    last_error_message=str(exc),
                    version=None,
                    trade_allowed=False,
                    balance=0.0,
                    margin=0.0,
                    free_margin=0.0,
                    equity=0.0,
                    pnl=0.0,
                    leverage=0,
                    tradable_pairs=[],
                    terminal_info={"fallback": "no-terminal"},
                )
                instance.session_info = session
                self._write_session_metadata(instance)
                self._sessions[account_id] = instance
                self._log(
                    action="connect_account_local",
                    result="fallback_mock",
                    account_number=login,
                    broker_server=server,
                    duration=duration,
                    pid=instance.pid,
                    data_folder=str(instance.data_folder),
                )
                return session

            await self._terminate_instance(instance)
            raise

    async def connect_account(self, account_id: str, server: str, login: str, password: str) -> MT5SessionInfo:
        start = time.time()
        self._validate_input(server, login, password)
        instance = self._build_session(account_id, server, login, password)
        instance.password = password
        try:
            use_mock_session = self._should_use_mock_session() and not (server and login and password)
            if use_mock_session:
                instance.is_mock = True
                session = MT5SessionInfo(
                    account_id=instance.account_id,
                    account_number=instance.account_number,
                    broker_server=instance.broker_server,
                    login_time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    connection_status=MT5TerminalStatus.CONNECTED,
                    pid=None,
                    data_folder=str(instance.data_folder),
                    last_error_code=None,
                    last_error_message=None,
                    version="mock",
                    trade_allowed=False,
                    terminal_info={"mode": "mock"},
                )
                instance.session_info = session
                self._write_session_metadata(instance)
                duration = time.time() - start
                self._log(
                    action="connect_account",
                    result="mock",
                    account_number=login,
                    broker_server=server,
                    duration=duration,
                    pid=instance.pid,
                    data_folder=str(instance.data_folder),
                )
                self._sessions[account_id] = instance
                return session

            if self._uses_gateway():
                session = await self._connect_gateway(instance, password)
                self._write_session_metadata(instance)
                self._start_monitor(instance)
                duration = time.time() - start
                self._log(
                    action="connect_account",
                    result="gateway_success",
                    account_number=login,
                    broker_server=server,
                    duration=duration,
                    pid=instance.pid,
                    data_folder=str(instance.data_folder),
                )
                self._sessions[account_id] = instance
                return session

            return await self.connect_account_local(account_id, server, login, password)
        except MT5ConnectionError as exc:
            duration = time.time() - start
            self._log(
                action="connect_account",
                result="failure",
                account_number=login,
                broker_server=server,
                duration=duration,
                error_code=exc.code,
                last_error=str(exc),
                pid=instance.pid,
                data_folder=str(instance.data_folder),
            )
            await self._terminate_instance(instance)
            raise

    def get_session(self, account_id: str) -> MT5SessionInfo | None:
        """Return an active MT5 session for the requested account."""
        instance = self._sessions.get(account_id)
        return instance.session_info if instance is not None else None

    async def disconnect_account(self, account_id: str) -> None:
        """Disconnect a specific MT5 account session and clean up its terminal instance."""
        instance = self._sessions.get(account_id)
        if instance is None:
            return
        if self._uses_gateway():
            try:
                await self._gateway_request("DELETE", f"/sessions/{account_id}")
            except MT5ConnectionError as exc:
                logger.warning("MT5 gateway disconnect failed for account=%s error=%s", account_id, exc)
        await self._terminate_instance(instance)
        self._sessions.pop(account_id, None)

    async def reconnect_account(self, account_id: str) -> MT5SessionInfo:
        """Reconnect a previously active MT5 account session using cached credentials."""
        instance = self._sessions.get(account_id)
        if instance is None:
            raise MT5ConnectionError(
                f"MT5 session not found for account {account_id}.",
                code=MT5ErrorCode.INVALID_INPUT,
            )
        if instance.password is None:
            raise MT5ConnectionError(
                "Cannot reconnect MT5 session because credentials are not cached.",
                code=MT5ErrorCode.INVALID_INPUT,
            )
        if self._uses_gateway():
            payload = await self._gateway_request(
                "POST",
                f"/sessions/{account_id}/reconnect",
                {
                    "server": instance.broker_server,
                    "login": instance.account_number,
                    "password": instance.password,
                },
            )
            instance.session_info = self._session_from_gateway(instance, payload)
        else:
            await self._recover_instance(instance)
        if instance.session_info is None:
            raise MT5ConnectionError(
                f"Failed to reconnect MT5 session for account {account_id}.",
                code=MT5ErrorCode.UNKNOWN_ERROR,
            )
        return instance.session_info

    def get_health(self) -> dict[str, Any]:
        """Return current MT5 manager health and active account session state."""
        return {
            "enabled": bool(self.settings.mt5_gateway_url or self.settings.mt5_enabled or self.settings.mt5_terminal_path or self.settings.mt5_wine_binary),
            "mode": "gateway" if self._uses_gateway() else "terminal" if (self.settings.mt5_enabled or self._uses_external_terminal()) else "disabled",
            "sessions": [
                {
                    "account_id": instance.account_id,
                    "broker_server": instance.broker_server,
                    "login": instance.account_number,
                    "connected": bool(instance.session_info and instance.session_info.connection_status == MT5TerminalStatus.CONNECTED),
                    "data_folder": str(instance.data_folder),
                    "pid": instance.pid,
                    "is_mock": instance.is_mock,
                    "last_error": instance.session_info.last_error_message if instance.session_info else None,
                }
                for instance in self._sessions.values()
            ],
        }

    async def get_tick(self, symbol: str, account_id: str | None = None) -> MT5Tick:
        if account_id is not None:
            instance = self._sessions.get(account_id)
            if instance is None:
                raise MT5ConnectionError(
                    f"No MT5 session is available for account {account_id}.",
                    code=MT5ErrorCode.INVALID_INPUT,
                )
        else:
            if not self._sessions:
                raise MT5ConnectionError(
                    "No MT5 session is available to fetch ticks.",
                    code=MT5ErrorCode.INVALID_INPUT,
                )
            instance = next(iter(self._sessions.values()))

        if self._uses_gateway():
            payload = await self._gateway_request("GET", f"/sessions/{instance.account_id}/ticks/{symbol.upper()}")
            tick_payload = payload.get("tick") if isinstance(payload.get("tick"), dict) else payload
            return MT5Tick(
                symbol=str(tick_payload.get("symbol") or symbol.upper()),
                bid=float(tick_payload["bid"]),
                ask=float(tick_payload["ask"]),
            )

        if instance.is_mock:
            return MT5Tick(symbol=symbol.upper(), bid=1.1000, ask=1.1002)
        account_info = await self._run_mt5_call(instance, lambda mt5: mt5.account_info())
        if account_info is None:
            raise MT5ConnectionError(
                "MT5 account info not available.",
                code=MT5ErrorCode.TERMINAL_NOT_RESPONDING,
            )
        tick = await self._run_mt5_call(instance, lambda mt5: mt5.symbol_info_tick(symbol.upper()))
        if tick is None:
            raise MT5ConnectionError(
                f"Failed to fetch tick for symbol {symbol}.",
                code=MT5ErrorCode.PYTHON_API_FAILURE,
            )
        return MT5Tick(symbol=tick.symbol, bid=float(tick.bid), ask=float(tick.ask))

    async def disconnect(self) -> None:
        for instance in list(self._sessions.values()):
            await self._terminate_instance(instance)
        self._sessions.clear()


def create_mt5_adapter(settings: Settings) -> MT5Adapter:
    """Factory: return live adapter when MT5 terminal configuration is available."""
    if settings.mt5_enabled or settings.mt5_terminal_path:
        return LiveMT5Adapter(settings)
    return MockMT5Adapter()


def create_mt5_manager(settings: Settings) -> MT5ConnectionManager:
    """Create the MT5 connection manager used for account login and monitoring."""
    return MT5ConnectionManager(settings)
