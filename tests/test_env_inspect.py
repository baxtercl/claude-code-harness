import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("env_inspect", ROOT / "tools" / "env_inspect.py")
env_inspect = importlib.util.module_from_spec(spec)
spec.loader.exec_module(env_inspect)

SAMPLE = """
# comment
DEBUG=true
WORKERS=4
DATABASE_URL=postgresql://app_user:s3cr3t@localhost:5432/app
OPENAI_API_KEY=sk-abcdef1234567890
export FEATURE_X=off
EMPTY=
"""


def test_keeps_safe_values_and_redacts_secrets():
    out = dict(line.split("=", 1) for line in env_inspect.inspect(SAMPLE))
    assert out["DEBUG"] == "true"
    assert out["WORKERS"] == "4"
    assert out["FEATURE_X"] == "off"
    assert out["DATABASE_URL"] == "postgresql://app_user:***@localhost:5432/app"
    assert out["OPENAI_API_KEY"] == "***REDACTED*** (19 chars)"
    assert out["EMPTY"] == ""


def test_never_prints_a_secret():
    text = "\n".join(env_inspect.inspect(SAMPLE))
    assert "s3cr3t" not in text
    assert "sk-abcdef" not in text


def test_keeps_each_url_of_a_comma_separated_list():
    out = env_inspect.inspect("CORS_ORIGINS=http://localhost:5173,https://app.example.com")
    assert out == ["CORS_ORIGINS=http://localhost:5173,https://app.example.com"]


def test_a_list_with_credentials_is_redacted_whole():
    out = env_inspect.inspect("ORIGINS=http://localhost:5173,https://u:pw@app.example.com")
    assert out == ["ORIGINS=***REDACTED*** (50 chars)"]


def test_a_list_that_is_not_all_urls_is_redacted_whole():
    out = env_inspect.inspect("MIXED=http://localhost:5173,s3cr3t")
    assert out == ["MIXED=***REDACTED*** (28 chars)"]


def test_an_unparseable_port_is_redacted_instead_of_crashing():
    out = env_inspect.inspect("BROKEN=http://u:pw@host:notaport/db")
    assert out == ["BROKEN=***REDACTED*** (28 chars)"]


def test_a_password_with_a_comma_and_a_url_is_not_split_into_a_list():
    out = env_inspect.inspect("DATABASE_URL=postgresql://app:1234,https://tail@h/x")
    assert out == ["DATABASE_URL=***REDACTED*** (38 chars)"]
    assert "1234" not in out[0] and "tail" not in out[0]


def test_a_token_used_as_the_url_username_is_masked():
    out = env_inspect.inspect("SENTRY_DSN=https://ghp_FAKE123@o1.ingest.example.com/42")
    assert out == ["SENTRY_DSN=https://***@o1.ingest.example.com/42"]
