import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import pytest
from selenium.webdriver.support.ui import WebDriverWait

from assessment_pages import (
    CameraPage,
    DashboardPage,
    LoginPage,
    QuestionPage,
    load_answers,
)


@dataclass(frozen=True)
class AssessmentFlow:
    name: str
    email_variable: str
    password_variable: str
    dashboard_routes: tuple[str, ...]
    repeats_question: bool = False
    random_answers: bool = False

    @property
    def credentials_available(self) -> bool:
        return bool(
            os.getenv(self.email_variable) and os.getenv(self.password_variable)
        )


FLOWS = (
    AssessmentFlow(
        "admin", "ASSESSMENT_ADMIN_EMAIL", "ASSESSMENT_ADMIN_PASSWORD",
        ("/dashboard",),
    ),
    AssessmentFlow(
        "client", "ASSESSMENT_CLIENT_EMAIL", "ASSESSMENT_CLIENT_PASSWORD",
        ("/dashboard-client",),
    ),
    AssessmentFlow(
        "client_random",
        "ASSESSMENT_CLIENT_RANDOM_EMAIL",
        "ASSESSMENT_CLIENT_RANDOM_PASSWORD",
        ("/dashboard-client",),
        random_answers=True,
    ),
    AssessmentFlow(
        "employee", "ASSESSMENT_EMPLOYEE_EMAIL", "ASSESSMENT_EMPLOYEE_PASSWORD",
        ("/dashboard-employed",),
    ),
    AssessmentFlow(
        "candidate", "ASSESSMENT_CANDIDATE_EMAIL",
        "ASSESSMENT_CANDIDATE_PASSWORD",
        ("/dashboard-candidate", "/dashboard-employed"),
    ),
    AssessmentFlow(
        "candidate_loop",
        "ASSESSMENT_CANDIDATE_LOOP_EMAIL",
        "ASSESSMENT_CANDIDATE_LOOP_PASSWORD",
        ("/dashboard-candidate", "/dashboard-employed"),
        repeats_question=True,
    ),
)


def _question_limit() -> int:
    value = int(os.getenv("ASSESSMENT_QUESTION_LIMIT", "1"))
    if not 1 <= value <= 300:
        raise ValueError("ASSESSMENT_QUESTION_LIMIT debe estar entre 1 y 300")
    return value


@pytest.mark.integration
@pytest.mark.parametrize(
    "flow",
    [
        pytest.param(
            flow,
            id=flow.name,
            marks=pytest.mark.skipif(
                not flow.credentials_available,
                reason="Faltan las variables de entorno de credenciales del flujo",
            ),
        )
        for flow in FLOWS
    ],
)
def test_assessment_flow(flow, driver):
    base_url = os.getenv(
        "ASSESSMENT_BASE_URL", "https://dev.app.thehigher.net"
    ).rstrip("/")
    email = os.environ[flow.email_variable]
    password = os.environ[flow.password_variable]

    login_page = LoginPage(driver)
    login_page.open(base_url)
    login_page.login(email, password)

    WebDriverWait(driver, 20).until(
        lambda browser: urlparse(browser.current_url).path.rstrip("/")
        in flow.dashboard_routes
    )
    assert urlparse(driver.current_url).path.rstrip("/") in flow.dashboard_routes

    DashboardPage(driver).open_assessment(flow.name)
    CameraPage(driver).continue_to_questionnaire()
    question_page = QuestionPage(driver)
    answers_path = Path(
        os.getenv("ASSESSMENT_ANSWERS_FILE", "respuestas_assessment.txt")
    )
    answers = load_answers(answers_path) if answers_path.is_file() else {}
    question_limit = _question_limit()

    for _ in range(question_limit):
        question_number, question_text = question_page.current_question()
        assert question_text.strip()
        question_page.choose_answer(
            answers, question_number, random_answer=flow.random_answers
        )

        if flow.repeats_question:
            next_number, _ = question_page.next_question(question_number)
            assert next_number == question_number + 1
            returned_number, _ = question_page.previous_question(question_number)
            assert returned_number == question_number
            question_page.choose_answer(answers, question_number)

        next_number, next_text = question_page.next_question(question_number)
        assert next_number == question_number + 1
        assert next_text.strip()
