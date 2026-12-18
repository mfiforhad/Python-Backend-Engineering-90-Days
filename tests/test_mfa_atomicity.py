from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest

DATABASE_URL = os.environ["DATABASE_URL"]
USER_ID = UUID("00000000-0000-0000-0000-000000000008")
RECOVERY_ID = UUID("00000000-0000-0000-0000-000000000801")
CHALLENGE_ID = UUID("00000000-0000-0000-0000-000000000802")


@pytest.fixture(scope="session", autouse=True)
def create_schema():
    sql = Path("sql/08-mfa-atomicity.sql").read_text(encoding="utf-8")
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(sql, prepare=False)


@pytest.fixture(autouse=True)
def seed():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("TRUNCATE mfa_test.challenges, mfa_test.recovery_codes, mfa_test.users CASCADE")
        conn.execute("INSERT INTO mfa_test.users (id) VALUES (%s)", (USER_ID,))
        conn.execute(
            "INSERT INTO mfa_test.recovery_codes (id, user_id, code_hash) VALUES (%s, %s, %s)",
            (RECOVERY_ID, USER_ID, "test-hash"),
        )
        conn.execute(
            "INSERT INTO mfa_test.challenges (id, user_id, token_jti, expires_at) "
            "VALUES (%s, %s, %s, now() + interval '5 minutes')",
            (CHALLENGE_ID, USER_ID, "challenge-once"),
        )


def call_bool(query: str, params: tuple):
    with psycopg.connect(DATABASE_URL) as conn:
        return conn.execute(query, params).fetchone()[0]


def test_concurrent_totp_step_has_one_winner():
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda _: call_bool("SELECT mfa_test.consume_totp_step(%s, %s)", (USER_ID, 123456)),
            range(2),
        ))
    assert sorted(results) == [False, True]


def test_old_or_equal_totp_step_is_rejected():
    assert call_bool("SELECT mfa_test.consume_totp_step(%s, %s)", (USER_ID, 123456)) is True
    assert call_bool("SELECT mfa_test.consume_totp_step(%s, %s)", (USER_ID, 123456)) is False
    assert call_bool("SELECT mfa_test.consume_totp_step(%s, %s)", (USER_ID, 123455)) is False


def test_concurrent_recovery_code_consumption_has_one_winner():
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda _: call_bool(
                "SELECT mfa_test.consume_recovery_code(%s, %s)", (USER_ID, RECOVERY_ID)
            ),
            range(2),
        ))
    assert sorted(results) == [False, True]


def test_concurrent_mfa_challenge_consumption_has_one_winner():
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda _: call_bool(
                "SELECT mfa_test.consume_challenge(%s, %s)", (USER_ID, "challenge-once")
            ),
            range(2),
        ))
    assert sorted(results) == [False, True]


def test_expired_or_wrong_user_challenge_is_not_consumed():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(
            "UPDATE mfa_test.challenges SET expires_at = now() - interval '1 second' "
            "WHERE token_jti = %s",
            ("challenge-once",),
        )
    assert call_bool(
        "SELECT mfa_test.consume_challenge(%s, %s)", (USER_ID, "challenge-once")
    ) is False
    assert call_bool(
        "SELECT mfa_test.consume_challenge(%s, %s)", (uuid4(), "challenge-once")
    ) is False
