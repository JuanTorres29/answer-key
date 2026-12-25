"""The page in docs/ says what the bank and the study say."""

import json

from bank.page import FILE, content, expected, read
from test_export import same

TEXT = " ".join((FILE.parent / "index.html").read_text(encoding="utf-8").split())


def kept():
    text = FILE.read_text(encoding="utf-8")
    return json.loads(text.removeprefix("const KEYS = ").rstrip().removesuffix(";"))


def count(name, column, **where):
    return sum(
        int(row[column]) for row in read(name) if all(row[k] == v for k, v in where.items())
    )


def test_file_is_up_to_date():
    assert same(kept(), json.loads(json.dumps(content())))


def test_each_answer_is_another_number_and_says_how_to_get_it():
    for question in kept()["questions"]:
        answers = question["answers"]
        assert len({answer["text"] for answer in answers}) == len(answers) > 1
        assert all(answer["write"] for answer in answers)


def test_code_of_the_page_shows_answers_of_the_page():
    for question in kept()["questions"]:
        answers = [float(a["text"].replace("−", "-").replace(",", "")) for a in question["answers"]]
        decimals = len(question["answers"][0]["text"].partition(".")[2])
        for number in expected(question["r"]) + expected(question["python"]):
            assert round(float(number), decimals) in answers, (question["id"], number)


def test_counts_of_the_text():
    questions = kept()["questions"]
    answers = sum(len(question["answers"]) for question in questions)
    assert len(questions) == 9 and f"Nine questions on published data, {answers} answers" in TEXT
    for condition in ("short", "full", "key"):
        right = sum(count("write.csv", "right", assistant=who, condition=condition)
                    for who in ("haiku", "sonnet"))
        assert f"<td>{right} of 96</td>" in TEXT
    known = count("asked.csv", "right", assistant="haiku", condition="alone", kind="default")
    assert f"Haiku knew what {known} of them do by default" in TEXT
    before, after = (
        [count("asked.csv", "right", assistant=who, condition=condition, kind="match")
         for who in ("haiku", "sonnet")] for condition in ("alone", "skill")
    )
    assert (f"Haiku went from {before[0]} right answers to {after[0]}, and Sonnet from "
            f"{before[1]} to {after[1]}") in TEXT
