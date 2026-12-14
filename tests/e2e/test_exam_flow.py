import re

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.pages.chapter import ChapterPage
from tests.e2e.pages.exam import ExamPage


@pytest.fixture
def exam(page: Page, base_url):
    return ExamPage(page, base_url).open()


@pytest.mark.smoke
def test_exam_page_banner_shows_full_certification_name(exam):
    expect(exam.heading).to_contain_text('Certified Tester Foundation Level')
    expect(exam.heading).to_contain_text('CTFL v4.0')


def test_chapter_banner_shows_full_certification_name(page, base_url):
    chapter = ChapterPage(page, base_url).open()
    expect(chapter.heading).to_contain_text('Certified Tester Foundation Level')


@pytest.mark.smoke
def test_timer_is_idle_until_a_duration_is_chosen(exam):
    expect(exam.timer).to_have_text('--:--')
    expect(exam.timer_buttons).to_have_count(2)


def test_timer_buttons_show_native_and_non_native_minutes(exam):
    native = int(exam.timer_buttons.nth(0).get_attribute('data-minutes'))
    extended = int(exam.timer_buttons.nth(1).get_attribute('data-minutes'))
    assert extended > native
    expect(exam.timer_buttons.nth(0)).to_have_text(f'{native} min')
    expect(exam.timer_buttons.nth(1)).to_have_text(f'{extended} min')


@pytest.mark.parametrize('index', [0, 1])
def test_clicking_a_duration_starts_the_countdown(exam, index):
    minutes = int(exam.timer_buttons.nth(index).get_attribute('data-minutes'))
    exam.start_timer(index)
    # Durations of 60+ minutes render as H:MM:SS, shorter ones as MM:SS.
    expect(exam.timer).to_have_text(re.compile(r'^\d+:\d{2}(:\d{2})?$'))
    assert exam.timer.inner_text() != '--:--'
    expect(exam.timer_badge).not_to_have_class(re.compile('timer-idle'))


def test_reset_returns_timer_to_idle(exam):
    exam.start_timer(0)
    exam.reset_button.click()
    expect(exam.timer).to_have_text('--:--')
    expect(exam.timer_badge).to_have_class(re.compile('timer-idle'))


def test_exam_structure_callout_is_shown(exam):
    expect(exam.exam_structure).to_contain_text('Passing Score')


@pytest.mark.parametrize('width', [375, 1280])
def test_question_text_starts_close_to_number(page, base_url, width):
    page.set_viewport_size({'width': width, 'height': 900})
    ExamPage(page, base_url).open()
    spacing = page.locator('.question-header').first.evaluate('''header => {
        const number = header.querySelector('.q-number');
        const text = header.querySelector('.q-stem').firstChild;
        const start = text.textContent.search(/\\S/);
        const range = document.createRange();
        range.setStart(text, start);
        range.setEnd(text, start + 1);
        return {
            distance: range.getBoundingClientRect().left - number.getBoundingClientRect().right,
            rem: parseFloat(getComputedStyle(document.documentElement).fontSize),
        };
    }''')
    assert 0 <= spacing['distance'] <= spacing['rem']


@pytest.mark.parametrize('content', ['.table-responsive', '.q-diagram-container'])
def test_text_after_embedded_content_is_not_indented(exam, content):
    offset = exam.page.locator(f'.q-stem {content}').first.evaluate('''element => {
        const text = element.nextSibling;
        const start = text.textContent.search(/\\S/);
        const range = document.createRange();
        range.setStart(text, start);
        range.setEnd(text, start + 1);
        return range.getBoundingClientRect().left - element.parentElement.getBoundingClientRect().left;
    }''')
    assert abs(offset) <= 1


def test_roman_substatements_have_compact_indentation(exam):
    spacing = exam.page.locator('.q-stem .roman-item').first.evaluate('''item => ({
        distance: item.getBoundingClientRect().left - item.closest('.q-stem').getBoundingClientRect().left,
        rem: parseFloat(getComputedStyle(document.documentElement).fontSize),
    })''')
    assert 0 <= spacing['distance'] <= spacing['rem']


def test_all_correct_answers_pass(exam):
    exam.answer_all_correctly()
    exam.submit()
    exam.expect_status('Passed')


def test_multi_answer_questions_use_checkboxes_and_score_correctly(exam):
    multi = exam.cards.filter(has=exam.page.locator('input[type="checkbox"]'))
    assert multi.count() > 0
    expect(multi.first.locator('input[type="checkbox"]').first).to_be_visible()
    expect(multi.first.locator('input[type="radio"]')).to_have_count(0)
    exam.answer_all_correctly()
    exam.submit()
    expect(exam.wrong).to_have_text('0')


def test_all_wrong_answers_fail(exam):
    exam.answer_all_wrong()
    exam.submit()
    exam.expect_status('Failed')
    expect(exam.right).to_have_text('0')


def test_unanswered_exam_fails_and_reset_restores_pending(exam):
    exam.submit()
    exam.expect_status('Failed')
    expect(exam.right).to_have_text('0')
    expect(exam.wrong).to_have_text('0')
    expect(exam.pending).to_have_text(str(exam.cards.count()))
    expect(exam.cards.first.locator('.answer-content')).not_to_be_empty()
    exam.reset_button.click()
    exam.expect_status('Pending')
    expect(exam.pending).to_have_text('0')
    expect(exam.cards.first.locator('.answer-content')).to_be_empty()
    expect(exam.submit_button).to_be_enabled()


def test_unanswered_question_is_pending(exam):
    unanswered = exam.cards.first
    unanswered_id = int(unanswered.get_attribute('id').removeprefix('card-'))
    for question in exam.answer_key():
        if question['id'] == unanswered_id:
            continue
        card = exam.page.locator(f'#card-{question["id"]}')
        for letter in question['correct_options']:
            card.locator(f'input[value="{letter}"]').check()

    exam.submit()

    expect(exam.right).to_have_text(str(exam.cards.count() - 1))
    expect(exam.wrong).to_have_text('0')
    expect(exam.pending).to_have_text('1')
    exam.expect_status('Passed')
    expect(unanswered.locator('.answer-panel')).to_be_visible()


def test_wrong_and_unanswered_questions_are_counted_separately(exam):
    card = exam.cards.filter(has=exam.page.locator('input[type="radio"]')).first
    question_id = int(card.get_attribute('id').removeprefix('card-'))
    correct = next(q['correct_options'][0] for q in exam.answer_key() if q['id'] == question_id)
    card.locator(f'input:not([value="{correct}"])').first.check()

    exam.submit()

    expect(exam.right).to_have_text('0')
    expect(exam.wrong).to_have_text('1')
    expect(exam.pending).to_have_text(str(exam.cards.count() - 1))


def test_failed_submission_can_be_retried(exam):
    exam.page.route('**/api/exam/**/submit/', lambda route: route.abort())
    exam.submit()
    expect(exam.page.locator('#submit-message')).to_contain_text('Unable to submit')
    expect(exam.submit_button).to_be_enabled()
    for checkbox in exam.page.locator('.status-filter input').all():
        expect(checkbox).to_be_disabled()
    expect(exam.cards.first.locator('input').first).to_be_enabled()
    exam.page.unroute_all()
    exam.submit()
    exam.expect_status('Failed')


def test_submission_avoids_cached_pre_api_script(page, base_url):
    page.route('**/question_list.js', lambda route: route.fulfill(
        body='function submitExam() { document.getElementById("submit-btn").disabled = true; }',
        content_type='application/javascript',
    ))
    exam = ExamPage(page, base_url).open()
    exam.submit()
    exam.expect_status('Failed')
    expect(exam.pending).to_have_text(str(exam.cards.count()))


def test_timer_expiry_submits_via_api(exam):
    exam.start_timer(0)
    exam.page.evaluate('timerSecondsLeft = 1')
    exam.expect_status('Failed')
    expect(exam.pending).to_have_text(str(exam.cards.count()))


def test_reset_ignores_response_from_inflight_submission(exam):
    exam.page.evaluate('''() => {
        window.fetch = () => new Promise(resolve => { window.finishSubmission = resolve; });
    }''')
    exam.submit()
    expect(exam.submit_button).to_be_disabled()
    for checkbox in exam.page.locator('.status-filter input').all():
        expect(checkbox).to_be_disabled()
    exam.reset_button.click()
    exam.page.evaluate('''async () => {
        window.finishSubmission(new Response(JSON.stringify({
            correct: 0, wrong: 0, pending: 40, ungraded: 0,
            status: 'Failed', questions: []
        }), {status: 200}));
        await new Promise(resolve => setTimeout(resolve, 0));
    }''')
    expect(exam.status).to_have_text('Pending')
    expect(exam.pending).to_have_text('0')
    expect(exam.submit_button).to_be_enabled()
    for checkbox in exam.page.locator('.status-filter input').all():
        expect(checkbox).to_be_disabled()


@pytest.mark.parametrize('width', [390, 1280])
def test_status_filters_combine_and_reset(page, base_url, width):
    page.set_viewport_size({'width': width, 'height': 900})
    exam = ExamPage(page, base_url).open()
    filters = {name: page.get_by_role('checkbox', name=f'Filter {name} questions')
               for name in ('correct', 'wrong', 'pending')}
    for checkbox in filters.values():
        expect(checkbox).to_be_checked()
        expect(checkbox).to_be_disabled()

    radio_cards = exam.cards.filter(has=page.locator('input[type="radio"]'))
    correct_card, wrong_card = radio_cards.nth(0), radio_cards.nth(1)
    key = {str(q['id']): q['correct_options'] for q in exam.answer_key()}
    correct_id = correct_card.get_attribute('id').removeprefix('card-')
    wrong_id = wrong_card.get_attribute('id').removeprefix('card-')
    correct_card.locator(f'input[value="{key[correct_id][0]}"]').check()
    wrong_card.locator(f'input:not([value="{key[wrong_id][0]}"])').first.check()
    original_numbers = exam.cards.locator('.q-number').all_text_contents()

    exam.submit()
    expect(exam.right).to_have_text('1')
    expect(exam.wrong).to_have_text('1')
    for checkbox in filters.values():
        expect(checkbox).to_be_enabled()
        expect(checkbox).to_be_checked()
    expect(page.locator('.question-card:visible')).to_have_count(exam.cards.count())

    filters['correct'].uncheck()
    expect(correct_card).to_be_hidden()
    expect(wrong_card).to_be_visible()
    expect(page.locator('.question-card:visible')).to_have_count(exam.cards.count() - 1)
    filters['pending'].uncheck()
    expect(page.locator('.question-card:visible')).to_have_count(1)
    expect(wrong_card).to_be_visible()
    filters['wrong'].uncheck()
    expect(page.locator('.question-card:visible')).to_have_count(0)
    expect(page.locator('#filter-message')).to_have_text('No status selected.')
    filters['correct'].check()
    expect(correct_card).to_be_visible()
    expect(page.locator('.question-card:visible')).to_have_count(1)
    expect(page.locator('#filter-message')).to_be_hidden()
    assert exam.cards.locator('.q-number').all_text_contents() == original_numbers

    if width == 390:
        page.locator('#sidebar-toggle-btn').click()
        expect(page.locator('#exam-sidebar')).to_be_visible()
        assert page.evaluate(
            'document.documentElement.scrollWidth - document.documentElement.clientWidth') <= 1

    exam.reset_button.click()
    expect(page.locator('.question-card:visible')).to_have_count(exam.cards.count())
    for checkbox in filters.values():
        expect(checkbox).to_be_checked()
        expect(checkbox).to_be_disabled()
    assert exam.cards.locator('.q-number').all_text_contents() == original_numbers
    exam.submit()
    expect(exam.pending).to_have_text(str(exam.cards.count()))
    for checkbox in filters.values():
        expect(checkbox).to_be_checked()
        expect(checkbox).to_be_enabled()


def test_status_filters_support_passed_and_ungraded_response_values(exam):
    def alter_response(route):
        response = route.fetch()
        result = response.json()
        result['questions'][0]['status'] = 'passed'
        result['questions'][1]['status'] = 'ungraded'
        result['ungraded'] = 1
        route.fulfill(response=response, json=result)

    exam.page.route('**/api/exam/**/submit/', alter_response)
    exam.submit()
    correct = exam.page.get_by_role('checkbox', name='Filter correct questions')
    pending = exam.page.get_by_role('checkbox', name='Filter pending questions')
    expect(correct).to_be_enabled()
    expect(exam.page.locator('#submit-message')).to_contain_text('Pending filter but not the Pending count')
    correct.uncheck()
    expect(exam.cards.nth(0)).to_be_hidden()
    expect(exam.cards.nth(1)).to_be_visible()
    pending.uncheck()
    expect(exam.cards.nth(1)).to_be_hidden()


def test_invalid_question_status_keeps_filters_disabled_and_allows_retry(exam):
    def alter_response(route):
        response = route.fetch()
        result = response.json()
        result['questions'][0]['status'] = 'unknown'
        route.fulfill(response=response, json=result)

    exam.page.route('**/api/exam/**/submit/', alter_response)
    exam.submit()
    expect(exam.page.locator('#submit-message')).to_contain_text('Invalid question statuses')
    expect(exam.submit_button).to_be_enabled()
    expect(exam.page.locator('.question-card:visible')).to_have_count(exam.cards.count())
    for checkbox in exam.page.locator('.status-filter input').all():
        expect(checkbox).to_be_disabled()
    exam.page.unroute_all()
    exam.submit()
    expect(exam.page.get_by_role('checkbox', name='Filter pending questions')).to_be_enabled()
