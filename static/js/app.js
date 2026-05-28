/**
 * Web AI Assistant — Frontend JS
 * Gère : envoi de messages, streaming SSE, rendu markdown simplifié,
 *         affichage des sources, état de l'UI.
 */

// ── État global ──────────────────────────────────────────────────────────────
const state = {
  history: [],      // [{role, content}]
  streaming: false,
};

// ── DOM refs ─────────────────────────────────────────────────────────────────
const input        = document.getElementById('userInput');
const sendBtn      = document.getElementById('sendBtn');
const msgList      = document.getElementById('messagesList');
const welcome      = document.getElementById('welcomeScreen');
const sourcesPanel = document.getElementById('sourcesPanel');
const sourcesList  = document.getElementById('sourcesList');
const statusDot    = document.getElementById('statusDot');
const statusText   = document.getElementById('statusText');
const toggle       = document.getElementById('webSearchToggle');

// ── Markdown simplifié ───────────────────────────────────────────────────────
function renderMarkdown(text) {
  let html = text
    // Échappement HTML de base
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    // Blocs de code
    .replace(/```(\w*)\n?([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
    // Code inline
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    // Titres
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/^## (.+)$/gm, '<h2>$1</h2>')
    .replace(/^# (.+)$/gm, '<h1>$1</h1>')
    // Gras / italique
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    // Liens
    .replace(/\[(.+?)\]\((.+?)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    // Listes
    .replace(/^[-*] (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>')
    // Blockquote
    .replace(/^> (.+)$/gm, '<blockquote>$1</blockquote>')
    // Paragraphes (double saut de ligne)
    .replace(/\n\n/g, '</p><p>')
    // Sauts de ligne simples
    .replace(/\n/g, '<br/>');

  return `<p>${html}</p>`;
}

// ── Helpers UI ───────────────────────────────────────────────────────────────
function setStatus(label, type = 'idle') {
  statusText.textContent = label;
  statusDot.className = 'status-dot' + (type !== 'idle' ? ` ${type}` : '');
}

function showWelcome(show) {
  welcome.style.display = show ? 'flex' : 'none';
}

function scrollBottom() {
  const c = document.getElementById('messagesContainer');
  c.scrollTop = c.scrollHeight;
}

function addMessage(role, content = '') {
  showWelcome(false);
  const msg = document.createElement('div');
  msg.className = `message ${role}`;

  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = role === 'user' ? 'U' : '◈';

  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  if (role === 'assistant') {
    bubble.innerHTML = renderMarkdown(content);
  } else {
    bubble.textContent = content;
  }

  msg.appendChild(avatar);
  msg.appendChild(bubble);
  msgList.appendChild(msg);
  scrollBottom();
  return bubble; // retourné pour le streaming
}

function addStatusMsg(text) {
  const el = document.createElement('div');
  el.className = 'status-msg';
  el.innerHTML = `<div class="status-spinner"></div><span>${text}</span>`;
  el.id = 'currentStatus';
  // Remplace le précédent s'il existe
  const prev = document.getElementById('currentStatus');
  if (prev) prev.remove();
  msgList.appendChild(el);
  scrollBottom();
  return el;
}

function removeStatusMsg() {
  const el = document.getElementById('currentStatus');
  if (el) el.remove();
}

function showSources(sources) {
  sourcesList.innerHTML = '';
  sources.forEach(s => {
    const a = document.createElement('a');
    a.className = 'source-item';
    a.href = s.url;
    a.target = '_blank';
    a.rel = 'noopener';
    a.innerHTML = `
      <span class="source-title">${s.title || 'Source'}</span>
      <span class="source-url">${s.url}</span>
    `;
    sourcesList.appendChild(a);
  });
  sourcesPanel.style.display = 'block';
}

function closeSources() {
  sourcesPanel.style.display = 'none';
}

// ── Envoi de message ─────────────────────────────────────────────────────────
async function sendMessage() {
  const text = input.value.trim();
  if (!text || state.streaming) return;

  // Ajoute message user
  addMessage('user', text);
  state.history.push({ role: 'user', content: text });

  input.value = '';
  input.style.height = 'auto';
  sendBtn.disabled = true;
  state.streaming = true;
  setStatus('Traitement…', 'searching');

  // Prépare le bubble assistant (vide pour le streaming)
  let assistantBubble = null;
  let fullText = '';

  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text,
        history: state.history.slice(0, -1), // sans le dernier message user
        use_web_search: toggle.checked,
      }),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop(); // ligne incomplète

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        try {
          const data = JSON.parse(line.slice(6));

          if (data.type === 'status') {
            addStatusMsg(data.text);
            setStatus(data.text.replace(/[🔍📄🤖ℹ️]/gu, '').trim(), 'searching');
          }

          if (data.type === 'sources') {
            showSources(data.sources);
          }

          if (data.type === 'token') {
            removeStatusMsg();
            if (!assistantBubble) {
              assistantBubble = addMessage('assistant', '');
            }
            fullText += data.text;
            assistantBubble.innerHTML = renderMarkdown(fullText);
            scrollBottom();
          }

          if (data.type === 'done') {
            fullText = data.full_response;
            if (assistantBubble) {
              assistantBubble.innerHTML = renderMarkdown(fullText);
            }
            state.history.push({ role: 'assistant', content: fullText });
            setStatus('Prêt', 'idle');
          }

        } catch (_) { /* ignore JSON parse errors */ }
      }
    }

  } catch (err) {
    removeStatusMsg();
    addMessage('assistant', `⚠️ Erreur : ${err.message}. Vérifiez votre configuration ANTHROPIC_API_KEY.`);
    setStatus('Erreur', 'error');
    console.error(err);
  } finally {
    state.streaming = false;
    sendBtn.disabled = false;
    input.focus();
  }
}

// ── Événements ───────────────────────────────────────────────────────────────
function handleKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 200) + 'px';
}

function newChat() {
  state.history = [];
  msgList.innerHTML = '';
  sourcesPanel.style.display = 'none';
  showWelcome(true);
  setStatus('Prêt', 'idle');
  input.focus();
}

function sendSuggestion(btn) {
  input.value = btn.textContent;
  sendMessage();
}

// ── Init ─────────────────────────────────────────────────────────────────────
(async () => {
  try {
    const res = await fetch('/health');
    const data = await res.json();
    if (!data.api_key_set) {
      setStatus('Clé API manquante !', 'error');
    }
  } catch (_) {
    setStatus('Serveur indisponible', 'error');
  }
  input.focus();
})();
