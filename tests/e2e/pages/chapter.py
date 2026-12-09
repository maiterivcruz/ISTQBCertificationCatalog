from playwright.sync_api import Page


class ChapterPage:
    def __init__(self, page: Page, base_url: str, cert_id='ctfl', number=1):
        self.page = page
        self.url = f'{base_url}/chapter/{cert_id}/{number}/'
        self.heading = page.locator('header h1')

    def open(self):
        self.page.goto(self.url)
        return self
