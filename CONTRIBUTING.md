# Contributing

Issues and pull requests are welcome: new widgets (battery, more data), better drawings, more
devices, fixes for other AI assistants.

## Setup

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

Node ≥ 18 is needed for the smoke-test tests (they are skipped without it); zeus-cli needs Node ≥ 22.

## Rules

- Everything in English: code, comments, messages, docs.
- Runtime dependencies stay Pillow + numpy. Bundled fonts must be OFL (add them to
  `skills/zepp-watchface/fonts/README.md` and `OFL.txt`).
- New feature → failing test first, then the code. Keep generator output deterministic.
- A new widget follows "Adding a new element" in `skills/zepp-watchface/references/generator.md`:
  generator, `templates/watchface/index.js`, smoke test, references.
- Look at the previews of `examples/night-mountains` after visual changes, and regenerate them
  if the example changed.
- Never commit images you do not have the rights to.
- Before publishing, list your own private terms (project names, appIds, local paths), one per
  line, in `.private-terms` at the repository root: it is git-ignored, and `tests/test_docs.py`
  fails if any of them appears in the repository.

## Contact

Antonio Annunziata <antann@gmail.com>
