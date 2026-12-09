from playwright.sync_api import Page


class CatalogPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.url = f'{base_url}/'

    def open(self):
        self.page.goto(self.url)
        return self

    def exam_links(self):
        return self.page.locator('a[href*="/exam/"]')
