from fastapi.testclient import TestClient

import fund_service
from fund_web import create_app


def test_local_api_health_and_origin_guard():
    client = TestClient(create_app())
    assert client.get('/api/health').json()['scope'] == 'loopback'
    assert client.get('/api/health', headers={'Origin': 'https://example.invalid'}).status_code == 403


def test_default_portfolio_is_synthetic_and_session_only():
    portfolio = TestClient(create_app()).get('/api/portfolio').json()
    assert portfolio['synthetic'] is True
    assert len(portfolio['holdings']) == 10
    assert all('api_key' not in row for row in portfolio['holdings'])


def test_advice_api_uses_key_for_one_request_without_persisting(monkeypatch):
    row = {'代码': '000001', '基金名称': '测试基金'}
    monkeypatch.setattr(fund_service, 'analysis_rows', lambda: [row])
    seen = {}

    def advice(current_row, *, api_key_override=None, provider_override=None, return_status=False):
        seen.update(code=current_row['代码'], api_key=api_key_override, provider=provider_override)
        return ('本地提示', '不构成投资建议', 'local_fallback') if return_status else ('本地提示', '不构成投资建议')

    monkeypatch.setattr(fund_service.advisor, 'call_qwen_advice_pair', advice)
    client = TestClient(create_app())
    result = client.post('/api/funds/000001/advice', json={'api_key': 'secret-for-this-call', 'provider': 'glm'})
    assert result.status_code == 200
    assert seen == {'code': '000001', 'api_key': 'secret-for-this-call', 'provider': 'glm'}
    assert 'secret-for-this-call' not in str(client.get('/api/portfolio').json())


def test_portfolio_update_is_normalized_in_memory():
    client = TestClient(create_app())
    result = client.put('/api/portfolio', json={'holdings': [{'code': '6887', 'name': '测试基金', 'amount': 123, 'hold_ret': 1.5, 'cum_profit': 2}]})
    assert result.status_code == 200
    body = result.json()
    assert body['synthetic'] is False
    assert body['auto_update_holdings'] is False
    assert body['holdings'][0]['code'] == '006887'
    reset_body = client.post('/api/portfolio/reset').json()
    assert reset_body['synthetic'] is True
    assert reset_body['auto_update_holdings'] is True


def test_custom_holdings_are_not_scaled_by_default_snapshot_nav(monkeypatch):
    monkeypatch.setenv('FUND_OFFLINE_DEMO', '1')
    client = TestClient(create_app())
    try:
        put_res = client.put(
            '/api/portfolio',
            json={'holdings': [{'code': '006887', 'name': '诺德新生活混合A', 'amount': 1234.56, 'hold_ret': 3.21, 'cum_profit': 38.4}]},
        )
        assert put_res.status_code == 200
        analysis = client.get('/api/analysis').json()
        assert analysis['rows'][0]['当前持有金额'] == 1234.56
        assert analysis['rows'][0]['当前持有收益率'] == 3.21
        assert analysis['summary']['total_amount'] == 1234.56
    finally:
        client.post('/api/portfolio/reset')


def test_portfolio_validation_rejects_bad_codes_duplicates_and_out_of_bounds():
    client = TestClient(create_app())
    bad_code = client.put('/api/portfolio', json={'holdings': [{'code': 'abc', 'name': '测试', 'amount': 100}]})
    assert bad_code.status_code == 422
    assert '数字' in str(bad_code.json())

    dup_code = client.put(
        '/api/portfolio',
        json={'holdings': [
            {'code': '6887', 'name': '基金A', 'amount': 100},
            {'code': '006887', 'name': '基金B', 'amount': 200},
        ]},
    )
    assert dup_code.status_code == 422
    assert '重复' in str(dup_code.json())

    huge_amount = client.put('/api/portfolio', json={'holdings': [{'code': '006887', 'name': '测试', 'amount': 1e20}]})
    assert huge_amount.status_code == 422


def test_dynamic_fund_web_port_origin_is_allowed(monkeypatch):
    monkeypatch.setenv('FUND_WEB_PORT', '9876')
    client = TestClient(create_app())
    res = client.get('/api/health', headers={'Origin': 'http://127.0.0.1:9876'})
    assert res.status_code == 200
