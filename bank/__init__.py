"""Answers to known problems, by method.

    python -m bank                      checks every function in methods/
    python -m bank kaplan_meier f.py    checks the function `kaplan_meier` of the file f.py

In a test file:

    from bank import agrees

    def test_my_kaplan_meier():
        agrees(my_kaplan_meier, "kaplan_meier")
"""


def agrees(function, method, only=None):
    """Fails, with every reason, if a function does not agree with what is known of a method.

    If it does what another accepted convention does, the message says which one.

    only    the outputs that the function gives, when they are not all those of the method. The
            others are taken from methods/, so that the laws can still be tried on these.
    """
    from .check import against_examples, against_laws, completed, convention_of
    from .entries import ENTRIES

    entry = ENTRIES[method]
    if only:
        function = completed(function, method, only)
    problems = against_examples(function, entry) + against_laws(function, entry)
    if problems:
        other = convention_of(function, method, entry, only)
        if other:
            problems.append(f"It follows another convention. {other.name}. {other.who}")
    assert not problems, "\n- " + "\n- ".join(problems)
