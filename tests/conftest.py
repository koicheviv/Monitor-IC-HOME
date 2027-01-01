import pytest

import custom_components.monitor_ic_home  # noqa: F401  (before the test package brings its own folder)


@pytest.fixture(autouse=True)
def _enable(enable_custom_integrations):
    yield
