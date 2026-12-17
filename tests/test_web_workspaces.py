import json
import threading
import pytest

from urllib.request import urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from html.parser import HTMLParser

from job_seeker_interface.server import Handler


@pytest.fixture
def web_server(monkeypatch, tmp_path):
    monkeypatch.setenv("MATCHING_DATASET", "expanded")
    monkeypatch.setenv("MATCHING_LLM", "offline")
    monkeypatch.setenv(
        "MATCHING_PROFILE_STORE",
        str(tmp_path / "profiles.json")
    )

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        Handler
    )

    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True
    )

    thread.start()

    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def fetch(base, path):
    with urlopen(base + path, timeout=10) as response:
        return (
            response.status,
            response.headers.get_content_type(),
            response.read().decode("utf-8"),
        )


class NavigationParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_nav = False
        self.links = []
        self.active = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "nav":
            self.in_nav = True

        if tag == "a" and self.in_nav:
            href = attrs.get("href")

            if href:
                self.links.append(href)

                if attrs.get("aria-current") == "page":
                    self.active.append(href)

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_nav = False


@pytest.mark.parametrize(
    "path",
    ["/", "/seeker", "/employer", "/profile"]
)
def test_workspace_page_loads(web_server, path):
    code, content_type, html = fetch(
        web_server, path
    )

    assert code == 200
    assert content_type == "text/html"
    assert "<html" in html.lower()
    assert "TalentMatch" in html


@pytest.mark.parametrize(
    "path",
    ["/", "/seeker", "/employer", "/profile"]
)
def test_workspace_navigation_links(web_server, path):
    _, _, html = fetch(web_server, path)

    parser = NavigationParser()
    parser.feed(html)

    assert {
        "/", "/seeker", "/employer", "/profile"
    }.issubset(set(parser.links))


@pytest.mark.parametrize(
    "path",
    ["/", "/seeker", "/employer", "/profile"]
)
def test_active_navigation_state(web_server, path):
    _, _, html = fetch(web_server, path)

    parser = NavigationParser()
    parser.feed(html)

    assert parser.active == [path]


@pytest.mark.parametrize(
    "path",
    [
        "/seeker?candidate=JS-020",
        "/profile?candidate=JS-020",
        "/seeker?candidate=JS-001",
        "/profile?candidate=JS-001",
    ],
)
def test_candidate_query_parameter_routes(
    web_server, path
):
    code, content_type, html = fetch(
        web_server, path
    )

    assert code == 200
    assert content_type == "text/html"
    assert "TalentMatch" in html


def test_home_and_seeker_are_distinct(web_server):
    _, _, home = fetch(web_server, "/")
    _, _, seeker = fetch(web_server, "/seeker")

    assert home != seeker


def test_job_catalog_api(web_server):
    code, content_type, body = fetch(
        web_server, "/api/v1/jobs"
    )

    assert code == 200
    assert content_type == "application/json"
    assert len(json.loads(body)["jobs"]) == 40


def test_candidate_catalog_api(web_server):
    code, content_type, body = fetch(
        web_server, "/api/v1/job-seekers"
    )

    assert code == 200
    assert content_type == "application/json"
    assert len(json.loads(body)["job_seekers"]) == 30


def test_candidate_profile_api(web_server):
    code, content_type, body = fetch(
        web_server, "/api/v1/profiles/JS-020"
    )

    assert code == 200
    assert content_type == "application/json"

    profile = json.loads(body)["profile"]

    assert profile["job_seeker_id"] == "JS-020"
    assert profile["name"] == "Harper Young"
    assert "email" not in profile
    assert "phone" not in profile


def test_unknown_profile_returns_404(web_server):
    with pytest.raises(HTTPError) as error:
        fetch(
            web_server,
            "/api/v1/profiles/UNKNOWN"
        )

    assert error.value.code == 404


def test_unknown_page_returns_404(web_server):
    with pytest.raises(HTTPError) as error:
        fetch(web_server, "/unknown-page")

    assert error.value.code == 404
