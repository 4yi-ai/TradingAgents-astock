"""Platform env-driven defaults (#hosting): LLM_PROVIDER / BACKEND_URL /
OPENAI_API_BASE / TEXT_MODEL 等环境变量应能预配置 DEFAULT_CONFIG，
使托管平台（如 xclaw App Catalog）注入网关配置后无需用户手动设置。"""

import importlib
import os
from unittest import mock

import tradingagents.default_config as default_config


def _reload_with_env(env: dict) -> dict:
    with mock.patch.dict(os.environ, env, clear=False):
        importlib.reload(default_config)
        return dict(default_config.DEFAULT_CONFIG)


def teardown_module() -> None:
    # Restore module state for other tests once this module is done.
    importlib.reload(default_config)


_PLATFORM_ENV_KEYS = (
    "LLM_PROVIDER",
    "BACKEND_URL",
    "OPENAI_API_BASE",
    "OPENAI_BASE_URL",
    "TEXT_MODEL",
    "DEEP_THINK_MODEL",
    "QUICK_THINK_MODEL",
)


def _clean_env(extra: dict) -> dict:
    env = {key: "" for key in _PLATFORM_ENV_KEYS}
    env.update(extra)
    return env


def test_defaults_unchanged_without_platform_env():
    config = _reload_with_env(_clean_env({}))
    assert config["llm_provider"] == "openai"
    assert config["deep_think_llm"] == "gpt-5.4"
    assert config["quick_think_llm"] == "gpt-5.4-mini"
    assert config["backend_url"] is None


def test_llm_provider_from_env():
    config = _reload_with_env(_clean_env({"LLM_PROVIDER": "openai_compatible"}))
    assert config["llm_provider"] == "openai_compatible"


def test_backend_url_prefers_backend_url_then_openai_api_base():
    config = _reload_with_env(
        _clean_env(
            {
                "BACKEND_URL": "https://gw.example/v1",
                "OPENAI_API_BASE": "https://other.example/v1",
            }
        )
    )
    assert config["backend_url"] == "https://gw.example/v1"

    config = _reload_with_env(
        _clean_env({"OPENAI_API_BASE": "https://platform.example/api/v1"})
    )
    assert config["backend_url"] == "https://platform.example/api/v1"

    config = _reload_with_env(
        _clean_env({"OPENAI_BASE_URL": "https://alias.example/v1"})
    )
    assert config["backend_url"] == "https://alias.example/v1"


def test_text_model_sets_both_think_models():
    config = _reload_with_env(_clean_env({"TEXT_MODEL": "kimi-k2.5"}))
    assert config["deep_think_llm"] == "kimi-k2.5"
    assert config["quick_think_llm"] == "kimi-k2.5"


def test_specific_think_models_override_text_model():
    config = _reload_with_env(
        _clean_env(
            {
                "TEXT_MODEL": "kimi-k2.5",
                "DEEP_THINK_MODEL": "glm-5",
                "QUICK_THINK_MODEL": "deepseek-v4",
            }
        )
    )
    assert config["deep_think_llm"] == "glm-5"
    assert config["quick_think_llm"] == "deepseek-v4"


def test_openai_api_base_alone_implies_openai_compatible():
    # A hosting platform that injects only OPENAI_API_BASE + OPENAI_API_KEY
    # (no explicit LLM_PROVIDER) intends the generic chat/completions path.
    config = _reload_with_env(
        _clean_env({"OPENAI_API_BASE": "https://gw.example/api/v1"})
    )
    assert config["llm_provider"] == "openai_compatible"


def test_backend_url_alone_keeps_openai_default():
    # BACKEND_URL is the repo's long-standing proxy convention for official
    # providers — it must NOT flip the provider.
    config = _reload_with_env(_clean_env({"BACKEND_URL": "https://proxy.example/v1"}))
    assert config["llm_provider"] == "openai"


def test_explicit_llm_provider_wins_over_api_base_inference():
    config = _reload_with_env(
        _clean_env(
            {"OPENAI_API_BASE": "https://gw.example/api/v1", "LLM_PROVIDER": "openai"}
        )
    )
    assert config["llm_provider"] == "openai"
