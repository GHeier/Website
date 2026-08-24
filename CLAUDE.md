# CLAUDE.md

Project context for Claude Code. Read this before making changes.

## What this is

A simple personal website built with **Eleventy (11ty) v3**, a static site
generator. It has a few info pages plus a **Links** page that renders a feed of
links from a local JSON file. It's deliberately small and is being built partly
as a learning exercise, so favour clarity over cleverness: readable templates,
plain CSS, and comments that explain *why*, not just *what*. Don't introduce
build tooling, frameworks, or dependencies beyond Eleventy unless asked.

## Stack and requirements

- Node.js 18+ and npm.
- Eleventy v3 (`@11ty/eleventy`, in `devDependencies`). No other runtime deps.
- Templating language: **Nunjucks** (`.njk`). Markdown files also run through
  Nunjucks, so `{{ variables }}` and `{% tags %}` work in `.md` too.
- No CSS framework, no bundler, no client-side JavaScript. System fonts only.

## Commands

```sh
npm install      # install Eleventy (once)
npm start        # dev server + live reload at http://localhost:8080
npm run build    # write the production site to _site/
```

`_site/` is generated output — never edit it by hand and don't commit it.

## Project structure

```
.eleventy.js            Eleventy config: dir setup, CSS passthrough, custom filters.
src/
  _includes/base.njk    Shared page shell (header, nav, footer). Pages slot into {{ content }}.
  _data/site.json       Global site data: title, author, tagline, nav menu.
  _data/links.json      The feed — an array of link objects. This is the data source
                        for the Links page.
  index.njk             Home page.
  about.md              About page (Markdown, on purpose, to exercise both formats).
  links.njk             Links page: loops over the `links` array.
  css/style.css         All styling. Design tokens (colours, fonts, spacing) are
                        CSS variables in the :root block at the top.
```

## How the key pieces work

**Layouts.** Every page sets `layout: base.njk` in its front matter and its body
is injected into `{{ content }}` in `src/_includes/base.njk`. Add shared chrome
(header, nav, footer, `<head>` tags) there, once — not per page.

**Global data.** Any file in `src/_data/` is loaded automatically and exposed as
a variable named after the file. So `site.json` → `site`, and `links.json` →
`links`. To change the site title or nav, edit `site.json`. To change the feed,
edit `links.json`.

**The feed.** `links.njk` iterates `links` with
`{% for item in links | sort(true, false, "date") %}`. The `sort` filter orders
newest-first. This relies on dates being ISO strings (`YYYY-MM-DD`), which sort
chronologically as plain text — keep that format. Each item has exactly four
fields: `source`, `title`, `url`, `date`.

**Dates.** `.eleventy.js` defines a `readableDate` filter that turns
`2026-08-05` into `Aug 5, 2026`. It pins parsing to UTC (`+ "T00:00:00Z"` and
`timeZone: "UTC"`) to avoid the off-by-one-day bug you get from local-timezone
date parsing. Preserve that when touching date logic.

**CSS.** `.eleventy.js` has `addPassthroughCopy("src/css")`, which copies the
stylesheet through to the output verbatim. Without a passthrough rule Eleventy
ignores files it doesn't know how to process, so any new static asset folder
(images, fonts) needs its own passthrough line.

## Design

The look is a restrained "technical logbook": near-white paper background
(`--bg: #fbfbf9`, intentionally *not* a cream tone), near-black ink, one indigo
accent (`--accent: #3a4fd6`) used sparingly, hairline rules, and monospace for
metadata (nav, source tags, dates) against a system-sans body. The signature
element is the feed: each entry shows a bracketed mono `[source]` tag, the title
as the link, and a muted date, so the page reads like a dated index.

All colours, fonts, and spacing are CSS variables at the top of `style.css` —
restyle by changing those, not by scattering literal values through the rules.
Keep the quality floor: mobile-responsive, visible `:focus-visible` outlines,
and `prefers-reduced-motion` respected. These already exist; don't regress them.

## Common tasks

- **Add a link to the feed:** append an object to `src/_data/links.json` with
  `source`, `title`, `url`, `date` (ISO). No template changes needed.
- **Add a page:** create `src/whatever.njk` (or `.md`) with
  `layout: base.njk` front matter; add a `permalink` if you want a clean URL
  like `/whatever/`. Add it to the `nav` array in `site.json` to link it.
- **Change site name / author / nav:** edit `src/_data/site.json`.
- **Restyle:** edit the `:root` variables in `src/css/style.css` first.

## Planned next step: real feeds

`links.json` is a hand-written stand-in. The intended next step is to replace it
with a data file that fetches real RSS/Atom feeds **at build time** and outputs
the same four-field shape, so `links.njk` keeps working unchanged. Approach:

- Add `@11ty/eleventy-fetch` (caches responses so builds don't hammer sources).
- Add a feed parser (e.g. `rss-parser` or parse with `fast-xml-parser`).
- Create `src/_data/links.js` (a `.js` data file replacing `links.json`) that
  fetches each source's feed URL, maps entries to `{ source, title, url, date }`,
  flattens, and returns the array.
- Static hosts can't fetch these live (CORS), which is why fetching happens at
  build time; on the host (Cloudflare Pages / Netlify / GitHub Pages), add a
  scheduled rebuild (cron) so the feed refreshes periodically.

Keep the output shape identical to today's JSON so nothing downstream changes.
