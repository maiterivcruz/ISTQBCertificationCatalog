from playwright.sync_api import Page, expect


class CatalogPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.url = f'{base_url}/'

    def open(self):
        self.page.goto(self.url)
        return self

    def exam_links(self):
        return self.page.locator('a[href*="/exam/"]')


class ExamPage:
    def __init__(self, page: Page, base_url: str, cert_id='ctfl', exam='A'):
        self.page = page
        self.url = f'{base_url}/exam/{cert_id}/{exam}/'
        self.heading = page.locator('header h1')
        self.timer = page.locator('#timer-count')
        self.timer_badge = page.locator('#timer-badge')
        self.timer_buttons = page.locator('.timer-btn')
        self.submit_button = page.locator('#submit-btn')
        self.reset_button = page.locator('.btn-reset')
        self.status = page.locator('#status-text')
        self.right = page.locator('#right-count')
        self.wrong = page.locator('#wrong-count')
        self.pending = page.locator('#pending-count')
        self.cards = page.locator('.question-card')
        self.exam_structure = page.locator('.exam-structure')

    def open(self):
        self.page.goto(self.url)
        return self

    def start_timer(self, index):
        self.timer_buttons.nth(index).click()

    def answer_key(self):
        return self.page.evaluate('''async () => {
            const response = await fetch(document.body.dataset.submitUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': document.querySelector('[name="csrfmiddlewaretoken"]').value,
                },
                body: JSON.stringify({answers: {}}),
            });
            if (!response.ok) throw new Error(`Answer key request failed: ${response.status}`);
            return (await response.json()).questions;
        }''')

    def answer_all_correctly(self):
        for question in self.answer_key():
            card = self.page.locator(f'#card-{question["id"]}')
            for letter in question['correct_options']:
                card.locator(f'input[value="{letter}"]').check()

    def answer_all_wrong(self):
        for question in self.answer_key():
            card = self.page.locator(f'#card-{question["id"]}')
            options = card.locator('input')
            for j in range(options.count()):
                if options.nth(j).get_attribute('value') not in question['correct_options']:
                    options.nth(j).check()
                    break

    def submit(self):
        self.submit_button.click()

    def expect_status(self, text):
        expect(self.status).to_have_text(text)


class ChapterPage:
    def __init__(self, page: Page, base_url: str, cert_id='ctfl', number=1):
        self.page = page
        self.url = f'{base_url}/chapter/{cert_id}/{number}/'
        self.heading = page.locator('header h1')

    def open(self):
        self.page.goto(self.url)
        return self
