# The Beamish Society

A static landing page for the Society’s open-source research. Serve the repository root directly. No build step or JavaScript dependencies are required.

## Preview

Run `python3 -m http.server 8000 --bind 127.0.0.1` here and open http://127.0.0.1:8000/. Check the navigation, email link and public GitHub destinations on desktop and mobile. The page works without JavaScript. Google Fonts supplies Pinyon Script and Cormorant Garamond when available.

## Check

`make check` verifies the page as CI does: well-formed HTML, the permanent anchors, every
link, and the security headers in `vercel.json`.

## Maintain

- Edit the page and its social description in `index.html`. Styles, frontispiece and optional scroll effects are inline.
- Keep the permanent anchors `#latent-a2a`, `#jabberwock`, `#magic-glass-box` and `#imitation-krab`. Link to public research records when released.
- Use this directory as the Vercel root with the existing `vercel.json`. Keep private research materials out of the deployment.
