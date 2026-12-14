import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import Markdown from './Markdown'

describe('Markdown', () => {
  it('renders common markdown blocks without raw HTML', () => {
    const text = [
      '# Heading',
      'A **bold** line with `code` and a [link](https://example.com).',
      '- one',
      '- two',
      '> quoted',
      '```js',
      'const value = 1',
      '```',
    ].join('\n')

    const { container } = render(<Markdown text={text} />)

    expect(screen.getByRole('heading', { name: 'Heading' })).toBeInTheDocument()
    expect(screen.getByText('bold').tagName).toBe('STRONG')
    expect(screen.getByText('code').tagName).toBe('CODE')
    expect(screen.getByRole('link', { name: 'link' })).toHaveAttribute(
      'href',
      'https://example.com',
    )
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
    expect(screen.getByText('quoted').tagName).toBe('BLOCKQUOTE')
    expect(container.querySelector('pre code')).toHaveTextContent('const value = 1')
  })

  it('does not render unsafe links or script elements', () => {
    const { container } = render(
      <Markdown text={'[bad](javascript:alert(1)) <script>alert(1)</script>'} />,
    )

    expect(container.querySelector('a')).toBeNull()
    expect(container.querySelector('script')).toBeNull()
    expect(container).toHaveTextContent('[bad](javascript:alert(1)) <script>alert(1)</script>')
  })

  it('returns nothing for empty text', () => {
    const { container } = render(<Markdown text="" />)
    expect(container).toBeEmptyDOMElement()
  })
})
