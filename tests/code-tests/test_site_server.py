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
    W = s["lessons"]["welcome"]
    assert W["cover"] is None and W["number"] == "1.1" and W["level"] == "core" and "number" not in s["lessons"]["layout"]
    assert s["tags"] == [] and s["guide"] is None and s["sections"][0]["title"] == "需要什么基础"
    assert s["topics"][0]["summary"] and s["lessons"]["first-video"]["needs"] == ["welcome"]
    assert L["exercises"][0]["title"] == "第 1 题" and "<code>lessons/welcome.md</code>" in L["exercises"][0]["answer"]


def test_review_data_only_after_login(site):
    base, root = site
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1", "Cookie": login(base, root)}
    call(base + "/api/lessons/welcome/feedback", "POST", {"at": 1, "cue": 0, "body": "太快"}, h)
    call(base + "/api/lessons/welcome/verdict", "PUT", {"result": "change"}, h)
    s, L = (json.loads(call(base + p)[2]) for p in ("/api/site", "/api/lessons/welcome"))
    assert not {"statuses", "open_feedback"} & set(s)
    assert not {"status", "date", "feedback", "verdict"} & (set(s["lessons"]["welcome"]) | set(L)) and L["comments"] == []
    s, L = (json.loads(call(base + p, headers=h)[2]) for p in ("/api/site", "/api/lessons/welcome"))
    assert s["statuses"] and [(c["lesson"], c["body"]) for c in s["open_feedback"]] == [("welcome", "太快")]
    assert L["status"] == "review" and L["verdict"]["result"] == "change" and L["comments"][0]["body"] == "太快"


def test_guide_film(site):
    base, root = site
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/guide")
    assert e.value.code == 404
    with open(root / "tutorial.yml", "a", encoding="utf-8") as f:
        f.write("guide: {file: guide.mp4, title: First}\n")
    (root / "media" / "guide.mp4").write_bytes(b"0123456789")
    (root / "media" / "guide.jpg").write_bytes(b"cover")
    g = json.loads(call(base + "/api/site")[2])["guide"]
    assert g["cover"] and g["title"] == "First"
    status, _, raw = call(base + "/guide", headers={"Range": "bytes=2-4"})
    assert status == 206 and raw == b"234" and call(base + "/guide/cover")[2] == b"cover"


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
    status, headers, app_js = call(base + "/static/app.js")
    assert status == 200 and headers["Content-Type"].startswith("text/javascript")
    assert b"account-menu" in app_js and b"account-who" in app_js
    status, _, index_html = call(base + "/")
    assert status == 200 and b'class="topbar-tools"' in index_html
    status, _, style_css = call(base + "/static/style.css")
    assert status == 200 and b".topbar-tools" in style_css and b".account:hover .account-menu" in style_css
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
    L = json.loads(call(base + "/api/lessons/welcome", headers=h)[2])
    assert L["comments"][0]["status"] == "done" and L["comments"][0]["place"]["cue"] == 1
    assert L["comments"][0]["replies"][0]["who"] == "ed"
    assert (root / ".chattutorial" / "feedback" / "welcome.json").is_file()
    call(base + f"/api/lessons/welcome/feedback/{c['id']}", "DELETE", {}, h)
    assert json.loads(call(base + "/api/lessons/welcome", headers=h)[2])["comments"] == []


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
    s = json.loads(call(base + "/api/site", headers=h)[2])["lessons"]["welcome"]
    assert s["verdict"]["result"] == "change" and s["comments"] == 1
    L = json.loads(call(base + "/api/lessons/welcome", headers=h)[2])
    assert [x["body"] for x in L["discussion"]] == ["讲得清楚"] and L["verdict"]["note"] == "第二段太快"
    call(base + f"/api/lessons/welcome/comments/{c['id']}", "DELETE", {}, h)
    call(base + "/api/lessons/welcome/verdict", "DELETE", {}, h)
    s = json.loads(call(base + "/api/site", headers=h)[2])["lessons"]["welcome"]
    assert s["verdict"] is None and s["comments"] == 0


def test_manual_verdict_drives_effective_status_and_stale_media(site):
    import os

    base, root = site
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1", "Cookie": login(base, root)}
    md_before = (root / "lessons" / "welcome.md").read_text(encoding="utf-8")

    # Approve via web: effective status immediately becomes accepted without modifying source Markdown
    res = json.loads(call(base + "/api/lessons/welcome/verdict", "PUT", {"result": "pass", "note": "人工通过"}, h)[2])
    assert res["result"] == "pass" and res["status"] == "accepted" and res["file_status"] == "review" and res["stale"] is False
    assert (root / "lessons" / "welcome.md").read_text(encoding="utf-8") == md_before
    s = json.loads(call(base + "/api/site", headers=h)[2])["lessons"]["welcome"]
    L = json.loads(call(base + "/api/lessons/welcome", headers=h)[2])
    assert s["status"] == "accepted" and s["file_status"] == "review" and s["verdict"]["stale"] is False
    assert L["status"] == "accepted" and L["verdict"]["result"] == "pass"

    # Replacing the video marks the previous approval stale and drops effective status back to review
    video = root / "media" / "welcome.mp4"
    st = video.stat()
    os.utime(video, (st.st_atime + 10, st.st_mtime + 10))
    s_stale = json.loads(call(base + "/api/site", headers=h)[2])["lessons"]["welcome"]
    L_stale = json.loads(call(base + "/api/lessons/welcome", headers=h)[2])
    assert s_stale["status"] == "review" and s_stale["verdict"]["stale"] is True
    assert L_stale["status"] == "review" and L_stale["verdict"]["stale"] is True

    # Re-approving the new video restores accepted; marking change returns to review; clearing restores file status
    res2 = json.loads(call(base + "/api/lessons/welcome/verdict", "PUT", {"result": "pass"}, h)[2])
    assert res2["status"] == "accepted" and res2["stale"] is False
    res3 = json.loads(call(base + "/api/lessons/welcome/verdict", "PUT", {"result": "change", "note": "重录"}, h)[2])
    assert res3["status"] == "review" and res3["result"] == "change"
    res4 = json.loads(call(base + "/api/lessons/welcome/verdict", "DELETE", {}, h)[2])
    assert res4 == {"ok": True, "status": "review", "file_status": "review", "verdict": None}


def test_guide_verdict_round_trip(site):
    base, root = site
    with open(root / "tutorial.yml", "a", encoding="utf-8") as f:
        f.write("guide: {file: guide.mp4, title: First}\n")
    (root / "media" / "guide.mp4").write_bytes(b"guide-video")
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1", "Cookie": login(base, root)}

    # Anonymous site payload must not expose guide status/verdict
    anon_guide = json.loads(call(base + "/api/site")[2])["guide"]
    assert "status" not in anon_guide and "verdict" not in anon_guide

    authed_guide = json.loads(call(base + "/api/site", headers=h)[2])["guide"]
    assert authed_guide["status"] == "review" and authed_guide["verdict"] is None

    res = json.loads(call(base + "/api/lessons/_guide/verdict", "PUT", {"result": "pass", "note": "导引OK"}, h)[2])
    assert res["status"] == "accepted" and res["result"] == "pass" and res["stale"] is False
    g_after = json.loads(call(base + "/api/site", headers=h)[2])["guide"]
    assert g_after["status"] == "accepted" and g_after["verdict"]["note"] == "导引OK"
    L_guide = json.loads(call(base + "/api/lessons/_guide", headers=h)[2])
    assert L_guide["status"] == "accepted" and L_guide["verdict"]["result"] == "pass"

    cleared = json.loads(call(base + "/api/lessons/_guide/verdict", "DELETE", {}, h)[2])
    assert cleared == {"ok": True, "status": "review", "file_status": "review", "verdict": None}


def test_secure_cookie_behind_https(site):
    from chattutorial.site.auth import Accounts

    base, root = site
    Accounts(root / ".chattutorial").set("ed", "secret-pass")
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
    _, headers, _ = call(base + "/api/login", "POST", {"name": "ed", "password": "secret-pass"}, h)
    assert "Secure" not in headers["Set-Cookie"]
    _, headers, _ = call(base + "/api/login", "POST", {"name": "ed", "password": "secret-pass"}, {**h, "X-Forwarded-Proto": "https"})
    assert headers["Set-Cookie"].endswith("; Secure")


PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


def test_email_and_private_images(site):
    base, root = site
    name = "test+review@example.org"
    headers = {"X-ChatTutorial-Request": "1"}
    auth = {**headers, "Cookie": login(base, root, name)}
    lesson = base + "/api/lessons/welcome"
    post = lesson + "/feedback"
    with pytest.raises(urllib.error.HTTPError) as e:
        call(post, "POST", {"images": [PNG]}, headers)
    assert e.value.code == 401
    c = json.loads(call(post, "POST", {"images": [PNG], "cue": 0}, auth)[2])
    target = post + "/" + c["id"]
    pic = lesson + "/images/" + c["images"][0]
    assert c["body"] == "" and c["quote"] and c["who"] == name
    with pytest.raises(urllib.error.HTTPError) as e:
        call(pic)
    assert e.value.code == 401
    status, meta, raw = call(pic, headers=auth)
    assert status == 200 and raw.startswith(b"\x89PNG") and meta["Content-Type"] == "image/png"
    assert meta["Cache-Control"] == "no-store" and meta["X-Content-Type-Options"] == "nosniff"
    call(lesson + "/comments", "POST", {"body": "public"}, auth)
    assert name.encode() not in call(lesson)[2]
    assert c["images"][0].encode() not in call(lesson)[2]
    call(target, "PATCH", {"body": "edited"}, auth)
    assert json.loads(call(lesson, headers=auth)[2])["comments"][0]["images"] == c["images"]
    updated = json.loads(call(target, "PATCH", {"images": [*c["images"], PNG]}, auth)[2])
    assert len(updated["images"]) == 2
    updated = json.loads(call(target, "PATCH", {"reply": "", "images": [PNG]}, auth)[2])
    assert len(updated["replies"][0]["images"]) == 1
    call(target, "PATCH", {"images": []}, auth)
    with pytest.raises(urllib.error.HTTPError) as e:
        call(pic, headers=auth)
    assert e.value.code == 404
    folder = root / ".chattutorial" / "feedback" / "welcome"
    assert len(list(folder.iterdir())) == 1
    call(target, "DELETE", {}, auth)
    assert not list(folder.iterdir())


def test_reject_bad_attachments(site):
    from chattutorial.site.attachments import decode_image

    with pytest.raises(ValueError):
        decode_image("data:image/png;base64," + "a" * 1400000)
    base, root = site
    auth = {"X-ChatTutorial-Request": "1", "Cookie": login(base, root)}
    url = base + "/api/lessons/welcome/feedback"
    c = json.loads(call(url, "POST", {"images": [PNG]}, auth)[2])
    for images in ([PNG] * 5, [PNG, "x"], ["data:image/png;base64,YWJj"], ["data:image/svg+xml;base64,YWJj"],
                   c["images"], [1], "bad"):
        with pytest.raises(urllib.error.HTTPError) as e:
            call(url, "POST", {"body": "bad", "images": images}, auth)
        assert e.value.code == 400
    with pytest.raises(urllib.error.HTTPError) as e:
        call(url + "/" + c["id"], "PATCH", {"images": []}, auth)
    assert e.value.code == 400
    assert len(list((root / ".chattutorial" / "feedback" / "welcome").iterdir())) == 1


def test_guide_review_is_private_and_not_a_lesson(site):
    base, root = site
    with open(root / "tutorial.yml", "a", encoding="utf-8") as f:
        f.write("guide: guide.mp4\n")
    (root / "media" / "guide.mp4").write_bytes(b"video")
    (root / "media" / "guide.srt").write_text("1\n00:00:00,000 --> 00:00:04,000\nWelcome\n")
    auth = {"X-ChatTutorial-Request": "1", "Cookie": login(base, root)}
    url = base + "/api/lessons/_guide"
    with pytest.raises(urllib.error.HTTPError) as e:
        call(url)
    assert e.value.code == 404
    c = json.loads(call(url + "/feedback", "POST", {"cue": 0, "images": [PNG]}, auth)[2])
    assert c["quote"] == "Welcome"
    assert json.loads(call(url, headers=auth)[2])["comments"][0]["id"] == c["id"]
    data = json.loads(call(base + "/api/site", headers=auth)[2])
    assert "_guide" not in data["lessons"] and data["open_feedback"][0]["lesson"] == "_guide"


def test_feedback_parts(site):
    base, root = site
    url = base + "/api/lessons/welcome/feedback"
    h = {"X-ChatTutorial-Request": "1", "X-Review-Upload": "a" * 32, "X-Review-Count": "2"}
    auth = {**h, "Cookie": login(base, root)}
    body = json.dumps({"body": "图", "images": [PNG]}, ensure_ascii=False).encode()
    cut = body.index("图".encode()) + 1

    def put(i, headers):
        req = urllib.request.Request(url, data=body[cut:] if i else body[:cut], method="PUT",
                                     headers={**headers, "X-Review-Part": str(i)})
        with urllib.request.urlopen(req) as res:
            assert res.status == 200

    with pytest.raises(urllib.error.HTTPError) as e:
        put(0, h)
    assert e.value.code == 401
    put(1, auth)
    put(1, auth)
    assert not (root / ".chattutorial" / "feedback").exists()
    with pytest.raises(urllib.error.HTTPError) as e:
        call(url, "POST", headers={**h, "Cookie": login(base, root, name="other")})
    assert e.value.code == 400
    put(0, auth)
    c = json.loads(call(url, "POST", headers=auth)[2])
    assert c["body"] == "图" and len(c["images"]) == 1
    with pytest.raises(urllib.error.HTTPError) as e:
        call(url, "POST", headers=auth)
    assert e.value.code == 400


def test_incomplete_and_expired_parts(monkeypatch):
    from chattutorial.site import parts

    buffer = parts.ReviewParts()
    key = ("review", "lesson", "", "id")
    buffer.put(key, 0, b"first")
    with pytest.raises(ValueError):
        buffer.take(key, 2)
    with pytest.raises(ValueError):
        buffer.put(key, 0, b"x" * (parts.MAX_PART + 1))
    buffer.put(key, 0, b"first")
    later = parts.time.monotonic() + 181
    monkeypatch.setattr(parts.time, "monotonic", lambda: later)
    with pytest.raises(ValueError):
        buffer.take(key, 1)
