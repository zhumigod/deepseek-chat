import Markdown from './Markdown.jsx'

function ThinkingBlock({ reasoning, thinking }) {
  return (
    <details className="thinking" open={thinking || undefined}>
      <summary>{thinking ? '深度思考中…' : '已深度思考'}</summary>
      <div className="thinking-body">{reasoning}</div>
    </details>
  )
}

function Sources({ sources }) {
  return (
    <div className="sources">
      <span className="sources-label">参考来源：</span>
      {sources.map((s, i) => (
        <a key={i} href={s.url} target="_blank" rel="noreferrer" title={s.snippet}>
          [{i + 1}] {s.title || s.url}
        </a>
      ))}
    </div>
  )
}

export default function MessageItem({ msg, isLast, streaming, onRegenerate }) {
  if (msg.role === 'user') {
    return (
      <div className="msg-user">
        <div className="bubble">{msg.content}</div>
      </div>
    )
  }
  const thinking = !!msg.streaming && !msg.content
  return (
    <div className="msg-assistant">
      {msg.reasoning && <ThinkingBlock reasoning={msg.reasoning} thinking={thinking} />}
      {msg.sources && msg.sources.length > 0 && <Sources sources={msg.sources} />}
      {msg.searchError && <div className="search-error">联网搜索失败：{msg.searchError}（已改用模型自身知识回答）</div>}
      <Markdown content={msg.content} />
      {msg.streaming && !msg.content && !msg.reasoning && <div className="typing">正在响应…</div>}
      {msg.error && <div className="msg-error">{msg.error}</div>}
      {!msg.streaming && !msg.error && (
        <div className="msg-actions">
          <button onClick={() => navigator.clipboard.writeText(msg.content)}>复制</button>
          {isLast && !streaming && <button onClick={onRegenerate}>重新生成</button>}
        </div>
      )}
    </div>
  )
}
