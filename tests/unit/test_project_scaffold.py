import pytest

from restaurante.core.exceptions import (
    ApplicationError,
    BusinessRuleError,
    NotFoundError,
)


# Pruebas unitarias
@pytest.mark.unit
def test_application_exceptions_share_common_base():
    assert issubclass(NotFoundError, ApplicationError)
    assert issubclass(BusinessRuleError, ApplicationError)
