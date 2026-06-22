"use client";

import { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import ChatInterface from '../../../components/ChatInterface';

const API_BASE = 'http://26.229.121.238:8000/api/v1';

export default function ChatPage() {
  const params = useParams();
  const sessionId = params.id; 

  const [messages, setMessages] = useState([]);
  const [sessionStatus, setSessionStatus] = useState('bot_active');
  const [clientInput, setClientInput] = useState('');
  const [operatorInput, setOperatorInput] = useState('');
  const [aiHint, setAiHint] = useState('');
  const [theme, setTheme] = useState('dark');
  
  // НОВОЕ СОСТОЯНИЕ: Открыта ли панель оператора справа
  const [isOperatorOpen, setIsOperatorOpen] = useState(false);

  const [isClientSending, setIsClientSending] = useState(false);
  const [isOperatorSending, setIsOperatorSending] = useState(false);

  const toggleTheme = () => {
    const newTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
    document.documentElement.setAttribute('data-theme', newTheme);
  };

  const fetchChatData = async () => {
    if (!sessionId) return;
    try {
      const resMsg = await fetch(`${API_BASE}/chat/session/${sessionId}/messages`);
      if (resMsg.ok) {
        const data = await resMsg.json();
        setMessages(data);
      }
    } catch (err) {
      console.error("Ошибка синхронизации:", err);
    }
  };

  useEffect(() => {
    fetchChatData();
    const interval = setInterval(fetchChatData, 3000);
    return () => clearInterval(interval);
  }, [sessionId]);

  const handleClientSend = async (e) => {
    e.preventDefault();
    if (!clientInput.trim() || isClientSending) return;

    setIsClientSending(true);
    try {
      const res = await fetch(`${API_BASE}/chat/session/${sessionId}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: clientInput, sender_type: 'client' })
      });
      if (res.ok) {
        setClientInput('');
        await fetchChatData();
      }
    } catch (err) {
      alert("Ошибка отправки клиента");
    } finally {
      setIsClientSending(false);
    }
  };

  const toggleStatus = async (newStatus) => {
    try {
      const res = await fetch(`${API_BASE}/chat/session/${sessionId}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus })
      });
      if (res.ok) {
        setSessionStatus(newStatus);
        if (newStatus !== 'operator_active') setAiHint('');
      }
    } catch (err) {
      alert("Ошибка смены статуса");
    }
  };

  const getOperatorHint = async () => {
    try {
      const res = await fetch(`${API_BASE}/operator/session/${sessionId}/hint`);
      if (res.ok) {
        const data = await res.json();
        setAiHint(data.suggested_hint);
      }
    } catch (err) {
      console.error("Не удалось получить подсказку");
    }
  };

  const handleOperatorSend = async (e) => {
    e.preventDefault();
    if (!operatorInput.trim() || isOperatorSending) return;

    setIsOperatorSending(true);
    try {
      const res = await fetch(`${API_BASE}/chat/session/${sessionId}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: operatorInput, sender_type: 'operator' })
      });
      if (res.ok) {
        setOperatorInput('');
        setAiHint('');
        await fetchChatData();
      }
    } catch (err) {
      alert("Ошибка отправки оператора");
    } finally {
      setIsOperatorSending(false);
    }
  };

  return (
    <div className="container">
      {/* ЦЕНТРАЛЬНАЯ ОБЛАСТЬ: ЧАТ КЛИЕНТА (Занимает 40% по центру экрана) */}
      <div className="workspace">
        <div className="panelHeader">
          <div>
            <h3 style={{ margin: 0 }}>🏛️ Сигма-Банк</h3>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>ID: {sessionId?.slice(0, 8)}...</span>
          </div>
          
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <button onClick={toggleTheme} className="btnTheme" style={{ padding: '6px 10px', fontSize: '12px' }}>
              {theme === 'dark' ? '☀️' : '🌙'}
            </button>
            <span className={`badge ${sessionStatus}`}>{sessionStatus}</span>
            
            {/* КНОПКА ОТКРЫТИЯ ПАНЕЛИ ОПЕРАТОРА */}
            <button onClick={() => setIsOperatorOpen(true)} className="btnOperatorToggle">
              👨‍💼 Оператор
            </button>
          </div>
        </div>
        
        <ChatInterface messages={messages} />

        <form onSubmit={handleClientSend} className="inputArea">
          <input 
            className="input"
            value={clientInput}
            onChange={(e) => setClientInput(e.target.value)}
            placeholder="Введите ваш вопрос в чат банка..."
            disabled={isClientSending}
          />
          <button 
            type="submit" 
            className="btn" 
            disabled={isClientSending || !clientInput.trim()}
            style={{ opacity: (isClientSending || !clientInput.trim()) ? 0.6 : 1 }}
          >
            {isClientSending ? '...' : 'Отправить'}
          </button>
        </form>
        
        {sessionStatus === 'bot_active' && (
          <button onClick={() => toggleStatus('operator_active')} className="btn btnDanger mt10">
            🙋‍♂️ Перевести диалог на оператора
          </button>
        )}
      </div>

      {/* КНОПКА ЗАКРЫТИЯ/ЗАТЕМНЕНИЯ ФОНА (Клик по пустой области закроет панель) */}
      {isOperatorOpen && (
        <div 
          onClick={() => setIsOperatorOpen(false)} 
          style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', backgroundColor: 'rgba(0,0,0,0.4)', zindex: 90 }}
        />
      )}

      {/* ПРАВАЯ ПАНЕЛЬ: ВЫЕЗЖАЕТ ПРИ ТРИГГЕРЕ КЛАССА .open */}
      <div className={`sidebar ${isOperatorOpen ? 'open' : ''}`}>
        <div className="panelHeader">
          <h3 style={{ margin: 0 }}>👨‍💼 АРМ Оператора</h3>
          <button 
            onClick={() => setIsOperatorOpen(false)} 
            className="btnTheme" 
            style={{ padding: '4px 10px', backgroundColor: 'transparent', fontSize: '16px' }}
          >
            ✕
          </button>
        </div>
        <p className="infoText" style={{ marginTop: '-10px' }}>Мониторинг ИИ-суфлёра</p>
        <hr style={{ borderColor: 'var(--border-color)', margin: '15px 0' }} />
        
        <div className="controls">
          {sessionStatus === 'operator_active' ? (
            <>
              <button onClick={getOperatorHint} className="btn btnSuccess w100">
                ✨ Сгенерировать ИИ-подсказку
              </button>
              
              {aiHint && (
                <div className="hintCard">
                  <strong>💡 Предложенный ответ:</strong>
                  <p className="hintText">{aiHint}</p>
                  <button onClick={() => setOperatorInput(aiHint)} className="btn btnSmall">
                    Скопировать в поле ввода
                  </button>
                </div>
              )}

              <form onSubmit={handleOperatorSend} className="inputArea mt10">
                <textarea 
                  className="textarea"
                  value={operatorInput}
                  onChange={(e) => setOperatorInput(e.target.value)}
                  placeholder="Напишите ответ клиенту..."
                  disabled={isOperatorSending}
                />
                <button 
                  type="submit" 
                  className="btn btnSuccess"
                  disabled={isOperatorSending || !operatorInput.trim()}
                  style={{ opacity: (isOperatorSending || !operatorInput.trim()) ? 0.6 : 1 }}
                >
                  {isOperatorSending ? '...' : 'Отправить'}
                </button>
              </form>

              <button onClick={() => toggleStatus('closed')} className="btn btnDanger mt10 w100">
                🔒 Закрыть обращение
              </button>
            </>
          ) : (
            <p className="waitingText">Сейчас диалог ведёт ИИ-бот. Ожидайте переключения сессии...</p>
          )}

          {sessionStatus === 'closed' && (
            <div style={{ textAlign: 'center', marginTop: '20px' }}>
              <p style={{ color: '#ef4444', marginBottom: '10px' }}>Диалог завершен.</p>
              <button onClick={() => toggleStatus('bot_active')} className="btn w100">
                🔄 Вернуть бота
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}