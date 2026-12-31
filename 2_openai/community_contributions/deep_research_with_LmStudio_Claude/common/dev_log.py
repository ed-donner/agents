"""Log de desarrollo por sesión, reutilizable en diferentes backends de agentes."""
import asyncio
import builtins
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, AsyncIterator, Awaitable, Callable, Iterator

_Sink = Callable[[str], None]
_Publish = Callable[[str, Any], None]
_sink: ContextVar[_Sink | None] = ContextVar("dev_log_sink", default=None)
_LOG_NAMESPACE = "agent_dev"


class _SessionHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        sink = _sink.get()
        if sink is not None:
            sink(self.format(record))


def _configure_logger() -> logging.Logger:
    logger = logging.getLogger(_LOG_NAMESPACE)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        logger.propagate = False
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S"
        )
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        session = _SessionHandler()
        session.setFormatter(formatter)
        logger.addHandler(console)
        logger.addHandler(session)
    return logger


_configure_logger()


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"{_LOG_NAMESPACE}.{name}")


def dev_print(*values: Any, sep: str = " ", end: str = "\n", file=None,
              flush: bool = False) -> None:
    """Adaptador opcional para los print existentes, sin redirigir stdout global."""
    builtins.print(*values, sep=sep, end=end, file=file, flush=flush)
    sink = _sink.get()
    if sink is not None:
        sink(sep.join(str(value) for value in values) + end.rstrip("\n"))


@contextmanager
def capture_dev_logs(sink: _Sink) -> Iterator[None]:
    token = _sink.set(sink)
    try:
        yield
    finally:
        _sink.reset(token)


async def stream_events(work: Callable[[_Publish], Awaitable[None]]) -> AsyncIterator[tuple[str, Any]]:
    """Combina logs de asyncio/to_thread y eventos de resultado durante la ejecución."""
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[tuple[str, Any]] = asyncio.Queue()
    active = True
    logger = get_logger(__name__)

    def publish(kind: str, value: Any) -> None:
        if not active:
            return
        # Los agentes LM ejecutan código síncrono desde asyncio.to_thread.
        try:
            loop.call_soon_threadsafe(queue.put_nowait, (kind, value))
        except RuntimeError:
            # Una llamada bloqueante puede terminar después de cerrar la sesión.
            if not loop.is_closed():
                raise

    async def background() -> None:
        with capture_dev_logs(lambda message: publish("log", message)):
            try:
                await work(publish)
            except Exception:
                logger.exception("Error de ejecución")
            finally:
                publish("done", None)

    task = asyncio.create_task(background())
    try:
        while True:
            kind, value = await queue.get()
            if kind == "done":
                break
            yield kind, value
    finally:
        active = False
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
