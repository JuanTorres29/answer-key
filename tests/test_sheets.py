"""The pages of docs/, one per question, say what the bank says."""

import re

import numpy as np
import pytest

from bank.check import call, load
from bank.entries import ENTRIES
from bank.page import expected
from bank.sheets import DOCS, ORDER, SHEETS, files, question


def test_files_are_up_to_date():
    for name, text in files().items():
        assert (DOCS / name).read_text(encoding="utf-8") == text, name


def numbers(text):
    return re.findall(r"−?\d[\d,]*\.\d+|−?\d{1,3}(?:,\d{3})+|\d{3}", text)


@pytest.mark.parametrize("method", ORDER)
def test_the_heading_and_the_code_show_the_answers(method):
    known = question(method)
    answers = [answer["text"] for answer in known["answers"]]
    assert len(set(answers)) == len(answers) > 1
    assert numbers(SHEETS[method].heading)
    assert set(numbers(SHEETS[method].heading)) <= set(answers)
    values = [float(text.replace("−", "-").replace(",", "")) for text in answers]
    decimals = len(answers[0].partition(".")[2])
    for number in expected(known["r"]) + expected(known["python"]):
        assert round(float(number), decimals) in values, number


@pytest.mark.parametrize("method", ORDER)
def test_what_is_seen_before_opening_it(method):
    assert len(SHEETS[method].title) <= 80 and len(SHEETS[method].summary) <= 160


def outputs(method):
    """What each answer gives of each output, in the order of the page."""
    known = question(method)
    order = sorted(range(len(known["answers"])), key=lambda i: float(
        known["answers"][i]["text"].replace("−", "-").replace(",", "")))
    return {one["name"]: [one["gives"][order.index(i)] for i in range(len(order))]
            for one in known["outputs"]}


def says(method, *words):
    sheet = SHEETS[method]
    text = " ".join([sheet.lede, *sheet.which, *(sheet.also[1] if sheet.also else [])])
    for word in words:
        assert word in text, (method, word)


def test_the_other_numbers_of_the_text():
    average = outputs("icc_agreement")["the agreement of the average of the four judges"]
    says("icc_agreement", "{:.3f}, {:.3f} and {:.3f}".format(*average))

    effects = outputs("random_effects")
    low, high = (effects[f"the {end} end of the 95% interval"] for end in ("low", "high"))
    says("random_effects", f"from {low[0]:.2f} to {high[0]:.2f} in the textbook",
         f"from {low[2]:.2f} to {high[2]:.2f} in statsmodels")

    curve = outputs("kaplan_meier")
    share, error = curve["the curve in week 6"][0], curve["the standard error in week 6"]
    says("kaplan_meier", f"{error[1]:.4f} × {share:.3f} = {error[0]:.4f}")
    for low, high in (share * np.exp([-1.959964 * error[1], 1.959964 * error[1]]),
                      share ** np.exp(np.array([1, -1]) * 1.959964 * error[1] / -np.log(share))):
        says("kaplan_meier", f"{low:.3f} to {'1' if high > 1 else f'{high:.3f}'}")

    ratio = outputs("mantel_haenszel")
    ends = [ratio[f"the {end} end of the 95% interval"] for end in ("low", "high")]
    for who, i in (("men", 0), ("women", 1)):
        says("mantel_haenszel", f"from {ends[0][i]:.3f} to {ends[1][i]:.3f} for the {who}")

    whole = outputs("mack_chain_ladder")["the standard error of the whole reserve"]
    says("mack_chain_ladder", "{:,.0f} against {:,.0f}".format(*whole),
         f"{100 * (whole[0] / whole[1] - 1):.1f}%")
    oldest = outputs("mack_chain_ladder")["the standard error of the reserve of 1982"]
    says("mack_chain_ladder", f"by {100 * (oldest[0] / oldest[1] - 1):.0f}%")
    whole = outputs("one_year_reserve_risk")["the one-year error of the whole reserve"]
    says("one_year_reserve_risk", "{:,.0f} against {:,.0f}".format(*whole),
         f"{100 * (whole[1] / whole[0] - 1):.1f}%")


def test_what_the_factor_for_few_groups_adds():
    for example, words in zip(ENTRIES["ols_cluster"].examples, ("500 groups, {:.1f}%",
                                                                "ten years, {:.0f}%")):
        y, X, groups = example.arguments()
        error = call(load("ols_cluster"), (y, X, groups))["std_err"][1]
        g, n, k = len(np.unique(groups)), len(y), X.shape[1]
        without = error / np.sqrt(g / (g - 1) * (n - 1) / (n - k))
        says("ols_cluster", words.format(100 * (error / without - 1)))
    for periods in (30, 300):
        says("newey_west", f"{100 * (np.sqrt(periods / (periods - 2)) - 1):.1f}%")


def test_what_each_command_of_stata_gives():
    own, one, none = (answer["text"] for answer in question("ols_two_way_cluster")["answers"])
    says("ols_two_way_cluster", f"<code>regress</code> gives {own}, <code>reghdfe</code> {one}, "
         f"and <code>ivreg2</code> {none} unless you add <code>small</code>")
    written = {
        line["program"]: "".join(line["parts"])
        for line in question("ols_two_way_cluster")["answers"][1]["write"]
    }
    assert written["Stata, reghdfe"] == "reghdfe y x, vce(cluster g h)"
    assert written["Stata, ivreg2"] == "ivreg2 y x, cluster(g h) small"


@pytest.mark.parametrize("method", ORDER)
def test_a_sheet_stands_on_its_own(method):
    page = files()[f"{SHEETS[method].name}/index.html"]
    assert page.count("the question before") == page.count(">the question before</a>")
    assert ("We ran the R and the Python" in page) == bool(question(method)["python"])
