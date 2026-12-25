"""Every function in methods/ agrees with the bank, and a wrong one does not."""

import importlib.util
import pathlib

import pytest

from bank import agrees
from bank.entries import ENTRIES

METHODS = pathlib.Path(__file__).resolve().parent.parent / "methods"


def load(name):
    spec = importlib.util.spec_from_file_location(name, METHODS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)


@pytest.mark.parametrize("name", ENTRIES)
def test_method_agrees_with_the_bank(name):
    agrees(load(name), name)


def test_another_convention_is_reported():
    """Cox regression with Breslow's ties, the default of several programs."""
    from statsmodels.duration.hazard_regression import PHReg

    def breslow(time, event, X):
        fit = PHReg(time, X, status=event, ties="breslow").fit()
        null = PHReg(time, X, status=event, ties="breslow").loglike(0 * fit.params)
        return {"coef": fit.params, "std_err": fit.bse, "lr_statistic": 2 * (fit.llf - null)}

    with pytest.raises(AssertionError) as failure:
        agrees(breslow, "cox_regression")
    assert "coef is -1.509191, published -1.572125" in str(failure.value)
    assert "It follows another convention. Breslow's way with ties." in str(failure.value)
