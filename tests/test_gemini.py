"""How the real Gemini client behaves when the network fails, against a local server. No API calls."""
import socket
import threading
import time

import pytest

from src import gemini
from src.gemini import Gemini, ServiceError


@pytest.fixture
def server():
    """A server that treats each connection as told: hang up, stay silent, or send these bytes."""
    listener = socket.create_server(("127.0.0.1", 0))
    seen = []

    def start(*plan):
        def serve():
            for action in plan:
                try:
                    connection, _ = listener.accept()
                except OSError:
                    return
                seen.append(connection)
                if action == "silent":
                    continue
                connection.recv(65536)
                if action != "hang up":
                    connection.sendall(action)
                    try:                                   # read the rest, or Windows drops the reply
                        connection.shutdown(socket.SHUT_WR)
                        connection.settimeout(2)
                        while connection.recv(65536):
                            pass
                    except OSError:
                        pass
                connection.close()
        threading.Thread(target=serve, daemon=True).start()
        return listener.getsockname()[1], seen
    yield start
    listener.close()
    for connection in seen:
        connection.close()


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setattr(gemini, "RETRY_AFTER", (0, 0))

    def build(port, timeout=5_000):
        from google import genai
        from google.genai import types
        it = Gemini()
        it._client = genai.Client(api_key="test", http_options=types.HttpOptions(
            base_url=f"http://127.0.0.1:{port}", timeout=timeout))
        return it
    return build


def ask(service):
    return service._call(lambda client: client.models.generate_content(model="m", contents="hello"))


def reply(status, body=b"{}"):
    return b"HTTP/1.1 %b\r\nContent-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n%b" % (status, len(body), body)


def test_a_dropped_connection_is_retried_then_explained(server, service):
    port, seen = server("hang up", "hang up", "hang up")
    with pytest.raises(ServiceError, match="could not be reached"):
        ask(service(port))
    assert len(seen) == 3


def test_a_dropped_connection_that_recovers_is_not_noticed(server, service):
    port, _ = server("hang up", reply(b"200 OK", b'{"candidates":[{"content":{"parts":[{"text":"hi"}]}}]}'))
    assert ask(service(port)).text == "hi"


def test_a_server_that_never_answers_times_out(server, service):
    port, _ = server("silent", "silent", "silent")
    start = time.perf_counter()
    with pytest.raises(ServiceError, match="could not be reached"):
        ask(service(port, timeout=300))
    assert time.perf_counter() - start < 5


def test_no_network_at_all(service):
    with socket.create_server(("127.0.0.1", 0)) as unused:
        port = unused.getsockname()[1]
    with pytest.raises(ServiceError, match="could not be reached"):
        ask(service(port))


@pytest.mark.parametrize("status, tries, words", [
    (b"429 Too Many Requests", 3, "request limit"), (b"503 Service Unavailable", 3, "refused the request"),
    (b"403 Forbidden", 1, "Check GEMINI_API_KEY")])
def test_refusals_from_the_service(server, service, status, tries, words):
    port, seen = server(*[reply(status, b'{"error":{"code":%b,"message":"no"}}' % status[:3])] * 3)
    with pytest.raises(ServiceError, match=words):
        ask(service(port))
    assert len(seen) == tries


def test_a_daily_limit_is_not_retried_and_does_not_say_wait_a_minute(server, service):
    body = b'{"error":{"code":429,"message":"Quota exceeded","details":[{"quotaId":"EmbedContentRequestsPerDayPerProject"}]}}'
    port, seen = server(*[reply(b"429 Too Many Requests", body)] * 3)
    with pytest.raises(ServiceError, match="for today"):
        ask(service(port))
    assert len(seen) == 1


def test_no_text_is_embedded_twice(tmp_path, monkeypatch):
    from src.search import GeminiEmbedder
    sent = []
    def request(self, texts, task):
        sent.append((task, texts))
        return [[float(len(text)), 0.5] for text in texts]
    monkeypatch.setattr(GeminiEmbedder, "_request", request)
    first = GeminiEmbedder(tmp_path / "cache.sqlite3")
    assert first.embed_chunks(["one", "three", "one"]) == [[3, 0.5], [5, 0.5], [3, 0.5]]
    again = GeminiEmbedder(tmp_path / "cache.sqlite3")        # a restart
    assert again.embed_chunks(["three", "seventy"]) == [[5, 0.5], [7, 0.5]]
    again.embed_question("one")                               # a question is embedded differently from a passage
    assert sent == [("RETRIEVAL_DOCUMENT", ["one", "three"]), ("RETRIEVAL_DOCUMENT", ["seventy"]), ("RETRIEVAL_QUERY", ["one"])]
    assert b"seventy" not in (tmp_path / "cache.sqlite3").read_bytes()


def test_a_mistake_in_our_own_code_is_not_reported_as_an_outage(service):
    with pytest.raises(KeyError):
        service(1)._call(lambda client: {}["typo"])
