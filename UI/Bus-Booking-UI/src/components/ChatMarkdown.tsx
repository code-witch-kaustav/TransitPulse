import { Fragment, type ReactNode } from 'react';

const STATUS_BADGE_MAP: Record<string, string> = {
  CONFIRMED: 'bg-[#D1FAE5] text-[#064E3B] border-[#6EE7B7]',
  SUCCESS: 'bg-[#D1FAE5] text-[#064E3B] border-[#6EE7B7]',
  REFUNDED: 'bg-[#D1FAE5] text-[#064E3B] border-[#6EE7B7]',
  PARTIALLY_CANCELLED: 'bg-[#FEF3C7] text-[#78350F] border-[#FCD34D]',
  PARTIALLY_REFUNDED: 'bg-[#DBEAFE] text-[#1E3A8A] border-[#93C5FD]',
  PENDING: 'bg-[#FEF3C7] text-[#78350F] border-[#FCD34D]',
  PENDING_PAYMENT: 'bg-[#FEF3C7] text-[#78350F] border-[#FCD34D]',
  PENDING_APPROVAL: 'bg-[#FEF3C7] text-[#78350F] border-[#FCD34D]',
  CANCELLED: 'bg-[#FFDAD6] text-[#93000A] border-[#FCA5A5]',
  FAILED: 'bg-[#FFDAD6] text-[#93000A] border-[#FCA5A5]',
  DECLINED: 'bg-[#FFDAD6] text-[#93000A] border-[#FCA5A5]',
};

/** Parses inline Markdown (**bold**, *italic*, `code`) into pure XSS-safe React nodes. */
function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const tokens: ReactNode[] = [];
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*\n]+\*)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let idx = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      tokens.push(text.slice(lastIndex, match.index));
    }
    const raw = match[0];
    const k = `${keyPrefix}-${idx++}`;
    if (raw.startsWith('`') && raw.endsWith('`')) {
      const code = raw.slice(1, -1);
      const badgeCls = STATUS_BADGE_MAP[code];
      if (badgeCls) {
        tokens.push(
          <span
            key={k}
            className={`inline-flex items-center rounded-full border px-2 py-0.5 font-mono text-[10.5px] font-bold ${badgeCls}`}
          >
            {code}
          </span>
        );
      } else {
        tokens.push(
          <code
            key={k}
            className="whitespace-nowrap rounded-md bg-[#EFF4FF] px-1.5 py-0.5 font-mono text-[12px] font-semibold text-[#00355F]"
          >
            {code}
          </code>
        );
      }
    } else if (raw.startsWith('**') && raw.endsWith('**')) {
      const boldText = raw.slice(2, -2);
      const badgeCls = STATUS_BADGE_MAP[boldText];
      if (badgeCls) {
        tokens.push(
          <span
            key={k}
            className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10.5px] font-bold ${badgeCls}`}
          >
            {boldText}
          </span>
        );
      } else {
        tokens.push(
          <strong key={k} className="font-semibold text-[#0D1C2E]">
            {renderInline(boldText, `${k}-b`)}
          </strong>
        );
      }
    } else if (raw.startsWith('*') && raw.endsWith('*')) {
      tokens.push(
        <em key={k} className="italic text-[#334155]">
          {raw.slice(1, -1)}
        </em>
      );
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    tokens.push(text.slice(lastIndex));
  }
  return tokens;
}

interface ListEntry {
  indent: number;
  ordered: boolean;
  label?: string;
  content: string;
}

function isTableDivider(line: string): boolean {
  return /^\s*\|?(?:\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$/.test(line);
}

function splitTableRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((c) => c.trim());
}

/**
 * Pure React, XSS-safe Markdown renderer styled after Gemini responses.
 * Handles headings, paragraphs, bold/italic, inline code pills, status badges,
 * nested bullet/numbered lists, horizontal rules, and compact tables.
 */
export function ChatMarkdown({ text, streaming = false }: { text: string; streaming?: boolean }) {
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  const blocks: ReactNode[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i++;
      continue;
    }

    // Horizontal rule
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      blocks.push(<hr key={`hr-${i}`} className="my-2 border-[#E2E8F0]" />);
      i++;
      continue;
    }

    // Heading (#, ##, ###)
    const headingMatch = /^(#{1,3})\s+(.+)$/.exec(trimmed);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const cls =
        level === 1
          ? 'mt-3 mb-1 font-display text-[15px] font-bold text-[#00355F]'
          : level === 2
          ? 'mt-2.5 mb-1 font-display text-[14px] font-bold text-[#00355F]'
          : 'mt-2.5 mb-1 text-[12px] font-bold uppercase tracking-wide text-[#00355F]';
      blocks.push(
        <div key={`h-${i}`} className={cls}>
          {renderInline(headingMatch[2], `hi-${i}`)}
        </div>
      );
      i++;
      continue;
    }

    // Blockquote (> ...)
    if (trimmed.startsWith('>')) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ''));
        i++;
      }
      blocks.push(
        <blockquote
          key={`bq-${i}`}
          className="my-2 rounded-r-lg border-l-4 border-[#006C53] bg-[#EFF4FF]/70 px-3 py-2 text-[12.5px] leading-relaxed text-[#334155]"
        >
          {quoteLines.map((ql, qi) => (
            <Fragment key={qi}>
              {qi > 0 && <br />}
              {renderInline(ql, `bqi-${i}-${qi}`)}
            </Fragment>
          ))}
        </blockquote>
      );
      continue;
    }

    // Markdown table
    if (trimmed.includes('|') && i + 1 < lines.length && isTableDivider(lines[i + 1])) {
      const headers = splitTableRow(trimmed);
      const rows: string[][] = [];
      i += 2;
      while (i < lines.length && lines[i].trim().includes('|') && lines[i].trim() !== '') {
        rows.push(splitTableRow(lines[i]));
        i++;
      }
      blocks.push(
        <div key={`tbl-${i}`} className="my-2 overflow-x-auto rounded-xl border border-[#E2E8F0] bg-white">
          <table className="w-full text-left text-[12px]">
            <thead className="bg-[#EFF4FF] text-[#00355F]">
              <tr>
                {headers.map((h, hi) => (
                  <th key={hi} className="whitespace-nowrap px-2.5 py-1.5 font-semibold">
                    {renderInline(h, `th-${i}-${hi}`)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9]">
              {rows.map((row, ri) => (
                <tr key={ri}>
                  {row.map((cell, ci) => {
                    const plainStatus = STATUS_BADGE_MAP[cell.trim()];
                    return (
                      <td key={ci} className="whitespace-nowrap px-2.5 py-1.5 text-[#334155]">
                        {plainStatus ? (
                          <span
                            className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10.5px] font-bold ${plainStatus}`}
                          >
                            {cell.trim()}
                          </span>
                        ) : (
                          renderInline(cell, `td-${i}-${ri}-${ci}`)
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // Bullet or numbered list (supports nested sub-bullets)
    const listMatch = /^(\s*)([-*]|\d+\.)\s+(.+)$/.exec(line);
    if (listMatch) {
      const entries: ListEntry[] = [];
      while (i < lines.length) {
        const m = /^(\s*)([-*]|\d+\.)\s+(.+)$/.exec(lines[i]);
        if (!m) break;
        entries.push({
          indent: m[1].length,
          ordered: /\d+\./.test(m[2]),
          label: /\d+\./.test(m[2]) ? m[2] : undefined,
          content: m[3],
        });
        i++;
      }
      blocks.push(
        <div key={`list-${i}`} className="my-1.5 space-y-1">
          {entries.map((entry, ei) => {
            const nested = entry.indent >= 2;
            return (
              <div
                key={ei}
                className={`flex items-start gap-2 leading-relaxed ${nested ? 'pl-5 text-[13px]' : 'text-[13.5px]'}`}
              >
                {entry.ordered ? (
                  <span className="mt-[1px] inline-flex h-5 min-w-[20px] shrink-0 items-center justify-center rounded-full bg-[#EFF4FF] px-1 text-[11px] font-bold text-[#00355F]">
                    {entry.label?.replace('.', '')}
                  </span>
                ) : (
                  <span
                    className={`mt-2 shrink-0 rounded-full ${
                      nested ? 'h-1.5 w-1.5 bg-[#94A3B8]' : 'h-1.5 w-1.5 bg-[#006C53]'
                    }`}
                  />
                )}
                <div className="min-w-0 flex-1 text-[#1E293B]">
                  {renderInline(entry.content, `li-${i}-${ei}`)}
                </div>
              </div>
            );
          })}
        </div>
      );
      continue;
    }

    // Paragraph (coalesce consecutive plain lines)
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !/^(#{1,3})\s+/.test(lines[i].trim()) &&
      !/^>\s?/.test(lines[i].trim()) &&
      !/^(\s*)([-*]|\d+\.)\s+/.test(lines[i]) &&
      !/^(-{3,}|\*{3,}|_{3,})$/.test(lines[i].trim()) &&
      !(lines[i].trim().includes('|') && i + 1 < lines.length && isTableDivider(lines[i + 1]))
    ) {
      paraLines.push(lines[i].trim());
      i++;
    }
    blocks.push(
      <p key={`p-${i}`} className="text-[13.5px] leading-relaxed text-[#1E293B]">
        {paraLines.map((pl, pi) => (
          <Fragment key={pi}>
            {pi > 0 && <br />}
            {renderInline(pl, `pi-${i}-${pi}`)}
          </Fragment>
        ))}
      </p>
    );
  }

  return (
    <div className="space-y-1.5 break-words">
      {blocks}
      {streaming && (
        <span
          aria-hidden="true"
          className="ml-0.5 inline-block h-4 w-[3px] animate-pulse rounded-full bg-[#006C53] align-middle"
        />
      )}
    </div>
  );
}
