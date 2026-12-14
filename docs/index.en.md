# ChatTutorial

Keep original tutorials on your computer, organized by topic. Each lesson has its own folder with a Markdown guide for instructions, illustrations and exercises. Add a public video link and chapter timestamps when you have a recording.

<div class="grid cards" markdown>

-   **Write your first lesson**

    Start with a written guide and add a video later.

    [Create a lesson](#start)

-   **Organize video files**

    Keep the original recording local and share notes with timestamps.

    [Manage videos and footage](capability-map.md#video)

-   **Find a lesson**

    Filter by topic or send JSON to another tool.

    [Browse commands and options](cli-tree.md)

-   **Build a catalog in Python**

    Read titles, video URLs and file paths from your collection.

    [Explore the Python API](interface-tree.md)

</div>

## Create a lesson { #start }

Use Python 3.10 or later. In the directory where you want to keep your collection, run the following commands.

```bash
python -m pip install ChatTutorial
chattutorial new photo 01-light --title "Photograph a still life with window light"
chattutorial list --topic photo
```

Open `tutorials/photo/01-light/README.md`. Replace the first step in the Chinese template with “Place a cup beside a window so the light falls on it from one side.” Keep the title on the first line after `# `. Save and run `chattutorial list` again to see the current title.

To keep lessons elsewhere, pass `--root my-lessons` to both commands. Run `chattutorial --help` for help.
