import { useEffect, useRef, useState } from 'react'

const MODELS = [
  { key: 'flash', label: 'DeepSeek-V4.1-Flash' },
  { key: 'v4-pro', label: 'DeepSeek-V4-Pro' },
]

export default function Composer({
  value, onChange, onSend, onStop, streaming,
  model, setModel, thinking, setThinking, search, setSearch,
}) {
  const taRef = useRef(null)
  const menuRef = useRef(null)
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    function onDocClick(e) {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false)
    }
    document.addEventListener('mousedown', onDocClick)
    return () => document.removeEventListener('mousedown', onDocClick)
  }, [])

  function autoResize() {
    const ta = taRef.current
    if (!ta) return
    ta.style.height = 'auto'
    ta.style.height = Math.min(ta.scrollHeight, 200) + 'px'
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      if (!streaming) onSend()
    }
  }

  const current = MODELS.find((m) => m.key === model) || MODELS[0]

  return (
    <div className="composer-wrap">
      <div className="composer">
        <textarea
          ref={taRef}
          rows={1}
          value={value}
          placeholder="给 DeepSeek 发送消息"
          onChange={(e) => { onChange(e.target.value); autoResize() }}
          onKeyDown={onKeyDown}
        />
        <div className="composer-bar">
          <div className="composer-toggles">
            <button className={'chip' + (thinking ? ' active' : '')} onClick={() => setThinking(!thinking)}>
              深度思考
            </button>
            <button className={'chip' + (search ? ' active' : '')} onClick={() => setSearch(!search)}>
              联网搜索
            </button>
          </div>
          <div className="composer-right">
            <div className="model-select" ref={menuRef}>
              <button className="model-btn" onClick={() => setMenuOpen(!menuOpen)}>
                {current.label}
                <svg width="10" height="6" viewBox="0 0 10 6"><path d="M1 1l4 4 4-4" stroke="currentColor" strokeWidth="1.5" fill="none" /></svg>
              </button>
              {menuOpen && (
                <div className="model-menu">
                  {MODELS.map((m) => (
                    <button
                      key={m.key}
                      className={'model-option' + (m.key === model ? ' selected' : '')}
                      onClick={() => { setModel(m.key); setMenuOpen(false) }}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>
              )}
            </div>
            {streaming ? (
              <button className="send-btn stop" title="停止生成" onClick={onStop}>
                <svg width="12" height="12" viewBox="0 0 12 12"><rect x="2" y="2" width="8" height="8" rx="1.5" fill="currentColor" /></svg>
              </button>
            ) : (
              <button className="send-btn" title="发送 (Enter)" disabled={!value.trim()} onClick={onSend}>
                <svg width="14" height="14" viewBox="0 0 14 14"><path d="M7 12V2M3 6l4-4 4 4" stroke="currentColor" strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
              </button>
            )}
          </div>
        </div>
      </div>
      <div className="composer-hint">内容由 AI 生成，请甄别使用 · Enter 发送 / Shift+Enter 换行</div>
    </div>
  )
}
