import json

from helpers import SRT, fake_mp4, make_library

from chattutorial.site.check import check
from chattutorial.site.feedback import FeedbackStore, import_reviews, place
from chattutorial.site.library import (join_front_matter, load, parse_exercises, parse_time, split_front_matter,
                                          split_sources)
from chattutorial.site.markdown import render
from chattutorial.site.media import mp4_duration, parse_srt


def test_example_library_checks_clean(tmp_path):
    lib = load(make_library(tmp_path))
    assert [t.id for t in lib.topic_order()] == ["basics", "practice"]
    assert lib.sequence() == ["welcome"]
    assert lib.find_media("welcome.mp4") is not None
    assert [i for i in check(lib) if i.level == "error"] == []


def test_without_video_a_lesson_in_production_is_only_a_warning(tmp_path):
    lib = load(make_library(tmp_path, with_video=False))
    issues = check(lib)
    assert [i.level for i in issues] == ["warning"]
    assert lib.sequence() == []


def test_check_reports_duration_chapters_and_topics(tmp_path):
    root = make_library(tmp_path)
    fake_mp4(root / "media" / "welcome.mp4", 60.0)          # front matter says 1:30
    p = root / "lessons" / "welcome.md"
    p.write_text(p.read_text(encoding="utf-8").replace("'0:45'", "'2:00'"), encoding="utf-8")
    (root / "lessons" / "orphan.md").write_text("---\ntitle: X\nstatus: bogus\n---\n", encoding="utf-8")
    messages = [str(i) for i in check(load(root))]
    assert any("duration 1:30 but the video is 60.0 s" in m for m in messages)
    assert any("past the end" in m for m in messages)
    assert any("status must be one of" in m for m in messages)
    assert any("not in any topic" in m for m in messages)


def test_local_config_and_env_media(tmp_path, monkeypatch):
    root = make_library(tmp_path)
    other = tmp_path / "elsewhere"
    other.mkdir()
    (root / "tutorial.local.yml").write_text(f"media: ['{other}']\n", encoding="utf-8")
    assert load(root).media_dirs == [other.resolve()]
    monkeypatch.setenv("CHATTUTORIAL_MEDIA", str(root / "media"))
    assert load(root).find_media("welcome.mp4") is not None


def test_front_matter_round_trip_keeps_body():
    meta, body = split_front_matter("---\ntitle: 甲\nchapters:\n- {at: '0:10', title: 乙}\n---\n\n正文\n")
    assert meta["title"] == "甲" and body == "\n正文\n"
    again = split_front_matter(join_front_matter(meta, body))
    assert again == (meta, body)


def test_times():
    assert parse_time("1:23.5") == 83.5
    assert parse_time("1:02:03") == 3723
    assert parse_time(12) == 12.0
    assert parse_time("x") is None


def test_mp4_duration_and_srt(tmp_path):
    fake_mp4(tmp_path / "a.mp4", 12.5)
    assert mp4_duration(tmp_path / "a.mp4") == 12.5
    cues = parse_srt(SRT)
    assert [(c.start, c.text, c.extra) for c in cues][1] == (4.0, "第二句，讲一个例子。", "Second line.")


def test_place_finds_the_line_after_a_rerender():
    cues = parse_srt(SRT)
    assert place({"at": 1.0, "quote": "第二句，讲一个例子。"}, cues) == {"cue": 1, "at": 4.0, "found": True, "exact": True}
    # a quote spanning two lines starts with the first
    assert place({"at": 3.0, "quote": "第二句，讲一个例子。第三句。"}, cues)["cue"] == 1
    # the line was rewritten: stay at the old time
    gone = place({"at": 12.0, "quote": "已经删掉的一句"}, cues)
    assert gone == {"cue": 2, "at": 12.0, "found": False, "exact": False}


def test_store_and_import(tmp_path):
    store = FeedbackStore(tmp_path)
    c = store.add("welcome", body=" 太快 ", at=4.2, cue=1, quote="第二句，讲一个例子。")
    assert c["body"] == "太快" and c["status"] == "open"
    store.update("welcome", c["id"], reply="改了", status="done", who="author")
    data = store.load("welcome")
    assert data["comments"][0]["status"] == "done"
    assert data["comments"][0]["replies"][0]["who"] == "author"
    review = tmp_path / "review.json"
    review.write_text(json.dumps({"comments": [
        {"id": "c1", "at": 10.5, "quote": "第三句。", "body": "画面", "status": "open", "filmTime": "2026-01-01T00:00:00Z",
         "replies": [{"who": "claude", "body": "好", "at": "2026-01-02T00:00:00Z"}]},
        {"id": "c2", "body": ""}]}), encoding="utf-8")
    assert import_reviews(store, "welcome", review) == (1, 1)
    assert import_reviews(store, "welcome", review) == (0, 2)
    imported = store.load("welcome")["comments"][1]
    assert imported["media"] == "2026-01-01T00:00:00Z" and imported["replies"][0]["who"] == "claude"
    store.delete("welcome", "c1")
    assert len(store.load("welcome")["comments"]) == 1


def test_markdown_escapes_and_links():
    out = render("# 标题\n\n**粗** <script>x</script> [a](https://e.org) [b](javascript:alert(1))\n\n- 一\n- 二")
    assert "<h2>标题</h2>" in out and "<strong>粗</strong>" in out
    assert "&lt;script&gt;" in out and "<script>" not in out
    assert 'href="https://e.org"' in out and "javascript:" not in out.split("[b]")[0]
    assert "<ul><li>一</li><li>二</li></ul>" in out


TAGS = """
tags:
  kind: {label: Kind, min: 1, max: 1, values: {howto: How-to, concept: {label: Concept, note: An idea}}}
  level: {label: Level, max: 2, primary: true, values: {basic: Basic, advanced: Advanced}}
"""


def test_tag_groups_are_checked(tmp_path):
    root = make_library(tmp_path)
    with open(root / "tutorial.yml", "a", encoding="utf-8") as f:
        f.write(TAGS)
    for lid in ("welcome", "layout", "first-video"):
        p = root / "lessons" / f"{lid}.md"
        p.write_text(p.read_text(encoding="utf-8").replace("---\n", "---\ntags: {kind: howto}\n", 1), encoding="utf-8")
    lib = load(root)
    assert lib.tag_groups["kind"].notes == {"concept": "An idea"} and lib.tag_groups["level"].primary
    assert lib.lessons["welcome"].tags == {"kind": ["howto"]}
    assert [i for i in check(lib) if i.level == "error"] == []
    p = root / "lessons" / "layout.md"
    p.write_text(p.read_text(encoding="utf-8").replace("tags: {kind: howto}", "tags: {kind: [howto, concept], level: [expert], color: red}"), encoding="utf-8")
    messages = [str(i) for i in check(load(root))]
    assert any("kind: at most 1" in m for m in messages)
    assert any("'expert' is not in the vocabulary" in m for m in messages)
    assert any("unknown tag group 'color'" in m for m in messages)
    p = root / "lessons" / "first-video.md"
    p.write_text(p.read_text(encoding="utf-8").replace("tags: {kind: howto}\n", ""), encoding="utf-8")
    assert any("first-video.md: kind: needs at least 1" in str(i) for i in check(load(root)))


def test_media_in_sub_folders_and_covers(tmp_path):
    root = make_library(tmp_path)
    sub = root / "media" / "1-basics"
    sub.mkdir()
    for ext in (".mp4", ".srt"):
        (root / "media" / f"welcome{ext}").rename(sub / f"welcome{ext}")
    lib = load(root)
    assert lib.find_media("welcome.mp4") == sub / "welcome.mp4"
    assert lib.subtitles_of(lib.lessons["welcome"]) == sub / "welcome.srt"
    assert lib.cover_of(lib.lessons["welcome"]) is None
    (sub / "welcome.jpg").write_bytes(b"\xff\xd8\xff")
    assert load(root).cover_of(lib.lessons["welcome"]) == sub / "welcome.jpg"
    (root / "media" / "other.png").write_bytes(b"\x89PNG")
    p = root / "lessons" / "welcome.md"
    p.write_text(p.read_text(encoding="utf-8").replace("video: welcome.mp4", "video: welcome.mp4\ncover: other.png"), encoding="utf-8")
    lib = load(root)
    assert lib.cover_of(lib.lessons["welcome"]) == root / "media" / "other.png"
    assert [i for i in check(lib) if i.level == "error"] == []


def test_course_order_is_checked(tmp_path):
    root = make_library(tmp_path)
    assert load(root).numbers() == {"welcome": "1.1"}

    def edit(lid, extra):
        p = root / "lessons" / f"{lid}.md"
        meta, body = split_front_matter(p.read_text(encoding="utf-8"))
        p.write_text(join_front_matter({**meta, **extra}, body), encoding="utf-8")
        return [str(i) for i in check(load(root)) if i.level == "error"]

    assert edit("welcome", {"level": "advanced"}) == [
        "error: lessons/first-video.md: is on the main line but needs the advanced lesson 'welcome'"]
    assert edit("first-video", {"level": "advanced"}) == []
    assert edit("welcome", {"needs": ["first-video"]}) == ["error: lessons/welcome.md: needs 'first-video', which comes later"]
    assert edit("welcome", {"needs": ["nothing"]}) == ["error: lessons/welcome.md: needs unknown lesson 'nothing'"]
    assert edit("welcome", {"needs": [], "level": "hard"}) == ["error: lessons/welcome.md: level must be one of core, advanced"]


def test_exercises_and_sources(tmp_path):
    text = "## 一\n\n题目\n\n```\n## 不是标题\n```\n\n### 答案\n\n- 步骤\n\n## Two\n\nQ\n\n### Answer\n\nA\n"
    one, two = parse_exercises(text)
    assert one.title == "一" and "## 不是标题" in one.question and one.answer == "- 步骤"
    assert (two.question, two.answer) == ("Q", "A")
    body, sources = split_sources("## 要点\n\n甲\n\n## 出处\n\n- 书\n\n## 例子\n\n乙\n")
    assert sources == "## 出处\n\n- 书" and "乙" in body and "出处" not in body
    root = make_library(tmp_path)
    (root / "exercises" / "welcome.md").write_text("## 一\n\n只有题目\n", encoding="utf-8")
    (root / "exercises" / "nobody.md").write_text(text, encoding="utf-8")
    messages = [str(i) for i in check(load(root)) if i.level == "error"]
    assert messages == ["error: exercises/nobody.md: unknown lesson 'nobody'", "error: exercises/welcome.md: '一' has no answer"]


def test_superscripts_and_subscripts():
    assert render("a^(p−1)/2^ 和 L~N~[1/2]，**2^10^**") == (
        "<p>a<sup>(p−1)/2</sup> 和 L<sub>N</sub>[1/2]，<strong>2<sup>10</sup></strong></p>")
    assert render("`a^2^`，2 ^ 3 ^ 4，~~x~~，~ y ~") == "<p><code>a^2^</code>，2 ^ 3 ^ 4，~~x~~，~ y ~</p>"
    assert render("[书](https://example.org/~a/~b)") == (
        '<p><a href="https://example.org/&#126;a/&#126;b" rel="noopener" target="_blank">书</a></p>')
