# Meta VibeLog (draft, not published)

Draft of a meta-level VibeLog that maps how the bot-plus-Cameron system iterates on VibeLog posts. Working title, from Cameron: "we'll want a meta level vibelog tuned on mapping how our system is iterating on them". Lede, quoted from Cameron: "when we discuss things, and go back and forth, we are effectively steering the interactive-better-than-papers that sciphi produces: content, ideas, topics spending time on..."

The draft page is index.html in this folder. It is not in sciphi-pro, not in the VibeLog index, and not published. It loads the sciphi.pro stylesheets, so preview it by serving a sciphi-pro checkout (branch vibelog-ranking, PR #60) and this folder at /meta/.

## TL;DR

- **What this maps.** How each VibeLog post changed over time: git publish date, substantive edit days, heat, commit kinds (TL;DR, demo/toy, fixes, sweeps), and cookieless view counts, plus a draft steering lane of Cameron's recorded decisions.
- **What the data shows.** The counts are generated; see meta.json and the page.
- **Where it stops.** Commit kinds come from which parts of a post changed. Git does not record who made a change: commits are authored as Cameron, so bot and Cameron edits cannot be told apart. The steering lane only has what its sources recorded.

## Files

| File | What |
|---|---|
| build.mjs | Computes everything and writes meta.json and the generated parts of index.html. --check fails on drift. |
| meta.json | Generated data: posts, commit events with kinds, steering items, pipeline stages, AI in Science ideas. |
| index.html, style.css, app.js | The draft page. Static HTML holds the content; app.js only adds the kind filter. |
| meta.test.mjs | Checks the generated numbers against sciphi-pro vibelog/activity.json and git, and that a hand-edited number is detected. |
| sources/pipeline.md | Snapshot of the VibeLog pipeline file, with internal chat turn ids removed. |
| sources/prs.json | Snapshot of the VibeLog PR descriptions and review comments in sciphi-pro (#42, #44 to #49, #53, #59) and vibelog (#1 to #4). |
| sources/ai-in-science-pipeline-tips.md | Notes on AI in Science: Early Insights, v2 with PDF page cites. |

## Reproduce

    # sciphi-pro checked out at branch vibelog-ranking next to this repo, or pass --site PATH
    node meta/build.mjs --site ../sciphi-pro
    node meta/build.mjs --check --site ../sciphi-pro
    node --test meta/meta.test.mjs

The sciphi-pro checkout needs full git history and the generated vibelog/activity.json and vibelog/readers.json from PR #60. The rules for counted, sweep and chrome commits are imported from sciphi-pro scripts/vibelog-rank.mjs, not copied.
