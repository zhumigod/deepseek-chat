import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneLight } from 'react-syntax-highlighter/dist/esm/styles/prism'

function Code({ className, children }) {
  const text = String(children).replace(/\n$/, '')
  const match = /language-(\w+)/.exec(className || '')
  if (match || text.includes('\n')) {
    return (
      <SyntaxHighlighter style={oneLight} language={match ? match[1] : 'text'} PreTag="div" customStyle={{ margin: 0, borderRadius: 8 }}>
        {text}
      </SyntaxHighlighter>
    )
  }
  return <code className="inline-code">{children}</code>
}

/** Markdown 流式渲染：content 每次增量更新都会重新渲染，天然支持流式。 */
export default function Markdown({ content }) {
  return (
    <div className="markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ code: Code }}>
        {content || ''}
      </ReactMarkdown>
    </div>
  )
}
