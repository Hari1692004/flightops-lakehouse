import pytest

from flightops import config
from flightops.storage.session import spark_session


@pytest.fixture(scope="session")
def spark(tmp_path_factory):
    config.LAKE = tmp_path_factory.mktemp("lake")
    s = spark_session()
    yield s
    s.stop()
