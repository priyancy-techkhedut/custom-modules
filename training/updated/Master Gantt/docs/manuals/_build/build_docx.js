#!/usr/bin/env node
/*
 * Markdown -> Word user manual (TechKhedut brand).
 *
 *   node build_docx.js manual.md out.docx
 *
 * Markdown conventions (see MANUAL_SOURCE_GUIDE.md):
 *   front matter between --- lines: title, subtitle, product, version, publisher, website,
 *     support, date, copyright, doc_id, icon (path), header
 *   <!-- toc -->                       the Table of Contents
 *   <!-- part: I | Getting Started -->  a part divider page
 *   <!-- widths: 25,75 -->             column widths (percent) for the next table
 *   <!-- pagebreak -->
 *   ![Figure 7-2: Caption](figures/FIG-07-02.png)   embedded if the file exists, else a placeholder
 *   <!-- fig: nav=... | capture=... | data=... -->   checklist metadata (ignored here)
 *   > **Note:** / **Important:** / **Warning:** / **Tip:**   callouts
 */
const fs = require('fs');
const path = require('path');
const { marked } = require('marked');
const d = require('docx');
const {
    Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType,
    BorderStyle, AlignmentType, HeadingLevel, PageBreak, TableOfContents, StyleLevel, Header, Footer,
    PageNumber, TabStopType, LevelFormat, ExternalHyperlink, VerticalAlign, TableLayoutType, HeightRule,
    SectionType, NumberFormat,
} = d;

// ---- brand -------------------------------------------------------------------------------
const C = {
    navy: '14324A', secondary: '2B5F8A', sky: '4DA3E3', gold: 'F2B200', pale: 'F2F8FD', rule: 'D9E8F5',
    slate: '506E86', green: '2B8A3E', red: 'C92A2A', text: '1E2B37', white: 'FFFFFF', code: 'F4F6F8',
};
const CALLOUT = {
    Note: { bar: C.sky, tint: 'EAF4FC', label: '2272B5' },
    Tip: { bar: C.green, tint: 'EAF6EC', label: C.green },
    Important: { bar: C.gold, tint: 'FFF6DB', label: '9A6B00' },
    Warning: { bar: C.red, tint: 'FDECEC', label: C.red },
};
const FONT = 'Calibri';
const MONO = 'Consolas';
const PAGE_W = 11906, PAGE_H = 16838, MARGIN = 1134; // A4, 2 cm
const TEXT_W = PAGE_W - 2 * MARGIN;

const [src, out] = process.argv.slice(2);
const baseDir = path.dirname(path.resolve(src));
let raw = fs.readFileSync(src, 'utf8');

// ---- front matter ------------------------------------------------------------------------
const meta = {};
const fm = raw.match(/^---\n([\s\S]*?)\n---\n/);
if (fm) {
    for (const line of fm[1].split('\n')) {
        const m = line.match(/^(\w+):\s*(.*)$/);
        if (m) meta[m[1]] = m[2].replace(/^"|"$/g, '');
    }
    raw = raw.slice(fm[0].length);
}

// ---- inline ------------------------------------------------------------------------------
const unescape = (s) => s.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'");

function inlineRuns(tokens, fmt = {}) {
    const runs = [];
    for (const t of tokens || []) {
        switch (t.type) {
            case 'strong': runs.push(...inlineRuns(t.tokens, { ...fmt, bold: true })); break;
            case 'em': runs.push(...inlineRuns(t.tokens, { ...fmt, italics: true })); break;
            case 'del': runs.push(...inlineRuns(t.tokens, { ...fmt, strike: true })); break;
            case 'codespan':
                runs.push(new TextRun({ text: unescape(t.text), font: MONO, size: (fmt.size || 21) - 2,
                    color: fmt.color || '8A3B12', bold: fmt.bold, shading: { type: ShadingType.CLEAR, fill: 'F1F3F5', color: 'auto' } }));
                break;
            case 'link':
                runs.push(new ExternalHyperlink({ link: t.href, children: inlineRuns(t.tokens, { ...fmt, color: '2272B5', underline: {} }) }));
                break;
            case 'br': runs.push(new TextRun({ break: 1 })); break;
            case 'html': break;
            case 'text':
            case 'escape':
                if (t.tokens) runs.push(...inlineRuns(t.tokens, fmt));
                else runs.push(new TextRun({ text: unescape(t.text), ...fmt }));
                break;
            default:
                runs.push(new TextRun({ text: unescape(t.raw || t.text || ''), ...fmt }));
        }
    }
    return runs;
}

// ---- helpers -----------------------------------------------------------------------------
const border = (color, size = 4, style = BorderStyle.SINGLE) => ({ style, size, color });
const noBorder = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const allBorders = (b) => ({ top: b, bottom: b, left: b, right: b });

function pngSize(file) {
    const buf = fs.readFileSync(file);
    if (buf.toString('ascii', 1, 4) === 'PNG') return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20), buf, type: 'png' };
    // JPEG: scan for SOF0/2
    let i = 2;
    while (i < buf.length) {
        const marker = buf[i + 1]; const len = buf.readUInt16BE(i + 2);
        if (marker >= 0xc0 && marker <= 0xc2) return { h: buf.readUInt16BE(i + 5), w: buf.readUInt16BE(i + 7), buf, type: 'jpg' };
        i += 2 + len;
    }
    throw new Error('unknown image ' + file);
}

// numbered lists: one numbering instance per list so each procedure restarts at 1
let listInstance = 0;

function listParagraphs(list, level = 0, instance = null) {
    const paras = [];
    const ordered = list.ordered;
    if (ordered && instance === null) instance = ++listInstance;
    for (const item of list.items) {
        let first = true;
        for (const tok of item.tokens) {
            if (tok.type === 'list') {
                paras.push(...listParagraphs(tok, level + 1, tok.ordered ? ++listInstance : null));
            } else if (tok.type === 'text' || tok.type === 'paragraph') {
                const runs = inlineRuns(tok.tokens || [{ type: 'text', text: tok.text }]);
                paras.push(new Paragraph({
                    children: runs,
                    numbering: first ? (ordered ? { reference: 'steps', level, instance } : { reference: 'bullets', level }) : undefined,
                    indent: first ? undefined : { left: 360 * (level + 1) + 360 },
                    spacing: { before: 40, after: 60 },
                }));
                first = false;
            } else if (tok.type === 'blockquote') {
                paras.push(...callout(tok, 360 * (level + 1) + 360));
            } else if (tok.type === 'code') {
                paras.push(...codeBox(tok.text, 360 * (level + 1) + 360));
            } else if (tok.type === 'space') {
                // skip
            } else {
                paras.push(...block(tok));
            }
        }
    }
    return paras;
}

function callout(tok, indent = 0) {
    // first strong token: Note / Tip / Important / Warning
    const first = tok.tokens[0];
    let kind = 'Note';
    let inner = first && first.tokens ? [...first.tokens] : [];
    if (inner[0] && inner[0].type === 'strong') {
        const label = inner[0].text.replace(/:$/, '').trim();
        if (CALLOUT[label]) { kind = label; inner.shift(); }
    }
    const style = CALLOUT[kind];
    const paraOpts = {
        shading: { type: ShadingType.CLEAR, fill: style.tint, color: 'auto' },
        border: { left: border(style.bar, 24), top: border(style.tint, 4), bottom: border(style.tint, 4), right: border(style.tint, 4) },
        indent: { left: indent + 120, right: 120 },
        spacing: { before: 0, after: 0, line: 276 },
    };
    const paras = [];
    const blocks = [{ tokens: inner }, ...tok.tokens.slice(1)];
    blocks.forEach((b, i) => {
        const children = [];
        if (i === 0) children.push(new TextRun({ text: kind.toUpperCase() + '   ', bold: true, color: style.label, size: 18 }));
        if (b.type === 'list') {
            b.items.forEach((it) => paras.push(new Paragraph({ ...paraOpts, children: [new TextRun({ text: '–  ' }), ...inlineRuns(it.tokens[0].tokens || [])] })));
            return;
        }
        if (b.type === 'space') return;
        children.push(...inlineRuns(b.tokens || []));
        paras.push(new Paragraph({ ...paraOpts, children }));
    });
    // spacing around the box
    return [new Paragraph({ spacing: { before: 0, after: 0 }, children: [], style: 'Spacer' }), ...paras,
        new Paragraph({ spacing: { before: 0, after: 0 }, children: [], style: 'Spacer' })];
}

function codeBox(text, indent = 0) {
    const lines = text.replace(/\t/g, '    ').split('\n');
    const b = border('C9D6E2', 4);
    // shrink the font so the longest line fits the box (Consolas: about 0.55 em per character)
    const longest = Math.max(1, ...lines.map((l) => [...l].length));
    const room = (TEXT_W - indent - 360) / 20;
    const size = Math.max(11, Math.min(17, Math.floor((room / (0.55 * longest)) * 2)));
    return [new Paragraph({ style: 'Spacer', children: [] }), ...lines.map((line) => new Paragraph({
        children: [new TextRun({ text: line.length ? line : ' ', font: MONO, size, color: '1E2B37' })],
        shading: { type: ShadingType.CLEAR, fill: C.code, color: 'auto' },
        border: { top: b, bottom: b, left: border(C.slate, 12), right: b },
        indent: { left: indent + 120, right: 120 },
        spacing: { before: 0, after: 0, line: 240 },
        keepLines: true,
    })), new Paragraph({ style: 'Spacer', children: [] })];
}

let pendingWidths = null;

function table(tok) {
    const ncol = tok.header.length;
    let pct = pendingWidths && pendingWidths.length === ncol ? pendingWidths : null;
    pendingWidths = null;
    if (!pct) {
        // size columns to content: weight by the longest cell text (capped), with a floor
        const lens = tok.header.map((h, i) => {
            const cells = [h, ...tok.rows.map((r) => r[i])].map((c) => unescape(c.text).length);
            const avg = cells.reduce((a, b) => a + b, 0) / cells.length;
            return Math.min(Math.max(avg, Math.max(...cells) * 0.45, unescape(h.text).length, 6), 60);
        });
        const total = lens.reduce((a, b) => a + b, 0);
        pct = lens.map((l) => (l / total) * 100);
    }
    const sum = pct.reduce((a, b) => a + b, 0);
    const widths = pct.map((p) => Math.floor((p / sum) * TEXT_W));
    widths[widths.length - 1] += TEXT_W - widths.reduce((a, b) => a + b, 0);
    const cellBorders = allBorders(border(C.rule, 4));
    const mkCell = (cell, i, header, rowIdx) => new TableCell({
        width: { size: widths[i], type: WidthType.DXA },
        shading: header ? { type: ShadingType.CLEAR, fill: C.navy, color: 'auto' }
            : (rowIdx % 2 === 1 ? { type: ShadingType.CLEAR, fill: C.pale, color: 'auto' } : undefined),
        borders: header ? allBorders(border(C.navy, 4)) : cellBorders,
        margins: { top: 60, bottom: 60, left: 100, right: 100 },
        verticalAlign: VerticalAlign.TOP,
        children: [new Paragraph({
            spacing: { before: 0, after: 0, line: 252 },
            alignment: tok.align[i] === 'center' ? AlignmentType.CENTER : tok.align[i] === 'right' ? AlignmentType.RIGHT : AlignmentType.LEFT,
            children: inlineRuns(cell.tokens, header ? { bold: true, color: C.white, size: 19 } : { size: 19 }),
        })],
    });
    return [new Table({
        width: { size: TEXT_W, type: WidthType.DXA },
        columnWidths: widths,
        layout: TableLayoutType.FIXED,
        rows: [
            new TableRow({ tableHeader: true, cantSplit: true, children: tok.header.map((c, i) => mkCell(c, i, true, 0)) }),
            ...tok.rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((c, i) => mkCell(c, i, false, ri)) })),
        ],
    }), new Paragraph({ style: 'Spacer', children: [] })];
}

function figure(img) {
    const alt = unescape(img.text || '');
    const file = path.resolve(baseDir, img.href);
    const id = path.basename(img.href);
    const caption = new Paragraph({ style: 'Caption', keepLines: true, children: [new TextRun({ text: alt })] });
    if (fs.existsSync(file)) {
        const { w, h, buf, type } = pngSize(file);
        const maxW = TEXT_W / 20 * 1.333 - 16;   // px at 96 dpi
        const maxH = 560;
        const scale = Math.min(maxW / w, maxH / h, 1);
        const pw = Math.round(w * scale), ph = Math.round(h * scale);
        const cellW = Math.round(pw * 15) + 160;
        return [new Table({
            width: { size: cellW, type: WidthType.DXA }, columnWidths: [cellW], alignment: AlignmentType.CENTER,
            layout: TableLayoutType.FIXED,
            rows: [new TableRow({ cantSplit: true, children: [new TableCell({
                width: { size: cellW, type: WidthType.DXA }, borders: allBorders(border('B8CADB', 4)),
                margins: { top: 60, bottom: 60, left: 60, right: 60 },
                children: [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 0, after: 0 },
                    children: [new ImageRun({ data: buf, type, transformation: { width: pw, height: ph },
                        altText: { title: id, description: alt, name: id } })] })],
            })] })],
        }), caption];
    }
    // placeholder
    const dash = border(C.slate, 8, BorderStyle.DASHED);
    return [new Table({
        width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W], layout: TableLayoutType.FIXED,
        rows: [new TableRow({ height: { value: 2600, rule: HeightRule.ATLEAST }, cantSplit: true, children: [new TableCell({
            width: { size: TEXT_W, type: WidthType.DXA }, borders: allBorders(dash), verticalAlign: VerticalAlign.CENTER,
            shading: { type: ShadingType.CLEAR, fill: 'F7F9FB', color: 'auto' },
            children: [
                new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: 'FIGURE PLACEHOLDER', bold: true, color: C.slate, size: 18 })] }),
                new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: id, bold: true, color: C.navy, size: 28, font: MONO })] }),
                new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: 'Insert the screenshot listed for this ID in Screenshot_Checklist.xlsx', italics: true, color: C.slate, size: 18 })] }),
            ],
        })] })],
    }), caption];
}

function partPage(num, title) {
    return [
        new Paragraph({ children: [new PageBreak()] }),
        new Paragraph({ spacing: { before: 3600 }, children: [] }),
        new Paragraph({ style: 'PartTitle', children: [new TextRun({ text: `Part ${num}`, color: C.sky, size: 30, bold: true, break: 0 }),
            new TextRun({ text: title, break: 1 })] }),
        new Paragraph({ border: { bottom: border(C.gold, 24) }, spacing: { after: 240 }, indent: { right: 6000 }, children: [] }),
    ];
}

// ---- block -------------------------------------------------------------------------------
const procLabels = /^(Purpose|Navigation|Before you begin|Steps|Result|Example|Worked example)\.?$/;

function block(tok) {
    switch (tok.type) {
        case 'heading': {
            const levels = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4];
            return [new Paragraph({ heading: levels[Math.min(tok.depth, 4) - 1], children: inlineRuns(tok.tokens) })];
        }
        case 'paragraph': {
            const toks = tok.tokens;
            if (toks.length === 1 && toks[0].type === 'image') return figure(toks[0]);
            // procedure run-in heads: **Purpose.** text
            if (toks[0] && toks[0].type === 'strong' && procLabels.test(toks[0].text.trim())) {
                const label = toks[0].text.replace(/\.$/, '');
                return [new Paragraph({ style: 'ProcBody', children: [
                    new TextRun({ text: label + '  ', bold: true, color: C.secondary }),
                    ...inlineRuns(toks.slice(1)),
                ] })];
            }
            return [new Paragraph({ children: inlineRuns(toks) })];
        }
        case 'list': return listParagraphs(tok);
        case 'blockquote': return callout(tok);
        case 'code': return codeBox(tok.text);
        case 'table': return table(tok);
        case 'hr': return [new Paragraph({ border: { bottom: border(C.rule, 6) }, children: [] })];
        case 'html': {
            const html = tok.raw.trim();
            let m;
            if (html === '<!-- toc -->') return 'TOC';
            if (html === '<!-- pagebreak -->') return [new Paragraph({ children: [new PageBreak()] })];
            if ((m = html.match(/^<!--\s*part:\s*([^|]+)\|\s*(.+?)\s*-->$/))) return partPage(m[1].trim(), m[2].trim());
            if ((m = html.match(/^<!--\s*widths:\s*([\d.,\s]+)-->$/))) { pendingWidths = m[1].split(',').map(Number); return []; }
            return [];
        }
        case 'space': return [];
        default: return tok.text ? [new Paragraph({ children: [new TextRun(unescape(tok.text))] })] : [];
    }
}

// ---- cover -------------------------------------------------------------------------------
function cover() {
    const kids = [];
    const iconPath = meta.icon && path.resolve(baseDir, meta.icon);
    kids.push(new Paragraph({ spacing: { before: 600, after: 0 }, children: [] }));
    if (iconPath && fs.existsSync(iconPath)) {
        const { buf, type } = pngSize(iconPath);
        kids.push(new Paragraph({ children: [new ImageRun({ data: buf, type, transformation: { width: 96, height: 96 },
            altText: { title: 'icon', description: 'Product icon', name: 'icon' } })] }));
    }
    kids.push(new Paragraph({ spacing: { before: 360, after: 0 }, children: [new TextRun({ text: (meta.publisher || '').toUpperCase(), bold: true, color: C.sky, size: 22, characterSpacing: 40 })] }));
    kids.push(new Paragraph({ spacing: { before: 120, after: 0, line: 240 }, children: [new TextRun({ text: meta.product || meta.title, bold: true, color: C.navy, size: 64, font: FONT })] }));
    kids.push(new Paragraph({ spacing: { before: 60, after: 120 }, children: [new TextRun({ text: meta.title || 'User Manual', color: C.secondary, size: 40 })] }));
    kids.push(new Paragraph({ border: { bottom: border(C.gold, 36) }, indent: { right: 7200 }, spacing: { after: 360 }, children: [] }));
    if (meta.subtitle) kids.push(new Paragraph({ spacing: { after: 1400 }, children: [new TextRun({ text: meta.subtitle, color: C.slate, size: 24 })] }));
    const rows = [
        ['Product', meta.product_full || meta.product],
        ['Version', meta.version],
        ['Platform', meta.platform],
        ['Publisher', meta.publisher],
        ['Support', meta.support],
        ['Issue date', meta.date],
        ['Document ID', meta.doc_id],
    ].filter((r) => r[1]);
    const w1 = 2400, w2 = 6000;
    kids.push(new Table({
        width: { size: w1 + w2, type: WidthType.DXA }, columnWidths: [w1, w2], layout: TableLayoutType.FIXED,
        rows: rows.map(([k, v]) => new TableRow({ children: [
            new TableCell({ width: { size: w1, type: WidthType.DXA }, borders: { top: noBorder, left: noBorder, right: noBorder, bottom: border(C.rule, 4) },
                margins: { top: 70, bottom: 70, left: 0, right: 100 },
                children: [new Paragraph({ spacing: { before: 0, after: 0 }, children: [new TextRun({ text: k.toUpperCase(), bold: true, color: C.slate, size: 17 })] })] }),
            new TableCell({ width: { size: w2, type: WidthType.DXA }, borders: { top: noBorder, left: noBorder, right: noBorder, bottom: border(C.rule, 4) },
                margins: { top: 70, bottom: 70, left: 100, right: 0 },
                children: [new Paragraph({ spacing: { before: 0, after: 0 }, children: [new TextRun({ text: v, color: C.text, size: 20 })] })] }),
        ] })),
    }));
    kids.push(new Paragraph({ spacing: { before: 1800 }, children: [new TextRun({ text: meta.copyright || '', color: C.slate, size: 16 })] }));
    if (meta.legal) kids.push(new Paragraph({ children: [new TextRun({ text: meta.legal, color: C.slate, size: 15, italics: true })] }));
    return kids;
}

// ---- assemble ----------------------------------------------------------------------------
const tokens = marked.lexer(raw, { gfm: true });
const pre = [], post = [];
let target = pre;
for (const tok of tokens) {
    const res = block(tok);
    if (res === 'TOC') {
        target = post;
        post.push(new Paragraph({ style: 'TocHeading', children: [new TextRun('Contents')] }));
        post.push(new TableOfContents('Contents', { hyperlink: true, headingStyleRange: '1-3', stylesWithLevels: [new StyleLevel('PartTitle', 1)] }));
        continue;
    }
    target.push(...res);
}

const headerTitle = meta.header || `${meta.product} — ${meta.title}`;
const tabs = [{ type: TabStopType.RIGHT, position: TEXT_W }];
const header = new Header({ children: [new Paragraph({
    tabStops: tabs, border: { bottom: border(C.rule, 4, BorderStyle.SINGLE) }, spacing: { after: 0 },
    children: [new TextRun({ text: headerTitle, color: C.slate, size: 16 }), new TextRun({ text: `\tVersion ${meta.version}`, color: C.slate, size: 16 })],
})] });
const footer = new Footer({ children: [new Paragraph({
    tabStops: tabs, border: { top: border(C.rule, 4) }, spacing: { before: 0 },
    children: [
        new TextRun({ text: `${meta.publisher}  ·  ${meta.website || ''}`, color: C.slate, size: 16 }),
        new TextRun({ children: ['\tPage ', PageNumber.CURRENT, ' of ', PageNumber.TOTAL_PAGES_IN_SECTION], color: C.slate, size: 16 }),
    ],
})] });

const pageProps = { page: { size: { width: PAGE_W, height: PAGE_H }, margin: { top: 1250, bottom: 1134, left: MARGIN, right: MARGIN, header: 560, footer: 560 } } };

const doc = new Document({
    creator: meta.publisher, title: `${meta.product} ${meta.title}`, description: meta.subtitle,
    features: { updateFields: true },
    styles: {
        default: { document: { run: { font: FONT, size: 21, color: C.text }, paragraph: { spacing: { after: 120, line: 276 } } } },
        paragraphStyles: [
            { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
                run: { font: FONT, size: 40, bold: true, color: C.navy },
                paragraph: { pageBreakBefore: true, spacing: { before: 240, after: 240 }, outlineLevel: 0, keepNext: true,
                    border: { bottom: border(C.sky, 12) } } },
            { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
                run: { font: FONT, size: 30, bold: true, color: C.navy },
                paragraph: { spacing: { before: 360, after: 120 }, outlineLevel: 1, keepNext: true } },
            { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true,
                run: { font: FONT, size: 25, bold: true, color: C.secondary },
                paragraph: { spacing: { before: 280, after: 100 }, outlineLevel: 2, keepNext: true } },
            { id: 'Heading4', name: 'Heading 4', basedOn: 'Normal', next: 'Normal', quickFormat: true,
                run: { font: FONT, size: 22, bold: true, color: C.slate },
                paragraph: { spacing: { before: 200, after: 80 }, outlineLevel: 3, keepNext: true } },
            { id: 'PartTitle', name: 'PartTitle', basedOn: 'Normal', next: 'Normal',
                run: { font: FONT, size: 60, bold: true, color: C.navy }, paragraph: { outlineLevel: 0, spacing: { after: 200 } } },
            { id: 'TocHeading', name: 'TOC Heading Custom', basedOn: 'Normal',
                run: { font: FONT, size: 40, bold: true, color: C.navy }, paragraph: { pageBreakBefore: true, spacing: { after: 240 }, border: { bottom: border(C.sky, 12) } } },
            { id: 'TOC1', name: 'toc 1', basedOn: 'Normal', next: 'Normal', run: { bold: true, color: C.navy, size: 21 }, paragraph: { spacing: { before: 140, after: 40 } } },
            { id: 'TOC2', name: 'toc 2', basedOn: 'Normal', next: 'Normal', run: { size: 20 }, paragraph: { indent: { left: 300 }, spacing: { before: 0, after: 20 } } },
            { id: 'TOC3', name: 'toc 3', basedOn: 'Normal', next: 'Normal', run: { size: 19, color: C.slate }, paragraph: { indent: { left: 600 }, spacing: { before: 0, after: 0 } } },
            { id: 'Caption', name: 'Caption', basedOn: 'Normal', next: 'Normal', run: { italics: true, size: 18, color: C.slate },
                paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 80, after: 240 } } },
            { id: 'ProcBody', name: 'Procedure Label', basedOn: 'Normal', next: 'Normal', paragraph: { spacing: { before: 60, after: 80 } } },
            { id: 'Spacer', name: 'Spacer', basedOn: 'Normal', run: { size: 8 }, paragraph: { spacing: { before: 0, after: 80, line: 120 } } },
        ],
    },
    numbering: { config: [
        { reference: 'steps', levels: [
            { level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT,
                style: { run: { bold: true, color: C.secondary }, paragraph: { indent: { left: 400, hanging: 400 } } } },
            { level: 1, format: LevelFormat.LOWER_LETTER, text: '%2.', alignment: AlignmentType.LEFT,
                style: { paragraph: { indent: { left: 800, hanging: 360 } } } },
            { level: 2, format: LevelFormat.LOWER_ROMAN, text: '%3.', alignment: AlignmentType.LEFT,
                style: { paragraph: { indent: { left: 1160, hanging: 360 } } } },
        ] },
        { reference: 'bullets', levels: [
            { level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
                style: { run: { color: C.sky }, paragraph: { indent: { left: 400, hanging: 280 } } } },
            { level: 1, format: LevelFormat.BULLET, text: '–', alignment: AlignmentType.LEFT,
                style: { paragraph: { indent: { left: 800, hanging: 280 } } } },
            { level: 2, format: LevelFormat.BULLET, text: '◦', alignment: AlignmentType.LEFT,
                style: { paragraph: { indent: { left: 1160, hanging: 280 } } } },
        ] },
    ] },
    sections: [
        { properties: { ...pageProps }, children: cover() },
        { properties: { ...pageProps, type: SectionType.NEXT_PAGE, page: { ...pageProps.page, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } } },
            headers: { default: header }, footers: { default: footer }, children: [...pre, ...post] },
    ],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(out, buf); console.log('wrote', out); });
