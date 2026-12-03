import pytest

from questions.views import CERTIFICATIONS

pytestmark = pytest.mark.integration
URL = '/api/certifications/'


def test_list_returns_catalog_certifications(client):
    response = client.get(URL)
    assert response.status_code == 200
    certifications = response.json()
    expected_ids = [cert['id'] for section in CERTIFICATIONS for cert in section['items']]
    assert [cert['id'] for cert in certifications] == expected_ids
    ctfl = next(cert for cert in certifications if cert['id'] == 'ctfl')
    assert ctfl['title'] == 'Certified Tester Foundation Level'
    assert ctfl['category'] == 'Core – Foundation'
    assert ctfl['category_slug'] == 'core-foundation'


@pytest.mark.parametrize(('category', 'expected_ids'), [
    ('core-foundation', {'ctfl'}),
    ('Core – Foundation', {'ctfl'}),
    ('CORE ADVANCED', {'ctal-at', 'ctal-ta', 'ctal-tae', 'ctal-tm', 'ctal-tta'}),
    ('specialist-technologies-and-approaches',
     {'ct-ai', 'ct-qdo', 'ct-genai', 'ct-mat', 'ct-mbt', 'ct-tas', 'ct-atlas'}),
])
def test_filter_by_category(client, category, expected_ids):
    response = client.get(URL, {'category': category})
    assert response.status_code == 200
    assert {cert['id'] for cert in response.json()} == expected_ids


def test_unknown_or_blank_category_and_method(client):
    assert client.get(URL, {'category': 'not-a-category'}).json() == []
    assert client.get(URL, {'category': ''}).status_code == 400
    assert client.post(URL).status_code == 405
