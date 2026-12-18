-- PostgreSQL 19 fixture for the atomic MFA consumption patterns in Chapter 08.
DROP SCHEMA IF EXISTS mfa_test CASCADE;
CREATE SCHEMA mfa_test;

CREATE TABLE mfa_test.users (
    id uuid PRIMARY KEY,
    totp_last_used_step bigint
);

CREATE TABLE mfa_test.challenges (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES mfa_test.users(id) ON DELETE CASCADE,
    token_jti text NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    consumed_at timestamptz
);

CREATE TABLE mfa_test.recovery_codes (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES mfa_test.users(id) ON DELETE CASCADE,
    code_hash text NOT NULL,
    used_at timestamptz
);

CREATE OR REPLACE FUNCTION mfa_test.consume_totp_step(p_user_id uuid, p_step bigint)
RETURNS boolean LANGUAGE plpgsql AS $$
DECLARE consumed_id uuid;
BEGIN
    UPDATE mfa_test.users
    SET totp_last_used_step = p_step
    WHERE id = p_user_id
      AND (totp_last_used_step IS NULL OR totp_last_used_step < p_step)
    RETURNING id INTO consumed_id;
    RETURN consumed_id IS NOT NULL;
END;
$$;

CREATE OR REPLACE FUNCTION mfa_test.consume_recovery_code(p_user_id uuid, p_code_id uuid)
RETURNS boolean LANGUAGE plpgsql AS $$
DECLARE consumed_id uuid;
BEGIN
    UPDATE mfa_test.recovery_codes
    SET used_at = now()
    WHERE id = p_code_id
      AND user_id = p_user_id
      AND used_at IS NULL
    RETURNING id INTO consumed_id;
    RETURN consumed_id IS NOT NULL;
END;
$$;

CREATE OR REPLACE FUNCTION mfa_test.consume_challenge(p_user_id uuid, p_token_jti text)
RETURNS boolean LANGUAGE plpgsql AS $$
DECLARE consumed_id uuid;
BEGIN
    UPDATE mfa_test.challenges
    SET consumed_at = now()
    WHERE token_jti = p_token_jti
      AND user_id = p_user_id
      AND consumed_at IS NULL
      AND expires_at > now()
    RETURNING id INTO consumed_id;
    RETURN consumed_id IS NOT NULL;
END;
$$;
