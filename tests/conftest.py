import os
import tempfile

import pytest

# Las pruebas no escriben en el `log/` del proyecto. Antes de importar la aplicación.
os.environ["LOG_DIR"] = tempfile.mkdtemp(prefix="restaurante-log-")


@pytest.fixture
def sample_name() -> str:
    return "Recurso de ejemplo"
