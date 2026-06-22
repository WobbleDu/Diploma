import React from 'react';

export default function ChatInterface({ messages }) {
  return (
    <div className="chatWindow">
      {messages.length === 0 ? (
        <p className="emptyText">
          Диалог пуст. Отправьте первое сообщение...
        </p>
      ) : (
        messages.map((msg) => (
          <div 
            key={msg.id} 
            className={`message ${msg.sender_type}`}
          >
            <div className="senderLabel">
              {msg.sender_type === 'client' && 'Вы'}
              {msg.sender_type === 'bot' && 'ИИ-Ассистент'}
              {msg.sender_type === 'operator' && 'Оператор Банка'}
            </div>
            <p className="msgText">{msg.text}</p>
            <span className="time">
              {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </span>
          </div>
        ))
      )}
    </div>
  );
}