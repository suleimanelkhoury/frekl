# IBM Plex Sans for PDF export

The Excel export references the font **by name** ("IBM Plex Sans"); when
LibreOffice converts a workbook to PDF (see `app/services/pdf_export.py`)
the font must be installed system-wide — the Dockerfile copies this
directory to `/usr/local/share/fonts/ibm-plex/`.

These are the official static TTFs (Regular + Bold, "complete" build)
from the IBM Plex release
`@ibm/plex-sans@1.3.6` (SIL Open Font License):

https://github.com/IBM/plex/releases/download/%40ibm%2Fplex-sans%401.3.6/ibm-plex-sans.zip

Why not derive them from the app's self-hosted UI font
(`frontend/public/fonts/ibmplexsans-400.woff2`)?

- That woff2 is a **variable font subset** (~270 glyphs). Instantiating
  it with fonttools produces TTFs that fontconfig lists fine — but
  LibreOffice ignores them (it silently falls back to DejaVu Sans),
  and the subset would miss rare characters in user data anyway.
- The official static TTFs are full-charset builds LibreOffice embeds
  correctly (`IBMPlexSans` / `IBMPlexSans-Bold` in the PDF's fonts).

To update: download a newer release zip and copy
`ibm-plex-sans/fonts/complete/ttf/IBMPlexSans-{Regular,Bold}.ttf` here.
