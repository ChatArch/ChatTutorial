"""Sites with several courses, and book courses."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from chattutorial.site.server import book_data
from helpers import make_book, make_library, make_site

from chattutorial.site.auth import Accounts
from chattutorial.site.book import check_book, load_book, outline
from chattutorial.site.library import LibraryError
from chattutorial.site.server import make_server
from chattutorial.site.shelf import load_shelf, text


def get(url, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {})) as r:
        return r.status, r.headers, r.read()


def data(url, headers=None):
    return json.loads(get(url, headers)[2])


def status(url, method="GET", body=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status
    except urllib.error.HTTPError as exc:
        return exc.code


@pytest.fixture
def site(tmp_path):
    root = make_site(tmp_path)
    server = make_server(root, port=0, quiet=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}", root
    server.shutdown()
    server.server_close()


def test_text_in_two_languages():
    assert text({"zh": "甲", "en": "A"}, "en") == "A" and text({"zh": "甲"}, "en") == "甲"
    assert text("甲", "en") == "甲" and text(None, "zh", "x") == "x"


def test_a_library_alone_is_a_site_of_one_course(tmp_path):
    shelf = load_shelf(make_library(tmp_path))
    assert shelf.single and list(shelf.courses) == ["main"] and shelf.default == "main"
    assert shelf.data_dir == shelf.course("main").data_dir
    with pytest.raises(LibraryError):
        load_shelf(tmp_path / "nothing")


def test_site_lists_its_courses(tmp_path):
    shelf = load_shelf(make_site(tmp_path))
    assert not shelf.single and list(shelf.courses) == ["films", "book"] and shelf.langs == ["zh", "en"]
    assert shelf.course("films").kind == "lessons" and shelf.course("book").kind == "book" and not shelf.issues
    (tmp_path / "site.yml").write_text("courses:\n  - {id: a, path: nowhere}\n  - {id: films, path: .}\n  - {id: films, path: .}\n", encoding="utf-8")
    assert [i.message for i in load_shelf(tmp_path).issues] == ["course 'a': no tutorial.yml in nowhere", "course 'films' is listed twice"]


def test_book_contents_and_check(tmp_path):
    book = load_book(make_book(tmp_path))
    assert book.langs == ["zh", "en"] and [p.label for p in book.parts["en"]] == ["", "Part I"]
    assert [(c.id, c.number) for c in book.chapters("zh")] == [("preface", ""), ("first", "1")]
    assert outline(book.chapter_html("en", "first")) == [{"id": "s-a", "title": "A"}, {"id": "s-b", "title": "B & C"}]
    assert "<a href=\"#/read/first\">" in book.chapter_html("zh", "preface") and check_book(book) == []
    (tmp_path / "chapters" / "en" / "first.html").unlink()
    (tmp_path / "chapters" / "zh" / "preface.md").write_text("[x](#/read/gone)\n", encoding="utf-8")
    assert sorted(str(i) for i in check_book(load_book(tmp_path))) == [
        "error: chapters/en/first: no .html or .md file", "error: chapters/zh/preface: links to unknown chapter 'gone'"]


def test_book_numbers_chapters_by_itself(tmp_path):
    root = make_book(tmp_path, langs=("zh",))
    (root / "book.zh.yml").write_text("parts:\n  - title: 正文\n    chapters:\n      - {id: preface, title: 甲}\n      - {id: first, title: 乙}\n", encoding="utf-8")
    assert [c.number for c in load_book(root).chapters("zh")] == ["1", "2"]


def test_book_top_bar(tmp_path):
    root = make_book(tmp_path, langs=("zh",))
    config = (root / "tutorial.yml").read_text(encoding="utf-8")
    shelf = load_shelf(root)
    auto = book_data(shelf.course("main"), "main", shelf)
    assert auto["nav"] == [{"title": "前言", "chapter": "preface"}, {"title": "正文", "chapter": "first"}] and auto["mark"] is None
    (root / "tutorial.yml").write_text(config + "mark: assets/mark.svg\nnav:\n  - {title: {zh: 动手, en: Try}, chapter: first, section: s-a}\n"
                                       "  - {title: 站外, url: 'https://example.org/'}\n  - {title: 坏, chapter: gone}\n", encoding="utf-8")
    shelf = load_shelf(root)
    own = book_data(shelf.course("main"), "main", shelf)
    assert own["nav"] == [{"title": "动手", "chapter": "first", "section": "s-a"}, {"title": "站外", "url": "https://example.org/"}]
    assert own["mark"] == "/c/main/assets/mark.svg"
    assert "error: tutorial.yml: nav 3: unknown chapter 'gone'" in [str(i) for i in check_book(load_book(root))]


def test_shelf_and_courses(site):
    base, _ = site
    shelf = data(base + "/api/shelf")
    assert shelf["title"] == "教材" and shelf["single"] is False and shelf["default"] == "films" and shelf["langs"] == ["zh", "en"]
    films, book = shelf["courses"]
    assert shelf["github"] == "https://github.com/example/site"
    # another site beside the courses: a card that leads out; a cover that is not in assets/ is left out
    assert shelf["sites"] == [{"kind": "site", "form": "reading", "url": "https://example.org/kb", "cover": None, "title": "知识库",
                               "summary": "", "label": "知识库", "size": ""}]
    assert status(base + "/site-assets/../site.yml") == 404 and status(base + "/site-assets/none.png") == 404
    assert (films["id"], films["kind"], films["lessons"], films["langs"]) == ("films", "lessons", 1, ["zh"])
    assert (book["id"], book["kind"], book["parts"], book["chapters"], book["title"]) == ("book", "book", 2, 2, "示例书")
    assert data(base + "/api/shelf?lang=en")["courses"][1]["title"] == "Sample book"
    # what the home page shows besides the cards: news, the site's own sections and links
    assert book["start"] and films["start"] == "welcome" and book["cover"] is None and book["label"] == ""
    assert shelf["updates"][0]["date"] == "2026-01-02" and "加了一本书" in shelf["updates"][0]["html"]
    assert shelf["sections"][0]["title"] == "怎么用" and "选一门课" in shelf["sections"][0]["html"]
    assert shelf["resources"] == [{"title": "配套站", "url": "https://example.org/", "note": "图解"}]
    assert data(base + "/api/shelf?lang=en")["sections"][0]["title"] == "How to use"
    course = data(base + "/api/courses/films/site")
    assert course["id"] == "films" and course["kind"] == "lessons" and course["shelf"]["title"] == "教材" and course["sequence"] == ["welcome"]
    assert status(base + "/api/courses/nowhere/site") == 404


def test_addresses_without_a_course_reach_the_default_course(site):
    base, _ = site
    assert data(base + "/api/site")["sequence"] == data(base + "/api/courses/films/site")["sequence"]
    assert data(base + "/api/lessons/welcome")["id"] == data(base + "/api/courses/films/lessons/welcome")["id"] == "welcome"
    assert get(base + "/media/welcome", {"Range": "bytes=0-9"})[0] == get(base + "/c/films/media/welcome", {"Range": "bytes=0-9"})[0] == 206


def test_book_course_pages(site):
    base, _ = site
    book = data(base + "/api/courses/book/site?lang=en")
    assert book["kind"] == "book" and book["title"] == "Sample book" and book["lang"] == "en" and book["start"] == "preface"
    assert book["styles"] == ["/c/book/assets/book.css"] and book["script"] is None
    assert book["links"] == [{"title": "Its own site", "url": "https://example.org/", "note": ""}]
    assert [(c["id"], c["number"], c["url"]) for c in book["parts"][1]["chapters"]] == [("first", "1", None), ("lab", "", "https://example.org/lab")]
    ch = data(base + "/api/courses/book/chapters/first")
    assert ch["lang"] == "zh" and ch["prev"] == "preface" and ch["next"] is None and ch["part"]["label"] == "第一部分"
    assert 'href="#/c/book/read/preface?section=s"' in ch["html"] and [x["id"] for x in ch["sections"]] == ["s-a", "s-b"]
    assert data(base + "/api/courses/book/chapters/preface?lang=en")["title"] == "Preface"
    assert status(base + "/api/courses/book/chapters/lab") == 404 and status(base + "/api/courses/book/chapters/none") == 404
    code, headers, raw = get(base + "/c/book/assets/book.css")
    assert code == 200 and headers["Content-Type"].startswith("text/css") and b"red" in raw
    assert status(base + "/c/book/assets/../tutorial.yml") == 404 and status(base + "/c/films/assets/x") == 404
    assert status(base + "/api/courses/book/lessons/welcome") == 404
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
    assert status(base + "/api/courses/book/lessons/welcome/feedback", "POST", {"body": "x"}, h) == 404


def test_one_login_for_the_site_and_feedback_by_course(site):
    base, root = site
    Accounts(root / ".chattutorial").set("reader", "long-enough")
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
    req = urllib.request.Request(base + "/api/login", data=json.dumps({"name": "reader", "password": "long-enough"}).encode(), method="POST", headers=h)
    with urllib.request.urlopen(req) as r:
        h["Cookie"] = r.headers["Set-Cookie"].split(";")[0]
    assert data(base + "/api/shelf", h)["user"] == "reader" and data(base + "/api/courses/book/site", h)["user"] == "reader"
    assert status(base + "/api/courses/films/lessons/welcome/feedback", "POST", {"at": 1, "cue": 0, "body": "太快"}, h) == 200
    assert (root / ".chattutorial" / "feedback" / "welcome.json").is_file()
    assert data(base + "/api/courses/films/site", h)["open_feedback"][0]["body"] == "太快"
    assert "open_feedback" not in data(base + "/api/courses/films/site")


def test_private_urls_only_shown_after_login(tmp_path):
    import yaml

    root = make_site(tmp_path)
    cfg = yaml.safe_load((root / "site.yml").read_text(encoding="utf-8"))
    cfg["sites"][0]["private_url"] = "https://private.example.org/kb"
    cfg["courses"][1]["site_url"] = "https://example.org/book"
    cfg["courses"][1]["private_url"] = "https://private.example.org/book"
    cfg["private_resources"] = [{"title": "权限中心", "url": "https://login.example.org/", "note": "管理"}]
    (root / "site.yml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    Accounts(root / ".chattutorial").set("reader", "long-enough")
    server = make_server(root, port=0, quiet=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        anon = data(base + "/api/shelf")
        assert "private_url" not in anon["sites"][0]
        assert anon["courses"][1]["site_url"] == "https://example.org/book"
        assert "private_url" not in anon["courses"][1]
        assert all(r["url"] != "https://login.example.org/" for r in anon["resources"])
        h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
        req = urllib.request.Request(base + "/api/login", data=json.dumps({"name": "reader", "password": "long-enough"}).encode(), method="POST", headers=h)
        with urllib.request.urlopen(req) as r:
            h["Cookie"] = r.headers["Set-Cookie"].split(";")[0]
        authed = data(base + "/api/shelf", h)
        assert authed["sites"][0]["private_url"] == "https://private.example.org/kb"
        assert authed["courses"][1]["private_url"] == "https://private.example.org/book"
        assert any(r["url"] == "https://login.example.org/" for r in authed["resources"])
    finally:
        server.shutdown()
        server.server_close()
