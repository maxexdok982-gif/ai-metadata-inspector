import pytest

from app.gui.settings import AppSettings


def test_default_history_disabled(tmp_path):
    settings = AppSettings(tmp_path / "settings.ini")

    assert settings.history_enabled is False


def test_default_language(tmp_path):
    settings = AppSettings(tmp_path / "settings.ini")

    assert settings.language == "en"


def test_history_persistence(tmp_path):
    path = tmp_path / "settings.ini"

    settings = AppSettings(path)
    settings.history_enabled = True

    restored = AppSettings(path)

    assert restored.history_enabled is True


def test_language_persistence(tmp_path):
    path = tmp_path / "settings.ini"

    settings = AppSettings(path)
    settings.language = "ru"

    restored = AppSettings(path)

    assert restored.language == "ru"


def test_invalid_language(tmp_path):
    settings = AppSettings(tmp_path / "settings.ini")

    with pytest.raises(ValueError):
        settings.language = "invalid"


def test_invalid_stored_language(tmp_path):
    settings = AppSettings(tmp_path / "settings.ini")

    settings.storage.setValue("interface/language", "invalid")

    settings.storage.sync()

    assert settings.language == "en"
