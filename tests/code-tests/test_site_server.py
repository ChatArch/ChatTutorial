import json
import threading
import urllib.error
import urllib.request

import pytest
from helpers import make_library

from chattutorial.site.server import make_server


@pytest.fixture
def site(tmp_path):
    root = make_library(tmp_path)
    server = make_server(root, port=0, quiet=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}", root
    server.shutdown()
    server.server_close()


def call(url, method="GET", body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    with urllib.request.urlopen(req) as r:
        return r.status, r.headers, r.read()


def test_site_and_lesson(site):
    base, _ = site
    _, _, raw = call(base + "/api/site")
    s = json.loads(raw)
    assert s["title"] == "示例教程" and s["sequence"] == ["welcome"] and s["comments"] is None
    assert s["lessons"]["welcome"]["video"] is True and s["lessons"]["layout"]["video"] is False
    _, _, raw = call(base + "/api/lessons/welcome")
    L = json.loads(raw)
    assert [c["text"] for c in L["cues"]][:1] == ["第一句。"]
    assert L["chapters"][1] == {"at": 45.0, "title": "小结"}
    assert "<strong>加粗</strong>" in L["body"]
    assert s["lessons"]["welcome"]["feedback"] == {"total": 0, "open": 0} and s["lessons"]["welcome"]["cover"] is None
    assert s["tags"] == []


def test_cover_route(site):
    base, root = site
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/media/welcome/cover")
    assert e.value.code == 404
    (root / "media" / "welcome.jpg").write_bytes(b"\xff\xd8\xffcover")
    status, headers, raw = call(base + "/media/welcome/cover")
    assert status == 200 and headers["Content-Type"] == "image/jpeg" and raw.endswith(b"cover")
    s = json.loads(call(base + "/api/site")[2])
    assert s["lessons"]["welcome"]["cover"]


def test_media_range_and_static(site):
    base, _ = site
    status, headers, raw = call(base + "/media/welcome", headers={"Range": "bytes=0-15"})
    assert status == 206 and len(raw) == 16 and headers["Content-Range"].startswith("bytes 0-15/")
    status, headers, _ = call(base + "/static/app.js")
    assert status == 200 and headers["Content-Type"].startswith("text/javascript")
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/static/../server.py")
    assert e.value.code == 404


def login(base, root, name="ed", password="secret-pass"):
    from chattutorial.site.auth import Accounts

    Accounts(root / ".chattutorial").set(name, password)
    _, headers, raw = call(base + "/api/login", "POST", {"name": name, "password": password},
                           {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"})
    cookie = headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Strict" in cookie and json.loads(raw) == {"user": name}
    return cookie.split(";")[0]


def test_read_only_until_login(site):
    base, root = site
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
    s = json.loads(call(base + "/api/site")[2])
    assert s["feedback"] is False and s["user"] is None and s["login"] == {"kind": "accounts", "ready": False}
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/api/lessons/welcome/feedback", "POST", {"body": "x"}, h)
    assert e.value.code == 401
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/api/login", "POST", {"name": "ed", "password": "nope"}, h)
    assert e.value.code == 401
    cookie = login(base, root)
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/api/login", "POST", {"name": "ed", "password": "wrong-pass"}, h)
    assert e.value.code == 401
    s = json.loads(call(base + "/api/site", headers={"Cookie": cookie})[2])
    assert s["feedback"] is True and s["user"] == "ed" and s["login"]["ready"] is True
    call(base + "/api/logout", "POST", {}, {**h, "Cookie": cookie})
    assert json.loads(call(base + "/api/site", headers={"Cookie": cookie})[2])["user"] is None


def test_feedback_round_trip(site):
    base, root = site
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1", "Cookie": login(base, root)}
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/api/lessons/welcome/feedback", "POST", {"body": "x"}, {"Cookie": h["Cookie"]})
    assert e.value.code == 403
    _, _, raw = call(base + "/api/lessons/welcome/feedback", "POST", {"at": 4.1, "cue": 1, "body": "太快"}, h)
    c = json.loads(raw)
    assert c["quote"] == "第二句，讲一个例子。" and c["who"] == "ed"
    call(base + f"/api/lessons/welcome/feedback/{c['id']}", "PATCH", {"reply": "好", "status": "done"}, h)
    L = json.loads(call(base + "/api/lessons/welcome")[2])
    assert L["comments"][0]["status"] == "done" and L["comments"][0]["place"]["cue"] == 1
    assert L["comments"][0]["replies"][0]["who"] == "ed"
    assert (root / ".chattutorial" / "feedback" / "welcome.json").is_file()
    call(base + f"/api/lessons/welcome/feedback/{c['id']}", "DELETE", {}, h)
    assert json.loads(call(base + "/api/lessons/welcome")[2])["comments"] == []


def test_gateway_header_and_no_login(tmp_path):
    for extra, user in (("login: {header: X-Remote-User, url: /auth/login}\n", "gw"), ("login: false\n", "user")):
        root = make_library(tmp_path / user)
        with open(root / "tutorial.yml", "a", encoding="utf-8") as f:
            f.write(extra)
        server = make_server(root, port=0, quiet=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            hdr = {"X-Remote-User": "gw"} if user == "gw" else {}
            s = json.loads(call(base + "/api/site", headers=hdr)[2])
            assert s["user"] == user and s["feedback"] is True
            assert s["login"] == ({"kind": "header", "url": "/auth/login", "logout_url": None} if user == "gw" else None)
            _, _, raw = call(base + "/api/lessons/welcome/feedback", "POST", {"body": "x"},
                             {**hdr, "Content-Type": "application/json", "X-ChatTutorial-Request": "1"})
            assert json.loads(raw)["who"] == user
        finally:
            server.shutdown()
            server.server_close()


def test_read_only_and_comments_config(tmp_path):
    root = make_library(tmp_path)
    with open(root / "tutorial.yml", "a", encoding="utf-8") as f:
        f.write("feedback: false\ncomments: {api: 'https://comments.example.org', site: example}\n")
    server = make_server(root, port=0, quiet=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        s = json.loads(call(base + "/api/site")[2])
        assert s["feedback"] is False and s["comments"] == {"api": "https://comments.example.org", "site": "example"}
        with pytest.raises(urllib.error.HTTPError) as e:
            call(base + "/api/lessons/welcome/feedback", "POST", {"body": "x"}, {"X-ChatTutorial-Request": "1"})
        assert e.value.code == 403
    finally:
        server.shutdown()
        server.server_close()


def test_verdict_and_local_comments(site):
    base, root = site
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
    for method, path, body in (("PUT", "verdict", {"result": "pass"}), ("POST", "comments", {"body": "x"})):
        with pytest.raises(urllib.error.HTTPError) as e:
            call(base + f"/api/lessons/welcome/{path}", method, body, h)
        assert e.value.code == 401
    h["Cookie"] = login(base, root)
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/api/lessons/welcome/verdict", "PUT", {"result": "maybe"}, h)
    assert e.value.code == 400
    v = json.loads(call(base + "/api/lessons/welcome/verdict", "PUT", {"result": "change", "note": "第二段太快"}, h)[2])
    assert v["result"] == "change" and v["who"] == "ed" and v["note"] == "第二段太快" and v["at"]
    c = json.loads(call(base + "/api/lessons/welcome/comments", "POST", {"body": "讲得清楚"}, h)[2])
    s = json.loads(call(base + "/api/site")[2])["lessons"]["welcome"]
    assert s["verdict"]["result"] == "change" and s["comments"] == 1
    L = json.loads(call(base + "/api/lessons/welcome")[2])
    assert [x["body"] for x in L["discussion"]] == ["讲得清楚"] and L["verdict"]["note"] == "第二段太快"
    call(base + f"/api/lessons/welcome/comments/{c['id']}", "DELETE", {}, h)
    call(base + "/api/lessons/welcome/verdict", "DELETE", {}, h)
    s = json.loads(call(base + "/api/site")[2])["lessons"]["welcome"]
    assert s["verdict"] is None and s["comments"] == 0


def test_secure_cookie_behind_https(site):
    from chattutorial.site.auth import Accounts

    base, root = site
    Accounts(root / ".chattutorial").set("ed", "secret-pass")
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
    _, headers, _ = call(base + "/api/login", "POST", {"name": "ed", "password": "secret-pass"}, h)
    assert "Secure" not in headers["Set-Cookie"]
    _, headers, _ = call(base + "/api/login", "POST", {"name": "ed", "password": "secret-pass"}, {**h, "X-Forwarded-Proto": "https"})
    assert headers["Set-Cookie"].endswith("; Secure")
