import React from 'react'

// Lightweight, dependency-free markdown renderer. It builds React nodes
// (never raw HTML), so untrusted model output cannot inject markup.
const INLINE_PATTERN = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*\n]+\*|\[[^\]]+\]\((?:https?:\/\/|mailto:)[^)\s]+\))/g
const LIST_ITEM = /^\s*(?:[-*+]|\d+\.)\s+/
const HEADING = /^\s*(#{1,6})\s+(.*)$/
const QUOTE = /^\s*>\s?(.*)$/
const FENCE = /^\s*```([\w-]*)\s*$/

function renderInline(text, keyPrefix) {
  const nodes = []
  let lastIndex = 0
  let match
  const pattern = new RegExp(INLINE_PATTERN.source, 'g')
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index))
    }
    const token = match[0]
    const key = `${keyPrefix}-${match.index}`
    if (token.startsWith('`')) {
      nodes.push(
        <code key={key} className="rounded bg-[#0D1F1A]/[0.06] px-1.5 py-0.5 font-mono text-[0.85em] text-[#0D1F1A]">
          {token.slice(1, -1)}
        </code>,
      )
    } else if (token.startsWith('**')) {
      nodes.push(<strong key={key}>{renderInline(token.slice(2, -2), key)}</strong>)
    } else if (token.startsWith('*')) {
      nodes.push(<em key={key}>{renderInline(token.slice(1, -1), key)}</em>)
    } else {
      const linkMatch = token.match(/^\[([^\]]+)\]\(([^)\s]+)\)$/)
      if (linkMatch && /^(https?:\/\/|mailto:)/i.test(linkMatch[2])) {
        nodes.push(
          <a
            key={key}
            href={linkMatch[2]}
            target="_blank"
            rel="noreferrer noopener"
            className="font-semibold text-[#0F9D7A] underline decoration-[#0F9D7A]/40 underline-offset-2 hover:decoration-[#0F9D7A]"
          >
            {linkMatch[1]}
          </a>,
        )
      } else {
        nodes.push(token)
      }
    }
    lastIndex = match.index + token.length
  }
  if (lastIndex < text.length) nodes.push(text.slice(lastIndex))
  return nodes
}

function parseBlocks(text) {
  const lines = String(text || '').replace(/\r\n/g, '\n').split('\n')
  const blocks = []
  let index = 0

  while (index < lines.length) {
    const line = lines[index]

    if (!line.trim()) {
      index += 1
      continue
    }

    const fence = line.match(FENCE)
    if (fence) {
      const code = []
      index += 1
      while (index < lines.length && !/^\s*```\s*$/.test(lines[index])) {
        code.push(lines[index])
        index += 1
      }
      index += 1
      blocks.push({ type: 'code', language: fence[1], content: code.join('\n') })
      continue
    }

    const heading = line.match(HEADING)
    if (heading) {
      blocks.push({ type: 'heading', level: heading[1].length, content: heading[2] })
      index += 1
      continue
    }

    if (LIST_ITEM.test(line)) {
      const ordered = /^\s*\d+\./.test(line)
      const items = []
      while (index < lines.length && LIST_ITEM.test(lines[index])) {
        items.push(lines[index].replace(LIST_ITEM, ''))
        index += 1
      }
      blocks.push({ type: ordered ? 'ol' : 'ul', items })
      continue
    }

    const quote = line.match(QUOTE)
    if (quote) {
      const parts = []
      while (index < lines.length) {
        const next = lines[index].match(QUOTE)
        if (!next) break
        parts.push(next[1])
        index += 1
      }
      blocks.push({ type: 'quote', content: parts.join(' ') })
      continue
    }

    const paragraph = [line]
    index += 1
    while (
      index < lines.length &&
      lines[index].trim() &&
      !LIST_ITEM.test(lines[index]) &&
      !HEADING.test(lines[index]) &&
      !QUOTE.test(lines[index]) &&
      !FENCE.test(lines[index])
    ) {
      paragraph.push(lines[index])
      index += 1
    }
    blocks.push({ type: 'paragraph', content: paragraph.join(' ') })
  }

  return blocks
}

const HEADING_SIZES = {
  1: 'text-lg font-bold',
  2: 'text-base font-bold',
  3: 'text-sm font-bold',
  4: 'text-sm font-semibold',
  5: 'text-xs font-bold uppercase tracking-wider',
  6: 'text-xs font-bold uppercase tracking-wider',
}

export default function Markdown({ text, className = '' }) {
  if (!text) return null
  const blocks = parseBlocks(text)

  return (
    <div className={`space-y-2.5 text-sm leading-relaxed ${className}`}>
      {blocks.map((block, blockIndex) => {
        const key = `block-${blockIndex}`
        switch (block.type) {
          case 'code':
            return (
              <pre
                key={key}
                className="overflow-x-auto rounded-xl bg-[#0D1F1A] p-3.5 text-xs leading-relaxed text-white/90"
              >
                <code className="font-mono">{block.content}</code>
              </pre>
            )
          case 'heading': {
            const Tag = `h${Math.min(block.level + 2, 6)}`
            return (
              <Tag key={key} className={`text-[#0D1F1A] ${HEADING_SIZES[block.level] || HEADING_SIZES[3]}`}>
                {renderInline(block.content, key)}
              </Tag>
            )
          }
          case 'ul':
            return (
              <ul key={key} className="list-disc space-y-1 pl-5">
                {block.items.map((item, itemIndex) => (
                  <li key={`${key}-${itemIndex}`}>{renderInline(item, `${key}-${itemIndex}`)}</li>
                ))}
              </ul>
            )
          case 'ol':
            return (
              <ol key={key} className="list-decimal space-y-1 pl-5">
                {block.items.map((item, itemIndex) => (
                  <li key={`${key}-${itemIndex}`}>{renderInline(item, `${key}-${itemIndex}`)}</li>
                ))}
              </ol>
            )
          case 'quote':
            return (
              <blockquote key={key} className="border-l-2 border-[#0F9D7A]/50 pl-3 italic text-[#0D1F1A]/70">
                {renderInline(block.content, key)}
              </blockquote>
            )
          default:
            return <p key={key}>{renderInline(block.content, key)}</p>
        }
      })}
    </div>
  )
}
