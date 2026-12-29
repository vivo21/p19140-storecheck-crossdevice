import type { FormEvent } from "react";

interface Props {
  username: string;
  password: string;
  error: string;
  onUsername: (value: string) => void;
  onPassword: (value: string) => void;
  onSubmit: (event: FormEvent) => void;
  onClose: () => void;
}

export default function LoginPanel({
  username,
  password,
  error,
  onUsername,
  onPassword,
  onSubmit,
  onClose,
}: Props) {
  return (
    <div className="drawer-backdrop">
      <form
        className="login-panel"
        role="dialog"
        aria-modal="true"
        aria-label="店长登录"
        onSubmit={onSubmit}
      >
        <p className="eyebrow">值班身份</p>
        <h2>店长登录</h2>
        <label>
          <span>账号</span>
          <input aria-label="账号" value={username} onChange={(event) => onUsername(event.target.value)} />
        </label>
        <label>
          <span>密码</span>
          <input
            aria-label="密码"
            type="password"
            value={password}
            onChange={(event) => onPassword(event.target.value)}
          />
        </label>
        {error ? <p className="error-text">{error}</p> : null}
        <div className="login-actions">
          <button type="button" className="secondary-button" onClick={onClose}>稍后再说</button>
          <button type="submit" className="primary-button">登录</button>
        </div>
      </form>
    </div>
  );
}
