import random
import re
from pathlib import Path

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


ANSWER_SELECTORS = (
    ".col-6:nth-child(1) .font-avenir-book",
    ".col-6:nth-child(2) .font-avenir-book",
    ".col-6:nth-child(3) .font-avenir-book",
    ".col-6:nth-child(4) > .box-shadow",
)
ANSWER_LABELS = (
    "Agree",
    "Somewhat Agree",
    "Somewhat Disagree",
    "Disagree",
)
NEXT_BUTTON = (
    "//button[contains(@class,'btn-blue-light') and "
    "contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', "
    "'abcdefghijklmnopqrstuvwxyz'), 'next')]"
)
BACK_BUTTON = (
    "//button[contains(@class,'btn-blue-light') and "
    "contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', "
    "'abcdefghijklmnopqrstuvwxyz'), 'back')]"
)
QUESTION_SELECTORS = (
    "h1[_ngcontent-wey-c19]",
    ".assessment-question-title",
    "h1.assessment-question-title",
    "h1",
)


class BasePage:
    def __init__(self, driver: WebDriver, timeout: int = 20) -> None:
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def click(self, locator: tuple[str, str]) -> None:
        element = self.wait.until(EC.element_to_be_clickable(locator))
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", element
        )
        self.wait.until(EC.element_to_be_clickable(locator)).click()


class LoginPage(BasePage):
    def open(self, base_url: str) -> None:
        self.driver.get(f"{base_url.rstrip('/')}/login")
        self.wait.until(EC.visibility_of_element_located((By.ID, "email")))

    def login(self, email: str, password: str) -> None:
        email_input = self.wait.until(
            EC.element_to_be_clickable((By.ID, "email"))
        )
        email_input.clear()
        email_input.send_keys(email)

        password_input = self.wait.until(
            EC.element_to_be_clickable((By.ID, "password"))
        )
        password_input.clear()
        password_input.send_keys(password)

        self.click((By.CSS_SELECTOR, ".mb-2"))


class DashboardPage(BasePage):
    ASSESSMENT_LINK = (
        By.XPATH,
        "//div[contains(@class, 'cursor')]//img[contains(@src, "
        "'Dashboard_Grey.svg')]/parent::div",
    )
    ASSESS_BUTTON = (
        By.XPATH,
        "//button[contains(@class,'btn-blue-light') and contains(.,'Assess')]",
    )
    PROCEED_BUTTON = (
        By.XPATH,
        "//button[contains(@class,'btn-blue-light') and "
        "contains(.,'Proceed to Assessment')]",
    )

    def open_assessment(self, flow: str) -> None:
        if flow == "admin":
            self.click(self.ASSESSMENT_LINK)
            return

        if flow in {"candidate", "candidate_loop"} and (
            "/dashboard-candidate" in self.driver.current_url
        ):
            self.click(self.ASSESS_BUTTON)

        self.click(self.PROCEED_BUTTON)


class CameraPage(BasePage):
    def continue_to_questionnaire(self) -> None:
        self.click((By.CSS_SELECTOR, ".actionBtn > img"))
        continue_button = (
            By.XPATH,
            "//button[contains(@class,'btn-blue-light') and "
            "contains(.,'Continue')]",
        )
        self.click(continue_button)
        self.wait.until(self._question_is_present)

    def _question_is_present(self, driver: WebDriver) -> bool:
        return QuestionPage.find_question_text(driver) is not None


class QuestionPage(BasePage):
    @staticmethod
    def find_question_text(driver: WebDriver) -> str | None:
        for selector in QUESTION_SELECTORS:
            try:
                text = driver.find_element(By.CSS_SELECTOR, selector).text.strip()
            except NoSuchElementException:
                continue
            if text:
                return text
        return None

    def current_question(self) -> tuple[int, str]:
        text = self.wait.until(lambda driver: self.find_question_text(driver))
        assert text is not None
        match = re.match(r"\s*(\d+)\.\s*(.*)", text)
        assert match is not None, f"El título no contiene número de pregunta: {text!r}"
        return int(match.group(1)), text

    def choose_answer(
        self,
        answers: dict[int, str],
        question_number: int,
        random_answer: bool = False,
    ) -> str:
        answer = random.choice(ANSWER_LABELS) if random_answer else answers.get(
            question_number
        )
        if answer not in ANSWER_LABELS:
            answer = random.choice(ANSWER_LABELS)
        selector = ANSWER_SELECTORS[ANSWER_LABELS.index(answer)]
        self.click((By.CSS_SELECTOR, selector))
        return answer

    def next_question(self, current_number: int) -> tuple[int, str]:
        self.click((By.XPATH, NEXT_BUTTON))
        next_question = self.wait.until(
            lambda browser: self._question_after(
                current_number, browser
            )
        )
        return next_question

    def previous_question(self, target_number: int) -> tuple[int, str]:
        self.click((By.XPATH, BACK_BUTTON))
        return self.wait.until(
            lambda browser: self._question_number_is(target_number, browser)
        )

    def _question_after(
        self, current_number: int, driver: WebDriver
    ) -> tuple[int, str] | bool:
        text = self.find_question_text(driver)
        if text is None:
            return False
        match = re.match(r"\s*(\d+)\.\s*(.*)", text)
        if match is None:
            return False
        number = int(match.group(1))
        return (number, text) if number != current_number else False

    def _question_number_is(
        self, expected_number: int, driver: WebDriver
    ) -> tuple[int, str] | bool:
        text = self.find_question_text(driver)
        if text is None:
            return False
        match = re.match(r"\s*(\d+)\.\s*(.*)", text)
        if match is None or int(match.group(1)) != expected_number:
            return False
        return expected_number, text


def load_answers(path: str | Path) -> dict[int, str]:
    answers: dict[int, str] = {}
    answer_pattern = re.compile(r"^\s*(\d+)\.\s*(.*?)\s*$")
    with Path(path).open(encoding="utf-8") as answer_file:
        for line in answer_file:
            match = answer_pattern.match(line)
            if match:
                answers[int(match.group(1))] = match.group(2)
    return answers
