import pytest

import i18n


@pytest.fixture(autouse=True)
def default_test_language():
    """Большинство существующих тестов проверяет русские сообщения."""
    i18n.set_language("ru")
    yield
    i18n.set_language(i18n.DEFAULT_LANGUAGE)
