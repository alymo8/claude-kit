# Next steps

Where the kit's next improvements come from: articles and sessions that
change how we build, and the ordered list of work they lead to.

- [`learning/`](learning/): one note per article (or per session that taught
  us something worth keeping). Each note says what the source argues, where
  the kit falls short of it, what we decided, and which actions it led to.
- [`backlog.md`](backlog.md): the ordered next steps drawn from every note,
  with their status. This is the list to pick the next spec from.

## Adding an article

1. Copy the template below to `learning/YYYY-MM-DD-<short-slug>.md`.
2. Write it in our own words. Quote at most one short line; never paste the
   article.
3. Add each action to `backlog.md` with a link back to the note, or update
   an existing backlog entry when the article strengthens it.
4. When an action ships, mark it done in both places and name the PR or ADR.

```markdown
# <Article title>

- **Source:** <author>, "<title>" (<year>), <link>
- **Read:** YYYY-MM-DD
- **Status:** open | partly acted on | done

## What it argues
## Where the kit stands
## What we decided (and what we rejected)
## Learnings from the sessions
## Actions
| # | Action | Status | Where |
```

This repo is public: never name private repositories, clients or a
machine's username in these notes; describe them generically ("a product
repo").
