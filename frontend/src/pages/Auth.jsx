import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, setAuth } from '../api.js'

export default function Auth({ mode }) {
  const isLogin = mode === 'login'
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setError('')
    if (!isLogin && password !== confirm) {
      setError('两次输入的密码不一致')
      return
    }
    setLoading(true)
    try {
      const data = isLogin ? await api.login(username, password) : await api.register(username, password)
      setAuth(data.token, data.username)
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={submit}>
        <div className="auth-brand">
          <span className="brand-dot" />
          DeepSeek
        </div>
        <h2>{isLogin ? '登录' : '注册'}</h2>
        <p className="auth-sub">{isLogin ? '登录后开始与 DeepSeek 对话' : '创建账号，开启你的 AI 对话'}</p>
        <label>
          用户名
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="3-32 位字符"
            autoComplete="username"
            required
          />
        </label>
        <label>
          密码
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="至少 6 位"
            autoComplete={isLogin ? 'current-password' : 'new-password'}
            required
          />
        </label>
        {!isLogin && (
          <label>
            确认密码
            <input
              type="password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              placeholder="再次输入密码"
              autoComplete="new-password"
              required
            />
          </label>
        )}
        {error && <div className="auth-error">{error}</div>}
        <button className="auth-submit" disabled={loading}>
          {loading ? '请稍候…' : isLogin ? '登 录' : '注 册'}
        </button>
        <div className="auth-switch">
          {isLogin ? (
            <>
              还没有账号？<Link to="/register">立即注册</Link>
            </>
          ) : (
            <>
              已有账号？<Link to="/login">去登录</Link>
            </>
          )}
        </div>
      </form>
    </div>
  )
}
