import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, clearAuth, getUsername, streamChat } from '../api.js'
import Sidebar from '../components/Sidebar.jsx'
import Composer from '../components/Composer.jsx'
import MessageItem from '../components/MessageItem.jsx'
import Modal from '../components/Modal.jsx'

export default function Chat() {
  const navigate = useNavigate()
  const [convs, setConvs] = useState([])
  const [activeId, setActiveId] = useState(null)
  const [messages, setMessages] = useState([])
  const [streaming, setStreaming] = useState(false)
  const [input, setInput] = useState('')
  const [model, setModel] = useState('flash')
  const [thinking, setThinking] = useState(false)
  const [search, setSearch] = useState(false)
  const [balance, setBalance] = useState(null)
  const [modal, setModal] = useState(null) // {type:'rename'|'delete'|'apikey', conv?}
  const [modalInput, setModalInput] = useState('')
  const [modalError, setModalError] = useState('')
  const abortRef = useRef(null)
  const scrollRef = useRef(null)
  const username = getUsername()

  const refreshConvs = useCallback(() => api.listConversations().then(setConvs).catch(() => {}), [])
  const refreshBalance = useCallback(() => api.balance().then(setBalance).catch(() => {}), [])

  useEffect(() => {
    refreshConvs()
    refreshBalance()
  }, [refreshConvs, refreshBalance])

  useEffect(() => {
    const el = scrollRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messages])

  function patchLast(fn) {
    setMessages((prev) => {
      if (prev.length === 0) return prev
      const next = prev.slice()
      next[next.length - 1] = fn({ ...next[next.length - 1] })
      return next
    })
  }

  function handleEvent(ev) {
    if (ev.type === 'title') {
      setConvs((prev) => prev.map((c) => (c.id === ev.id ? { ...c, title: ev.title } : c)))
      return
    }
    if (ev.type === 'reasoning') patchLast((m) => ({ ...m, reasoning: (m.reasoning || '') + ev.delta }))
    else if (ev.type === 'content') patchLast((m) => ({ ...m, content: (m.content || '') + ev.delta }))
    else if (ev.type === 'search') patchLast((m) => ({ ...m, sources: ev.sources, searchError: ev.error }))
    else if (ev.type === 'error') patchLast((m) => ({ ...m, error: ev.message, streaming: false }))
    else if (ev.type === 'done') patchLast((m) => ({ ...m, id: ev.message_id, streaming: false }))
  }

  async function runStream(cid, payload) {
    setStreaming(true)
    abortRef.current = new AbortController()
    try {
      await streamChat(cid, payload, handleEvent, abortRef.current.signal)
    } catch (err) {
      if (err.name !== 'AbortError') patchLast((m) => ({ ...m, error: err.message, streaming: false }))
    } finally {
      patchLast((m) => ({ ...m, streaming: false }))
      setStreaming(false)
      refreshConvs()
    }
  }

  async function send() {
    const text = input.trim()
    if (!text || streaming) return
    setInput('')
    let cid = activeId
    if (!cid) {
      const conv = await api.createConversation()
      cid = conv.id
      setActiveId(cid)
      setMessages([])
      refreshConvs()
    }
    const now = Date.now()
    setMessages((prev) => [
      ...prev,
      { id: 'u' + now, role: 'user', content: text },
      { id: 'a' + now, role: 'assistant', content: '', reasoning: '', sources: null, streaming: true },
    ])
    await runStream(cid, { content: text, model, thinking, search })
  }

  async function regenerate() {
    if (streaming || !activeId) return
    setMessages((prev) => {
      const next = prev.slice()
      while (next.length && next[next.length - 1].role === 'assistant') next.pop()
      next.push({ id: 'a' + Date.now(), role: 'assistant', content: '', reasoning: '', sources: null, streaming: true })
      return next
    })
    await runStream(activeId, { regenerate: true, model, thinking, search })
  }

  function stop() {
    if (abortRef.current) abortRef.current.abort()
  }

  async function openConv(id) {
    if (streaming) stop()
    setActiveId(id)
    setMessages(await api.listMessages(id))
  }

  async function newChat() {
    if (streaming) stop()
    const conv = await api.createConversation()
    setActiveId(conv.id)
    setMessages([])
    refreshConvs()
  }

  function openModal(type, conv) {
    setModalError('')
    setModalInput(type === 'rename' ? conv.title : type === 'apikey' ? '' : '')
    setModal({ type, conv })
  }

  async function submitModal() {
    setModalError('')
    try {
      if (modal.type === 'rename') {
        const title = modalInput.trim()
        if (!title) throw new Error('标题不能为空')
        await api.renameConversation(modal.conv.id, title)
        refreshConvs()
      } else if (modal.type === 'delete') {
        await api.deleteConversation(modal.conv.id)
        if (activeId === modal.conv.id) {
          setActiveId(null)
          setMessages([])
        }
        refreshConvs()
      } else if (modal.type === 'apikey') {
        await api.setApiKey(modalInput.trim())
        refreshBalance()
      }
      setModal(null)
    } catch (err) {
      setModalError(err.message)
    }
  }

  function logout() {
    clearAuth()
    navigate('/login')
  }

  const lastAssistantIdx = messages.map((m) => m.role).lastIndexOf('assistant')

  return (
    <div className="app">
      <Sidebar
        convs={convs}
        activeId={activeId}
        onNew={newChat}
        onOpen={openConv}
        onRename={(c) => openModal('rename', c)}
        onDelete={(c) => openModal('delete', c)}
        balance={balance}
        username={username}
        onApiKey={() => openModal('apikey')}
        onLogout={logout}
      />
      <main className="chat-main">
        <div className="msg-scroll" ref={scrollRef}>
          {messages.length === 0 ? (
            <div className="empty-state">
              <div className="empty-logo">
              <span className="brand-dot big" />
              </div>
              <h1>我是 DeepSeek，很高兴见到你！</h1>
              <p>我可以帮你写代码、做规划、查资料、解答问题，请把你的任务交给我吧～</p>
            </div>
          ) : (
            <div className="msg-list">
              {messages.map((m, i) => (
                <MessageItem
                  key={m.id}
                  msg={m}
                  isLast={i === lastAssistantIdx}
                  streaming={streaming}
                  onRegenerate={regenerate}
                />
              ))}
            </div>
          )}
        </div>
        <Composer
          value={input}
          onChange={setInput}
          onSend={send}
          onStop={stop}
          streaming={streaming}
          model={model}
          setModel={setModel}
          thinking={thinking}
          setThinking={setThinking}
          search={search}
          setSearch={setSearch}
        />
      </main>

      {modal && modal.type === 'rename' && (
        <Modal
          title="重命名会话"
          onClose={() => setModal(null)}
          footer={
            <>
              <button className="btn ghost" onClick={() => setModal(null)}>取消</button>
              <button className="btn primary" onClick={submitModal}>保存</button>
            </>
          }
        >
          <input
            className="modal-input"
            value={modalInput}
            maxLength={128}
            onChange={(e) => setModalInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && submitModal()}
            autoFocus
          />
          {modalError && <div className="modal-error">{modalError}</div>}
        </Modal>
      )}
      {modal && modal.type === 'delete' && (
        <Modal
          title="删除会话"
          onClose={() => setModal(null)}
          footer={
            <>
              <button className="btn ghost" onClick={() => setModal(null)}>取消</button>
              <button className="btn danger" onClick={submitModal}>删除</button>
            </>
          }
        >
          <p>确定删除会话「{modal.conv.title}」吗？该会话下的所有消息将一并删除，且不可恢复。</p>
          {modalError && <div className="modal-error">{modalError}</div>}
        </Modal>
      )}
      {modal && modal.type === 'apikey' && (
        <Modal
          title="更换 API Key"
          onClose={() => setModal(null)}
          footer={
            <>
              <button className="btn ghost" onClick={() => setModal(null)}>取消</button>
              <button className="btn primary" onClick={submitModal}>保存</button>
            </>
          }
        >
          <p className="modal-tip">填写 DeepSeek 开放平台 API Key（platform.deepseek.com 创建），仅保存在你的账号下；留空则使用服务端默认 Key。</p>
          <input
            className="modal-input"
            value={modalInput}
            placeholder="sk-..."
            onChange={(e) => setModalInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && submitModal()}
            autoFocus
          />
          {modalError && <div className="modal-error">{modalError}</div>}
        </Modal>
      )}
    </div>
  )
}
