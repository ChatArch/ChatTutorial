# ChatTutorial

Keep original tutorials on your computer, organized by topic. Each lesson has its own folder with a Markdown guide for instructions, illustrations and exercises. Add a public video link and chapter timestamps when you have a recording.

You can also describe a collection in `tutorial.yml` and serve it as a site for watching videos and commenting on single sentences. The two uses have different file formats, and you can use either one on its own.

<div class="grid cards" markdown>

-   **Group lessons by topic**

    Create two photography lessons and find their guides by topic.

    [Watch the CLI demo](#start)

-   **Organize video files**

    Keep the original recording local and share notes with timestamps.

    [Manage videos and footage](capability-map.md#video)

-   **Find a lesson**

    Filter by topic or send JSON to another tool.

    [Browse commands and options](cli-tree.md)

-   **Build a catalog in Python**

    Read titles, video URLs and file paths from your collection.

    [Explore the Python API](interface-tree.md)

-   **Build a tutorial site**

    Watch, jump to a sentence, comment on it, and log in to edit.

    [Start the site](#site)

</div>

## Create two photography lessons { #start }

Use Python 3.10 or later. In the directory where you want to keep your collection, run the following commands.

![ChatTutorial creates two photography lessons and lists their titles and Markdown paths](assets/examples/photo-lessons-en.gif)

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title 'Window light'
chattutorial new photo 02-angle --title 'Camera angles'
chattutorial list --topic photo
```

Open `tutorials/photo/01-light/README.md`. Replace the first step in the Chinese template with “Place a cup beside a window so the light falls on it from one side.” Keep the title on the first line after `# `. Save and run `chattutorial list` again to see the current title.

To keep lessons elsewhere, pass `--root my-lessons` to both commands. Run `chattutorial --help` for help.

## Build a tutorial site { #site }

```bash
chattutorial init my-tutorials
chattutorial check -L my-tutorials
chattutorial serve -L my-tutorials      # http://127.0.0.1:10387/
```

`init` creates an example library, `check` checks the format and the video files, and `serve` starts the site. Put videos and their `.srt` subtitles (same name) in a media folder, and write one Markdown file per lesson in `lessons/`.

The site is read-only by default. To comment or edit, create an account with `chattutorial user add <NAME> -L my-tutorials`, then log in at the top right of the page.

Continue with the [library format](library-format.md), the [site features](capability-map.md#site) and the [site commands](cli-tree.md#site).
