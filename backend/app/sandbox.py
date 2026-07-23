"""Small, defensive runner for beginner Python exercises.

This is intentionally restrictive.  It is suitable for the course examples and
basic student exercises, not as a general-purpose remote code execution system.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import os
import subprocess
import sys
import tempfile
import time


MAX_CODE_LENGTH = 20_000
MAX_INPUT_LENGTH = 4_000
MAX_OUTPUT_LENGTH = 20_000
FORBIDDEN_CALLS = {
    "__import__",
    "breakpoint",
    "compile",
    "eval",
    "exec",
    "globals",
    "getattr",
    "help",
    "input",  # removed from this set explicitly by validation; documented below
    "locals",
    "memoryview",
    "open",
    "setattr",
    "type",
    "vars",
}
FORBIDDEN_NODES = (
    ast.AsyncFor,
    ast.AsyncFunctionDef,
    ast.AsyncWith,
    ast.Await,
    ast.ClassDef,
    ast.Delete,
    ast.Global,
    ast.Import,
    ast.ImportFrom,
    ast.Lambda,
    ast.Nonlocal,
    ast.Raise,
    ast.Try,
    ast.With,
)


@dataclass(frozen=True)
class RunResult:
    exit_code: int
    stdout: str
    stderr: str
    execution_time_ms: int
    timed_out: bool = False


class UnsafeCodeError(ValueError):
    pass


def validate_source(source_code: str) -> None:
    if not source_code.strip():
        raise UnsafeCodeError("Mã nguồn không được để trống.")
    if len(source_code) > MAX_CODE_LENGTH:
        raise UnsafeCodeError("Mã nguồn vượt quá giới hạn 20.000 ký tự.")
    try:
        tree = ast.parse(source_code, mode="exec")
    except SyntaxError as exc:
        raise UnsafeCodeError(f"Lỗi cú pháp ở dòng {exc.lineno}: {exc.msg}") from exc

    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN_NODES):
            raise UnsafeCodeError(
                f"Thành phần {type(node).__name__} chưa được phép trong ô thực hành."
            )
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise UnsafeCodeError("Không được truy cập thuộc tính nội bộ của Python.")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise UnsafeCodeError("Không được sử dụng tên nội bộ của Python.")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            # input() is the one interactive built-in explicitly allowed.
            if node.func.id in FORBIDDEN_CALLS and node.func.id != "input":
                raise UnsafeCodeError(
                    f"Hàm {node.func.id}() không được phép trong ô thực hành."
                )


def _limit_process() -> None:
    """Apply limits in the child process when the host supports ``resource``."""
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
        resource.setrlimit(
            resource.RLIMIT_FSIZE, (MAX_OUTPUT_LENGTH, MAX_OUTPUT_LENGTH)
        )
        resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_STACK, (8 * 1024 * 1024,) * 2)
        if hasattr(resource, "RLIMIT_NPROC"):
            resource.setrlimit(resource.RLIMIT_NPROC, (1, 1))
        memory = 128 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    except (ImportError, OSError, ValueError):
        return


def run_python(
    source_code: str, sample_input: str = "", timeout_seconds: float = 2.0
) -> RunResult:
    validate_source(source_code)
    if len(sample_input) > MAX_INPUT_LENGTH:
        raise UnsafeCodeError("Dữ liệu đầu vào vượt quá giới hạn 4.000 ký tự.")

    started = time.perf_counter()
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONHASHSEED": "0",
    }
    try:
        with (
            tempfile.TemporaryDirectory(prefix="python-school-run-") as working_dir,
            tempfile.TemporaryFile() as stdout_file,
            tempfile.TemporaryFile() as stderr_file,
        ):
            completed = subprocess.run(
                [sys.executable, "-I", "-S", "-c", source_code],
                input=sample_input.encode("utf-8"),
                stdout=stdout_file,
                stderr=stderr_file,
                timeout=timeout_seconds,
                env=env,
                cwd=working_dir,
                preexec_fn=_limit_process if os.name == "posix" else None,
                start_new_session=True,
                check=False,
            )
            stdout_file.seek(0)
            stderr_file.seek(0)
            stdout = stdout_file.read(MAX_OUTPUT_LENGTH).decode("utf-8", errors="replace")
            stderr = stderr_file.read(MAX_OUTPUT_LENGTH).decode("utf-8", errors="replace")
        elapsed = round((time.perf_counter() - started) * 1000)
        return RunResult(
            exit_code=completed.returncode,
            stdout=stdout,
            stderr=stderr,
            execution_time_ms=elapsed,
        )
    except subprocess.TimeoutExpired:
        elapsed = round((time.perf_counter() - started) * 1000)
        return RunResult(
            exit_code=124,
            stdout="",
            stderr="Chương trình chạy quá thời gian cho phép.",
            execution_time_ms=elapsed,
            timed_out=True,
        )


def outputs_match(actual: str, expected: str) -> bool:
    normalize = lambda value: "\n".join(
        line.rstrip() for line in value.strip().splitlines()
    )
    return normalize(actual) == normalize(expected)
