# The Beamish Society website

The Society's static landing page: `index.html`, served by Vercel from this folder with the
headers in `vercel.json`. No build step and no JavaScript dependencies.

## Checking a change

Run `make check`. It runs what CI's required check runs: the HTML is well formed, the
permanent anchors are there, every `#` link names an element, every local file the page names
exists in this folder, and `vercel.json` still sends its three security headers. `make help`
lists the words. To look at the page, see the README's "Preview".

The HTML check is strict on purpose: close every element, even where HTML would let you
leave out the end tag (`</p>`, `</li>`, `</td>`), and never write `<div/>`. It reads `href` and
`src`; it does not read `srcset` or CSS `url()`, so check those by eye.

## How a change lands

A pull request to `main` whose `check / required` passes; the owner merges it. Nobody pushes
to `main` directly.

## Rules for this repository

- Keep the permanent anchors `#latent-a2a`, `#jabberwock`, `#magic-glass-box` and
  `#imitation-krab`. Other pages link to them.
- Keep private research material out of this folder: everything in it is deployed.
- Do not weaken the headers in `vercel.json`.
