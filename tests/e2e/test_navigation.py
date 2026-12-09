import pytest
from playwright.sync_api import Page, expect

from tests.e2e.pages.catalog import CatalogPage
from tests.e2e.pages.exam import ExamPage


@pytest.mark.smoke
def test_catalog_lists_certifications(page: Page, base_url):
    catalog = CatalogPage(page, base_url).open()
    assert catalog.exam_links().count() > 0


def test_catalog_exam_link_opens_exam(page: Page, base_url):
    CatalogPage(page, base_url).open().exam_links().first.click()
    expect(page.locator('.question-card').first).to_be_visible()


@pytest.mark.parametrize('width', [390, 768, 769, 1280])
def test_catalog_filter_layout(page: Page, base_url, width):
    page.set_viewport_size({'width': width, 'height': 844})
    CatalogPage(page, base_url).open()
    title = page.locator('.page-title').bounding_box()
    intro = page.locator('.catalog-intro').bounding_box()
    select = page.locator('#category-filter').bounding_box()
    if width <= 768:
        assert select['y'] > title['y'] + title['height']
        assert abs(select['width'] - intro['width']) <= 1
    else:
        assert select['x'] > title['x'] + title['width']
        assert select['y'] < title['y'] + title['height'] + 44


@pytest.mark.parametrize('width', [390, 1280])
def test_catalog_category_filter_uses_api_and_restores_all(page: Page, base_url, width):
    page.set_viewport_size({'width': width, 'height': 844})
    CatalogPage(page, base_url).open()
    cards = page.locator('.cert-card')
    total = cards.count()
    category = page.locator('#category-filter')

    with page.expect_response('**/api/certifications/?category=core-foundation') as request:
        category.select_option('core-foundation')
    assert request.value.status == 200
    expect(page.locator('.cert-card:visible')).to_have_count(1)
    expect(page.locator('.cert-card[data-cert-id="ctfl"]')).to_be_visible()
    expect(page.locator('.category-section:visible')).to_have_count(1)
    expect(page.locator('#filter-status')).to_have_text('1 certification(s) found.')

    category.select_option('specialist-technologies-and-approaches')
    expect(page.locator('.cert-card:visible')).to_have_count(7)
    expect(page.locator('.category-section:visible')).to_have_count(1)
    with page.expect_response('**/api/certifications/') as request:
        category.select_option('')
    assert request.value.status == 200
    expect(page.locator('.cert-card:visible')).to_have_count(total)
    overflow = page.evaluate(
        'document.documentElement.scrollWidth - document.documentElement.clientWidth')
    assert overflow <= 1


def test_catalog_filter_reports_empty_results(page: Page, base_url):
    CatalogPage(page, base_url).open()
    page.route('**/api/certifications/?category=*', lambda route: route.fulfill(json=[]))
    page.locator('#category-filter').select_option('core-foundation')
    expect(page.locator('.cert-card:visible')).to_have_count(0)
    expect(page.locator('#filter-status')).to_have_text('No certifications found for this category.')


def test_catalog_filter_failure_preserves_previous_results_and_can_retry(page: Page, base_url):
    CatalogPage(page, base_url).open()
    category = page.locator('#category-filter')
    category.select_option('core-foundation')
    expect(page.locator('.cert-card:visible')).to_have_count(1)

    page.route('**/api/certifications/?category=*', lambda route: route.abort())
    category.select_option('core-advanced')
    expect(page.locator('#filter-status')).to_contain_text('Unable to load certifications')
    expect(category).to_have_value('core-foundation')
    expect(page.locator('.cert-card:visible')).to_have_count(1)

    page.unroute_all()
    category.select_option('core-advanced')
    expect(page.locator('.cert-card:visible')).to_have_count(5)
    expect(page.locator('#filter-status')).to_have_text('5 certification(s) found.')


def test_catalog_filter_ignores_outdated_responses(page: Page, base_url):
    CatalogPage(page, base_url).open()
    page.evaluate('''() => {
        window.filterResponses = [];
        window.fetch = () => new Promise(resolve => window.filterResponses.push(resolve));
    }''')
    category = page.locator('#category-filter')
    category.select_option('core-foundation')
    category.select_option('core-advanced')
    page.evaluate('''async () => {
        filterResponses[1](new Response(JSON.stringify([{id: 'ctal-at'}]), {status: 200}));
        await new Promise(resolve => setTimeout(resolve, 0));
        filterResponses[0](new Response(JSON.stringify([{id: 'ctfl'}]), {status: 200}));
        await new Promise(resolve => setTimeout(resolve, 0));
    }''')
    expect(category).to_have_value('core-advanced')
    expect(page.locator('.cert-card:visible')).to_have_count(1)
    expect(page.locator('.cert-card[data-cert-id="ctal-at"]')).to_be_visible()
    expect(page.locator('.cert-card[data-cert-id="ctfl"]')).to_be_hidden()


MOBILE = {'width': 390, 'height': 844}


def test_mobile_layout_has_no_horizontal_scroll(page: Page, base_url):
    page.set_viewport_size(MOBILE)
    ExamPage(page, base_url).open()
    overflow = page.evaluate(
        'document.documentElement.scrollWidth - document.documentElement.clientWidth')
    assert overflow <= 1
