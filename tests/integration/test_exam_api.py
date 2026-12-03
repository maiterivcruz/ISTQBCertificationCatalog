import json

import pytest
from django.test import Client

from questions.models import ExamStructure, Question

pytestmark = [pytest.mark.integration, pytest.mark.django_db]
URL = '/api/exam/ctfl/A/submit/'


@pytest.fixture
def exam_questions():
    Question.objects.filter(certification='ctfl', exam='A').delete()
    ExamStructure.objects.filter(certification='ctfl').delete()
    ExamStructure.objects.create(
        certification='ctfl', num_questions=3, total_points=4, passing_score=3,
        minutes=60, minutes_extended=75,
    )
    return [
        Question.objects.create(certification='ctfl', exam='A', order=1,
                                text='Single?\na) A\nb) B', correct_option='a',
                                answer='Explanation <script>alert(1)</script> K1 2'),
        Question.objects.create(certification='ctfl', exam='A', order=2,
                                text='Multiple?\na) A\nb) B\nc) C', correct_option='a,c',
                                answer='Explanation K1 1'),
        Question.objects.create(certification='ctfl', exam='A', order=3,
                                text='Last?\na) A\nb) B', correct_option='b',
                                answer='Explanation K1 1'),
    ]


def submit(client, answers):
    return client.post(URL, data=json.dumps({'answers': answers}), content_type='application/json')


def test_submission_grades_answers_and_pending_with_weighted_points(client, exam_questions):
    first, multi, last = exam_questions
    result = submit(client, {str(first.id): ['a'], str(multi.id): ['c', 'a']}).json()
    assert (result['correct'], result['wrong'], result['pending'], result['ungraded']) == (2, 0, 1, 0)
    assert (result['earned_points'], result['max_points'], result['status']) == (3, 4, 'Passed')
    assert [q['status'] for q in result['questions']] == ['correct', 'correct', 'pending']
    assert result['questions'][1]['correct_options'] == ['a', 'c']
    assert '&lt;script&gt;' in result['questions'][0]['explanation_html']

    result = submit(client, {str(first.id): ['a'], str(multi.id): ['a']}).json()
    assert (result['correct'], result['wrong'], result['pending']) == (1, 1, 1)
    assert (result['earned_points'], result['max_points'], result['status']) == (2, 4, 'Failed')


def test_missing_answer_key_is_reported_without_affecting_score(client, exam_questions):
    first, multi, last = exam_questions
    last.correct_option = ''
    last.save()
    result = submit(client, {str(first.id): ['a'], str(last.id): ['b']}).json()
    assert (result['correct'], result['wrong'], result['pending'], result['ungraded']) == (1, 0, 1, 1)
    assert (result['earned_points'], result['max_points']) == (2, 3)
    assert result['questions'][2]['status'] == 'ungraded'
    assert result['questions'][2]['correct_options'] == []


@pytest.mark.parametrize('answers', [
    {'999999999': ['a']},
    {'first': ['a']},
    {'FIRST_ID': ['a', 'a']},
    {'FIRST_ID': ['z']},
    {'FIRST_ID': ['a', 'b']},
    {'FIRST_ID': ['c']},
    {'FIRST_ID': 'a'},
])
def test_invalid_answers_are_rejected(client, exam_questions, answers):
    answers = {str(exam_questions[0].id) if key == 'FIRST_ID' else key: value
               for key, value in answers.items()}
    assert submit(client, answers).status_code == 400


def test_bad_requests_unknown_exams_and_methods(client, exam_questions):
    assert client.post(URL, data='{', content_type='application/json').status_code == 400
    assert client.post(URL, data='{}', content_type='application/json').status_code == 400
    assert client.get(URL).status_code == 405
    assert client.post('/api/exam/ctfl/Z/submit/', data='{}', content_type='application/json').status_code == 404
    assert client.post('/api/exam/not-a-cert/A/submit/', data='{}', content_type='application/json').status_code == 404


def test_page_hides_answers_and_csrf_is_required(exam_questions):
    client = Client(enforce_csrf_checks=True, HTTP_HOST='localhost')
    page = client.get('/exam/ctfl/A/')
    assert b'data-correct' not in page.content
    assert b'Explanation &lt;script&gt;' not in page.content
    assert submit(client, {}).status_code == 403
    token = client.cookies['csrftoken'].value
    response = client.post(URL, data=json.dumps({'answers': {}}),
                           content_type='application/json', HTTP_X_CSRFTOKEN=token)
    assert response.status_code == 200
