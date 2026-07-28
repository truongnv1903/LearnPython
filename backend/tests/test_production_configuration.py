from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _validate(
    database_url: str,
    *,
    cors_origins: str = "https://school-owner.github.io",
    allowed_hosts: str = "python-school-api.onrender.com",
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.update(
        {
            "DATABASE_URL": database_url,
            "JWT_SECRET_KEY": "production-test-secret-that-is-longer-than-32-characters",
            "CORS_ORIGINS": cors_origins,
            "ALLOWED_HOSTS": allowed_hosts,
            "ENVIRONMENT": "production",
        }
    )
    return subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from app.main import validate_production_settings; "
                "validate_production_settings()"
            ),
        ],
        cwd=BACKEND_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_production_accepts_direct_neon_tls_configuration() -> None:
    result = _validate(
        "postgresql://app@ep-python-school.ap-southeast-1.aws.neon.tech/"
        "school?sslmode=require"
    )

    assert result.returncode == 0, result.stderr


def test_production_rejects_neon_transaction_pooler() -> None:
    result = _validate(
        "postgresql://app@ep-python-school-pooler.ap-southeast-1.aws.neon.tech/"
        "school?sslmode=require"
    )

    assert result.returncode != 0
    assert "direct endpoint" in result.stderr


def test_production_rejects_local_or_non_tls_database() -> None:
    result = _validate("postgresql://app@localhost/school")

    assert result.returncode != 0
    assert "database cục bộ" in result.stderr
    assert "sslmode=require" in result.stderr


def test_production_rejects_cors_path_and_allowed_host_url() -> None:
    result = _validate(
        "postgresql://app@ep-python-school.ap-southeast-1.aws.neon.tech/"
        "school?sslmode=require",
        cors_origins="https://school-owner.github.io/THCS_Python",
        allowed_hosts="https://python-school-api.onrender.com",
    )

    assert result.returncode != 0
    assert "không kèm path" in result.stderr
    assert "ALLOWED_HOSTS" in result.stderr
