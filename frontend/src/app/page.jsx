"use client";

import { useState } from 'react';
import { useRouter } from 'next/navigation';

export default function AuthPage() {
  const [isRegistering, setIsRegistering] = useState(false); // Переключатель Вход / Регистрация
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [theme, setTheme] = useState('dark');
  const router = useRouter();

  const toggleTheme = () => {
    const newTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
    document.documentElement.setAttribute('data-theme', newTheme);
  };

  // Хэндлер отправки формы (и для Входа, и для Регистрации)
  const handleSubmit = async (e) => {
  e.preventDefault();
  if (!email.trim() || !password.trim()) return;

  setLoading(false);
  setIsRegistering(true); // Заглушка загрузки

  try {
    if (isRegistering) {
      // 1. РЕГИСТРАЦИЯ: Оставляем отправку JSON
      const res = await fetch('http://26.229.121.238:8000/api/v1/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          email: email.trim(), 
          password: password.trim()
        })
      });

      if (res.ok) {
        alert("🎉 Регистрация успешна! Теперь вы можете войти.");
        setIsRegistering(false);
        setPassword('');
      } else {
        const data = await res.json();
        alert(`Ошибка регистрации: ${data.detail || 'Неизвестная ошибка'}`);
      }

    } else {
      // 2. ВХОД (ЛОГИН): Переводим в формат URL-Encoded под требования OAuth2
      const formData = new URLSearchParams();
      formData.append('username', email.trim()); // Передаем email в поле username
      formData.append('password', password.trim());

      const res = await fetch('http://26.229.121.238:8000/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, // Мега-важно!
        body: formData.toString()
      });

      const data = await res.json();

      if (res.ok) {
        // Сохраняем полученный JWT токен для авторизованных запросов
        localStorage.setItem('token', data.access_token);
        
        // Перенаправляем в чат по динамическому ID сессии, который прислал бэкенд
        router.push(`/chat/${data.active_session_id}`);
      } else {
        alert(`Ошибка входа: ${data.detail || 'Неверный логин или пароль'}`);
      }
    }
  } catch (err) {
    console.error(err);
    alert("Не удалось связаться с сервером бэкенда");
  } finally {
    setLoading(false);
  }
};

  return (
    <div className="container" style={{ justifyContent: 'center', alignItems: 'center', flexDirection: 'column' }}>
      
      {/* Кнопка смены темы */}
      <button onClick={toggleTheme} className="btnTheme" style={{ position: 'absolute', top: '20px', right: '40px' }}>
        {theme === 'dark' ? '☀️ Светлая' : '🌙 Темная'}
      </button>

      <div className="hintCard" style={{ width: '400px', borderStyle: 'solid', borderColor: 'var(--border-color)', padding: '30px' }}>
        <h2 style={{ textAlign: 'center', marginBottom: '5px' }}>🏛️ Сигма-Банк</h2>
        <p className="infoText" style={{ marginBottom: '20px', textAlign: 'center' }}>
          {isRegistering ? 'Регистрация нового аккаунта клиента' : 'Вход в личный кабинет поддержки'}
        </p>
        
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'block', marginBottom: '5px' }}>Email адрес</label>
            <input 
              className="input"
              type="email"
              placeholder="name@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={loading}
              required
              style={{ width: '100%', boxSizing: 'border-box' }}
            />
          </div>

          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'block', marginBottom: '5px' }}>Пароль</label>
            <input 
              className="input"
              type="password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={loading}
              required
              style={{ width: '100%', boxSizing: 'border-box' }}
            />
          </div>

          <button type="submit" className="btn btnSuccess" style={{ padding: '14px', fontSize: '14px', marginTop: '10px' }} disabled={loading}>
            {loading ? 'Обработка...' : isRegistering ? '👤 Зарегистрироваться' : '🚀 Войти в систему'}
          </button>
        </form>

        <div style={{ textAlign: 'center', marginTop: '20px', fontSize: '13px' }}>
          <span style={{ color: 'var(--text-muted)' }}>
            {isRegistering ? 'Уже есть аккаунт? ' : 'Впервые у нас? '}
          </span>
          <button 
            onClick={() => { setIsRegistering(!isRegistering); setPassword(''); }}
            style={{ background: 'none', border: 'none', color: '#2563eb', cursor: 'pointer', fontWeight: '600', padding: 0 }}
          >
            {isRegistering ? 'Войти' : 'Создать аккаунт'}
          </button>
        </div>

      </div>
    </div>
  );
}