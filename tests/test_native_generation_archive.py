import json
from argparse import Namespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from scripts.native_compatible_openai_proxy import make_app


@pytest.mark.parametrize('chat', [True, False])
def test_archive_pairs_original_request_and_raw_and_served_response(tmp_path, chat):
    path = tmp_path / 'generations.jsonl'
    args = Namespace(target_base_url='http://localhost:1234/v1',
                     target_model_name='target', model_name='public',
                     timeout=60, log_jsonl=None, api_key='secret',
                     prompt_tokenizer=None, generations_jsonl=path,
                     gemma_native_bfcl_tools=False, gemma_native_bfcl_tools_as_text=False)
    request = {'model': 'public', 'temperature': 0, 'max_tokens': 16}
    if chat:
        request['messages'] = [{'role': 'user', 'content': 'sample'}]
    else:
        request['prompt'] = 'sample'
    endpoint = '/v1/chat/completions' if chat else '/v1/completions'
    response = MagicMock(status_code=200)
    response.json.return_value = {'model': 'target', 'choices': [{'finish_reason': 'stop'}]}
    client = AsyncMock()
    client.post.return_value = response
    with patch('scripts.native_compatible_openai_proxy.httpx.AsyncClient') as constructor:
        constructor.return_value.__aenter__.return_value = client
        with TestClient(make_app(args)) as http:
            result = http.post(endpoint, json=request)
    record = json.loads(path.read_text())
    assert record['incoming'] == request
    assert record['outgoing'] == client.post.call_args.kwargs['json']
    assert record['raw_response']['model'] == 'target'
    assert record['response'] == result.json()
    assert 'secret' not in path.read_text()
