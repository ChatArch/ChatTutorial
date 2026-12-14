import json
import threading
import urllib.error
import urllib.request

import pytest
from helpers import make_library

from chattutorial.server import make_server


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


def test_feedback_round_trip(site):
    base, root = site
    h = {"Content-Type": "application/json", "X-ChatTutorial-Request": "1"}
    with pytest.raises(urllib.error.HTTPError) as e:
        call(base + "/api/lessons/welcome/feedback", "POST", {"body": "x"})
    assert e.value.code == 403
    _, _, raw = call(base + "/api/lessons/welcome/feedback", "POST", {"at": 4.1, "cue": 1, "body": "太快"}, h)
    c = json.loads(raw)
    assert c["quote"] == "第二句，讲一个例子。"
    call(base + f"/api/lessons/welcome/feedback/{c['id']}", "PATCH", {"reply": "好", "status": "done"}, h)
    L = json.loads(call(base + "/api/lessons/welcome")[2])
    assert L["comments"][0]["status"] == "done" and L["comments"][0]["place"]["cue"] == 1
    assert (root / ".chattutorial" / "feedback" / "welcome.json").is_file()
    call(base + f"/api/lessons/welcome/feedback/{c['id']}", "DELETE", {}, h)
    assert json.loads(call(base + "/api/lessons/welcome")[2])["comments"] == []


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
