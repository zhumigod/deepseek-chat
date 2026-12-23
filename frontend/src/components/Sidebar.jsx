const PencilIcon = (
  <svg width="14" height="14" viewBox="0 0 14 14"><path d="M9.5 2.5l2 2L4 12H2v-2l7.5-7.5z" fill="none" stroke="currentColor" strokeWidth="1.2" strokeLinejoin="round" /></svg>
)
const TrashIcon = (
  <svg width="14" height="14" viewBox="0 0 14 14"><path d="M2.5 3.5h9M5.5 3.5V2h3v1.5M4 3.5l.5 8h5l.5-8" fill="none" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round" /></svg>
)

export default function Sidebar({
  convs, activeId, onNew, onOpen, onRename, onDelete,
  balance, username, onApiKey, onLogout,
}) {
  return (
    <aside className="sidebar">
      <div className="side-top">
        <div className="brand">
          <span className="brand-dot" />
          DeepSeek
        </div>
        <button className="new-chat" onClick={onNew}>
          <span className="plus">＋</span> 新建对话
        </button>
      </div>
      <div className="conv-list">
        {convs.length === 0 && <div className="conv-empty">暂无会话，点击上方新建对话</div>}
        {convs.map((c) => (
          <div
            key={c.id}
            className={'conv-item' + (c.id === activeId ? ' active' : '')}
            onClick={() => onOpen(c.id)}
            title={c.title}
          >
            <span className="conv-title">{c.title}</span>
            <span className="conv-actions" onClick={(e) => e.stopPropagation()}>
              <button title="重命名" onClick={() => onRename(c)}>{PencilIcon}</button>
              <button title="删除会话" onClick={() => onDelete(c)}>{TrashIcon}</button>
            </span>
          </div>
        ))}
      </div>
      <div className="side-bottom">
        <div className="balance">
          {balance && balance.available
            ? `余额: ${balance.currency} ${balance.total_balance}`
            : `余额: --${balance && balance.reason ? '（' + balance.reason + '）' : ''}`}
        </div>
        <button className="link-btn" onClick={onApiKey}>更换 API Key</button>
        <div className="user-row">
          <span className="user-name" title={username}>{username}</span>
          <button className="link-btn" onClick={onLogout}>退出</button>
        </div>
      </div>
    </aside>
  )
}
