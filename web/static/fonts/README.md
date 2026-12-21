# Local Fonts

ZenoCRM bundles open-source web fonts locally so the application works completely offline without external font requests:

- **Persian & Arabic**: `Vazirmatn` (`400`, `500`, `600`, `700`) — SIL Open Font License 1.1
- **Latin**: `DM Sans` (`400`, `500`, `600`, `700`) — SIL Open Font License 1.1

## Using Licensed Dana Fonts (`dana-3` / `dana-p`)

If you hold a commercial license for the Dana font family, copy your font files into this directory as:

- `dana-3-regular.woff2` / `dana-3-medium.woff2` / `dana-3-bold.woff2`
- `dana-p-regular.woff2` / `dana-p-medium.woff2` / `dana-p-bold.woff2`

Then uncomment the `@font-face` blocks marked `Dana (Optional Local Font)` in `web/static/css/app.css` and rebuild static files.
