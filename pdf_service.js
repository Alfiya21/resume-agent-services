/**
 * PDF Generation Microservice
 * Converts resume markdown/HTML to a clean, ATS-safe PDF.
 *
 * Deploy: Cloud Run, Render, Railway, or any Node host.
 * Endpoint called by n8n workflow node "Generate PDF".
 *
 * Setup:
 *   npm install express puppeteer marked
 *   node pdf_service.js
 */

const express = require('express');
const puppeteer = require('puppeteer');
const { marked } = require('marked');

const app = express();
app.use(express.json({ limit: '5mb' }));

const RESUME_CSS = `
  @page { margin: 0.4in; }
  body {
    font-family: 'Calibri', 'Arial', sans-serif;
    font-size: 10.5pt;
    line-height: 1.35;
    color: #1a1a1a;
    max-width: 100%;
  }
  h1 { font-size: 16pt; margin: 0 0 2px 0; font-weight: 700; }
  h2 {
    font-size: 11.5pt;
    margin: 10px 0 4px 0;
    font-weight: 700;
    border-bottom: 1px solid #333;
    padding-bottom: 2px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }
  h3 { font-size: 10.5pt; margin: 6px 0 2px 0; font-weight: 700; }
  p { margin: 2px 0; }
  ul { margin: 2px 0 6px 0; padding-left: 18px; }
  li { margin: 1px 0; }
  a { color: #1a1a1a; text-decoration: none; }
  .contact-line { font-size: 9.5pt; margin-bottom: 8px; }
  strong { font-weight: 700; }
`;

function markdownToHtmlDoc(markdownContent) {
  const bodyHtml = marked.parse(markdownContent);
  return `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>${RESUME_CSS}</style>
</head>
<body>${bodyHtml}</body>
</html>`;
}

app.post('/generate', async (req, res) => {
  try {
    const { markdown, html, filename } = req.body;

    if (!markdown && !html) {
      return res.status(400).json({ error: 'Provide either markdown or html field' });
    }

    const fullHtml = html || markdownToHtmlDoc(markdown);

    const browser = await puppeteer.launch({
      headless: 'new',
      args: ['--no-sandbox', '--disable-setuid-sandbox'],
    });
    const page = await browser.newPage();
    await page.setContent(fullHtml, { waitUntil: 'networkidle0' });

    const pdfBuffer = await page.pdf({
      format: 'Letter',
      printBackground: true,
      margin: { top: '0.4in', bottom: '0.4in', left: '0.4in', right: '0.4in' },
    });

    await browser.close();

    res.set({
      'Content-Type': 'application/pdf',
      'Content-Disposition': `attachment; filename="${filename || 'resume.pdf'}"`,
    });
    res.send(pdfBuffer);
  } catch (err) {
    console.error('PDF generation error:', err);
    res.status(500).json({ error: err.message });
  }
});

app.get('/health', (req, res) => res.json({ status: 'ok' }));

const PORT = process.env.PORT || 8080;
app.listen(PORT, () => console.log(`PDF service running on port ${PORT}`));
