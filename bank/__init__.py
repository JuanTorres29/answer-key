"""Answers to known problems, by method.

    python -m bank                      checks every function in methods/
    python -m bank kaplan_meier f.py    checks the function `kaplan_meier` of the file f.py

In a test file:

    from bank import agrees

    def test_my_kaplan_meier():
        agrees(my_kaplan_meier, "kaplan_meier")

If you follow another accepted convention, write it in the test:

        agrees(my_cox, "cox_regression", convention="Breslow")
"""


def agrees(function, method, only=None, convention=None):
    """Fails, with every reason, if a function does not agree with what is known of a method.

    If it does what another accepted convention does, the message says which one.

    only        the outputs that the function gives, when they are not all those of the method.
                The others are filled in, so that the laws can still be tried on these.
    convention  some words from the name of another accepted convention, as the key writes it. The
                function then has to follow that one.
    """
    from .check import against_convention, against_examples, against_laws, completed
    from .check import convention_of, load, named
    from .entries import ENTRIES

    entry = ENTRIES[method]
    if convention:
        other = named(method, convention)
        problems = against_convention(function, method, entry, other, only)
    else:
        if only:
            function = completed(function, load(method), only)
        problems = against_examples(function, entry) + against_laws(function, entry)
        other = convention_of(function, method, entry, only) if problems else None
        if other:
            words = other.name.split(",")[0].split(":")[0]
            problems.append(f"It follows another convention. {other.name}. {other.who}")
            problems.append(f'If that is the one you want, write it down: convention="{words}"')
    assert not problems, "\n- " + "\n- ".join(problems)
