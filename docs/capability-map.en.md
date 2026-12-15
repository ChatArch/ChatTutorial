# Managing lessons and media

Markdown lessons, one folder each, come first. The [tutorial site](#site) follows.

## Markdown lessons

| Goal | Action | Result |
| --- | --- | --- |
| Start a written guide | `chattutorial new photo 02-angle --title "Find a new angle"` | Creates a guide and a local media folder. Existing folders are left intact. |
| Include a video | Supply `--video` when creating the lesson | Adds a viewing link and a chapter template. |
| Rename a lesson | Edit the first heading in `README.md` | The next listing reads the new title. |
| Browse one topic | `chattutorial list --topic photo` | Lists only lessons under that topic. |
| Export a catalog | `chattutorial list --json > lessons.json` | Saves a snapshot. Run it again after edits. |

### File layout

```text
tutorials/
└── photo/
    └── 02-angle/
        ├── README.md
        └── media/
```

Start topic and lesson folder names with a letter or digit. Subsequent characters can also include hyphens and underscores. Listings sort by folder name, so prefixes such as `01-light` and `02-angle` keep lessons in teaching order. The first line of each guide must start with `# ` followed by the title. Listings skip files without that heading.

### Manage videos and footage { #video }

Keep original recordings in the lesson’s `media/` folder. For a new video lesson, replace this example URL with a public video address.

```bash
chattutorial new photo 03-shadow --title "Soften a shadow" --video https://example.org/videos/shadow
```

Replace the sample chapter times with your own, such as `00:00 Set up the light` and `00:35 Add a reflector`. To add a video to an existing lesson, copy the generated Markdown link onto a separate line below the title and change its URL. Keep the original Chinese link label so the listing can recognize it.

ChatTutorial checks HTTP and HTTPS URL syntax locally. It never checks playback, hosts, uploads or downloads video. Check for temporary signatures and private access parameters before sharing links.

!!! note "Original recordings and shared illustrations"
    Each new lesson includes a `media/.gitignore` to exclude raw files from normal Git staging. Review staged files before publishing. For illustrations you want readers to see, create an `images/` folder next to the guide and use relative links.

## Tutorial site { #site }

| Capability | Entry point | Python module |
| --- | --- | --- |
| Library format: topics, lessons, config, local overrides | [Library format](library-format.md) | `chattutorial.site.library` |
| Example library | `chattutorial init` | `chattutorial.site.scaffold` |
| Checks for format, videos, durations, subtitles, chapters and tags | `chattutorial check` | `chattutorial.site.check` |
| Course page (introduction, syllabus by unit, progress) and lesson page (player, transcript, exercises, next lesson) | `chattutorial serve` | `chattutorial.site.server` |
| Tag groups and vocabularies, with an index of lessons by tag | `tags` in `tutorial.yml` | `chattutorial.site.library` |
| Sentence feedback: comment, reply, done, re-anchoring, import | Lesson page, `chattutorial feedback …` | `chattutorial.site.feedback` |
| Review page with status, filters and open feedback (after login) | Review on the site | `chattutorial.site.server` |
| Verdicts and local comments | Lesson page | `chattutorial.site.notes` |
| ChatComment instead of local comments, one thread per lesson | `comments` in `tutorial.yml` | |
| Login before editing, with local accounts or a login gateway | `chattutorial user …`, `login` in `tutorial.yml` | `chattutorial.site.auth` |

The site does not transcode videos or read the lessons created by `new`. All logged-in accounts have the same permissions.
