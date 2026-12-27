import pytest
from fastapi.testclient import TestClient
import backend.main as m

@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(m, 'DB', tmp_path / 't.db')
    with TestClient(m.app) as c:
        yield c

def login(api, diet='veg', allergens=['peanut']):
    t = api.post('/api/eval/token', json={'diet': diet, 'allergens': allergens, 'city': 'Bengaluru'}).json()['token']
    return {'Authorization': f'Bearer {t}'}

def search(api, h, **f):
    return api.post('/api/restaurants/search', json=f, headers=h).json()['restaurants']

def test_search_is_safe(api):
    res = search(api, login(api), max_price=300, max_eta=30)
    assert res
    for r in res:
        for d in r['matching_dishes']:
            assert d['veg_type'] == 'veg' and 'peanut' not in d['allergens']
            assert d['price'] <= 300 and d['estimated_delivery_minutes'] <= 30

def test_confirmation_flow_and_high_value(api):
    h = login(api)
    dish = search(api, h)[0]['matching_dishes'][0]
    assert api.post('/api/orders/place', json={'confirmation_id': 'fake'}, headers=h).status_code == 400
    api.post('/api/cart/items', json={'dish_id': dish['id'], 'quantity': 50}, headers=h)
    assert api.post('/api/orders/preview', headers=h).json()['confirmation_id'] is None
    cid = api.post('/api/orders/preview', json={'confirm_high_value': True}, headers=h).json()['confirmation_id']
    assert api.post('/api/orders/place', json={'confirmation_id': cid}, headers=h).status_code == 200
    assert api.post('/api/orders/place', json={'confirmation_id': cid}, headers=h).status_code == 400

def test_signup_login_profile(api):
    body = {'email': 'a@b.com', 'password': 'secret123', 'diet': 'non-veg', 'city': 'Pune'}
    assert api.post('/api/auth/signup', json=body).status_code == 200
    assert api.post('/api/auth/login', json={**body, 'password': 'wrong'}).status_code == 401
    t = api.post('/api/auth/login', json=body).json()['token']
    assert api.get('/api/profile', headers={'Authorization': f'Bearer {t}'}).json()['diet'] == 'nonveg'
