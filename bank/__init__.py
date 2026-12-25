"""Answers to known problems, by method.

    python -m bank                      checks every function in methods/
    python -m bank kaplan_meier f.py    checks the function `kaplan_meier` of the file f.py

In a test file:

    from bank import agrees

    def test_my_kaplan_meier():
        agrees(my_kaplan_meier, "kaplan_meier")
"""


def agrees(function, method):
    """Fails, with every reason, if a function does not agree with what is known of a method."""
    from .check import against_examples, against_laws
    from .entries import ENTRIES

    entry = ENTRIES[method]
    problems = against_examples(function, entry) + against_laws(function, entry)
    assert not problems, "\n- " + "\n- ".join(problems)
