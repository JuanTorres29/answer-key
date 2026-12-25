"""Every function in methods/ agrees with the bank, and one that does something else does not."""

import pytest
from statsmodels.duration.hazard_regression import PHReg

from bank import agrees
from bank.check import load
from bank.entries import ENTRIES


@pytest.mark.parametrize("name", ENTRIES)
def test_method_agrees_with_the_bank(name):
    agrees(load(name), name)


def cox(ties):
    """The Cox regression of statsmodels, which does not give the likelihood ratio."""

    def fit(time, event, X):
        result = PHReg(time, X, status=event, ties=ties).fit()
        return {"coef": result.params, "std_err": result.bse}

    return fit


def test_a_package_with_the_right_option_agrees():
    agrees(cox("efron"), "cox_regression", only=["coef", "std_err"])


def test_another_convention_is_reported():
    """Breslow's way with ties is what several programs do by default."""
    with pytest.raises(AssertionError) as failure:
        agrees(cox("breslow"), "cox_regression", only=["coef", "std_err"])
    assert "coef is -1.509191, published -1.572125" in str(failure.value)
    assert "It follows another convention. Breslow's way with ties." in str(failure.value)
    assert 'write it down: convention="Breslow\'s way with ties"' in str(failure.value)


def test_another_convention_can_be_chosen():
    agrees(cox("breslow"), "cox_regression", only=["coef", "std_err"], convention="Breslow")


def test_and_then_it_has_to_be_that_one():
    with pytest.raises(AssertionError, match="coef is -1.572125, and that way gives -1.509191"):
        agrees(cox("efron"), "cox_regression", only=["coef", "std_err"], convention="Breslow")


@pytest.mark.parametrize("words, many", [("Peto", "none"), ("way with ties", "more than one")])
def test_the_words_have_to_name_one(words, many):
    with pytest.raises(ValueError, match=f"in the name of {many} of these conventions"):
        agrees(cox("efron"), "cox_regression", convention=words)


def test_a_missing_output_is_reported():
    with pytest.raises(AssertionError, match="does not give lr_statistic"):
        agrees(cox("efron"), "cox_regression")
