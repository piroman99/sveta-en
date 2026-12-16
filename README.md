# Sveta · Stories — English

English edition of the visual-novel line about Sveta, a first-year student in
Moscow in 1996. One project: a chooser page and the stories under it.

Open `index.html` and pick a story.

| # | Story | Scenes | Folder |
|---|-------|--------|--------|
| 1 | An Ordinary Day of Sveta | 11 | `ordinary-day/` |
| 2 | How Sveta Spent Her Day Off and What Came of It | 6 | `weekend/` |
| 3 | How Sveta Stayed | 7 | `stayed/` |
| 4 | How Sveta Met the New Year | — | a dashed slot in `index.html`, not written yet |

The Russian originals: [sveta-vn](https://github.com/piroman99/sveta-vn),
[sveta-stories](https://github.com/piroman99/sveta-stories), live at
[sveta1996.ru](https://sveta1996.ru/).

## Translation

Russian → English by `anthropic/claude-opus-4.8`, then edited line by line by
`google/gemini-4-carbon` (both through PlusVibe); manual fixes live in
`_work/<story>.overrides.json`. Style guide and glossary: `tools/_en_guide.md`.

A third, blind pass (`tools/_en_taste.py`) reads only the English, without the
Russian, and rewrites lines that still sound translated; the accepted ones are
applied with `tools/_en_taste_apply.py`. It changed 42 lines of 397.

```sh
python3 tools/_en_pipeline.py ordinary_day extract
python3 tools/_en_pipeline.py ordinary_day translate
python3 tools/_en_pipeline.py ordinary_day edit
python3 tools/_en_pipeline.py ordinary_day render
python3 tools/_en_pipeline.py ordinary_day status
```

One source line is one page: the structure of the Russian script (nodes, `@bg`,
music keys, fork labels) is kept 1:1, so frames, music and sound effects are
reused as they are.

## Layout

The repository root is the site root. On itch.io the whole repository is zipped
with `index.html` at the zip root.

MIT, see `LICENSE`.
