"""Answers to known problems, by method.

    python -m bank                      checks every function in methods/
    python -m bank kaplan_meier f.py    checks the function `kaplan_meier` of the file f.py

In a test file:

    from bank import agrees

    def test_my_kaplan_meier():
        agrees(my_kaplan_meier, "kaplan_meier")
"""


def agrees(function, method):
    """Fails, with every reason, if a function does not agree with what is known of a method.

    If it does what another accepted convention does, the message says which one.
    """
    from .check import against_examples, against_laws, convention_of
    from .entries import ENTRIES

    entry = ENTRIES[method]
    problems = against_examples(function, entry) + against_laws(function, entry)
    if problems:
        other = convention_of(function, method, entry)
        if other:
            problems.append(f"It follows another convention. {other.name}. {other.who}")
    assert not problems, "\n- " + "\n- ".join(problems)
