from unittest.mock import Mock

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from assessment_pages import QuestionPage, load_answers


def test_load_answers_reads_numbered_entries(tmp_path):
    answer_file = tmp_path / "answers.txt"
    answer_file.write_text(
        "RESPUESTAS\n1. Agree\n\n2. Somewhat Disagree\n",
        encoding="utf-8",
    )

    assert load_answers(answer_file) == {
        1: "Agree",
        2: "Somewhat Disagree",
    }


def test_load_answers_returns_empty_mapping_for_empty_file(tmp_path):
    answer_file = tmp_path / "answers.txt"
    answer_file.write_text("", encoding="utf-8")

    assert load_answers(answer_file) == {}


def test_current_question_parses_numbered_title():
    driver = Mock(spec=WebDriver)
    driver.find_element.return_value.text = "12. Sample question"

    assert QuestionPage(driver).current_question() == (
        12,
        "12. Sample question",
    )


def test_current_question_rejects_title_without_question_number():
    driver = Mock(spec=WebDriver)
    driver.find_element.return_value.text = "Sample question"

    with pytest.raises(AssertionError, match="no contiene número"):
        QuestionPage(driver).current_question()
