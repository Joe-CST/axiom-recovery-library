(() => {
  'use strict';

  const form = document.getElementById('chat-form');
  const question = document.getElementById('question');
  const conversation = document.getElementById('conversation');
  const sendButton = document.getElementById('send-button');
  const aiState = document.getElementById('ai-state');
  const statusGrid = document.getElementById('status-grid');
  const history = [];
  let lastRoute = null;
  let landmarkPrompt;
  const plannerPage = document.querySelector('.nav-links a:last-child').href;

  const addMessage = (role, text, sources = [], warnings = [], route = null, places = []) => {
    const article = document.createElement('article');
    article.className = `message ${role === 'user' ? 'user-message' : 'assistant-message'}`;
    const label = document.createElement('div');
    label.className = 'message-label';
    label.textContent = role === 'user' ? 'You' : 'Local AI';
    const body = document.createElement('p');
    body.textContent = text;
    article.append(label, body);

    if (warnings.length) {
      const warning = document.createElement('div');
      warning.className = 'answer-warning';
      warning.textContent = warnings.join(' ');
      article.append(warning);
    }
    if (sources.length) {
      const details = document.createElement('details');
      const summary = document.createElement('summary');
      summary.textContent = `Sources used (${sources.length})`;
      const list = document.createElement('ol');
      sources.forEach((source) => {
        const item = document.createElement('li');
        const strong = document.createElement(source.url ? 'a' : 'strong');
        strong.textContent = `${source.id}: ${source.title}`;
        if (source.url?.startsWith('/content/')) {
          const archive = new URL(location.href);
          archive.port = '8080';
          archive.pathname = source.url;
          archive.search = '';
          archive.hash = '';
          strong.href = archive.toString();
        } else if (source.url?.startsWith('/manuals/') || source.url?.startsWith('/planner/?place=')) {
          strong.href = source.url;
        }
        const path = document.createElement('span');
        path.textContent = source.source;
        item.append(strong, path);
        list.append(item);
      });
      details.append(summary, list);
      article.append(details);
    }
    if (route) {
      const link = document.createElement('a');
      const url = new URL(plannerPage);
      url.searchParams.set('chat', '1');
      link.href = url.href;
      link.textContent = 'Open calculated route and directions';
      link.addEventListener('click', () => {
        sessionStorage.setItem('aifeow-route', JSON.stringify(route.request));
      });
      article.append(link);
    }
    for (const place of places) {
      const link = document.createElement('a');
      const url = new URL(plannerPage);
      url.searchParams.set('place', place.id);
      link.href = url.href;
      link.textContent = `Show ${place.name} · ${place.region} on the offline map`;
      article.append(link);
    }
    conversation.append(article);
    article.scrollIntoView({ behavior: 'smooth', block: 'end' });
  };

  const setBusy = (busy) => {
    conversation.setAttribute('aria-busy', String(busy));
    sendButton.disabled = busy;
    sendButton.textContent = busy ? 'Thinking locally…' : 'Ask local AI';
  };

  document.querySelectorAll('[data-prompt]').forEach((button) => {
    button.addEventListener('click', () => {
      question.value = button.dataset.prompt;
      question.focus();
    });
  });

  const landmark = new URLSearchParams(location.search).get('landmark');
  if (landmark) {
    fetch(`/api/landmarks?id=${encodeURIComponent(landmark)}`)
      .then((response) => response.json())
      .then(({ places }) => {
        if (places[0] && !question.value) {
          landmarkPrompt = `Tell me about ${places[0].name}.`;
          question.value = landmarkPrompt;
        }
      })
      .catch(() => {});
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const message = question.value.trim();
    if (!message) return;
    addMessage('user', message);
    question.value = '';
    setBusy(true);
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, history: history.slice(-6), last_route: lastRoute,
          landmark_id: message === landmarkPrompt ? landmark : undefined }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
      if (payload.route) lastRoute = payload.route.request;
      addMessage('assistant', payload.answer, payload.sources || [], payload.warnings || [], payload.route, payload.places || []);
      history.push({ role: 'user', content: message }, { role: 'assistant', content: payload.answer });
    } catch (error) {
      addMessage('assistant', `I could not answer locally: ${error.message}`);
    } finally {
      setBusy(false);
      question.focus();
    }
  });

  const metric = (value, label, state = '') => {
    const item = document.createElement('div');
    if (state) item.dataset.state = state;
    const strong = document.createElement('strong');
    const span = document.createElement('span');
    strong.textContent = value;
    span.textContent = label;
    item.append(strong, span);
    return item;
  };

  fetch('/api/status', { cache: 'no-store' })
    .then(async (response) => {
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'Status unavailable');
      aiState.textContent = payload.model_ready ? 'AI ready' : 'AI needs setup';
      aiState.dataset.ready = String(payload.model_ready);
      statusGrid.replaceChildren(
        metric(payload.model_ready ? 'Ready' : 'Needs setup', payload.model, payload.model_ready ? 'ok' : 'attention'),
        metric(String(payload.knowledge_chunks), 'Indexed knowledge passages', payload.knowledge_chunks ? 'ok' : 'attention'),
        metric(payload.router_ready ? 'Ready' : 'Needs setup', 'Offline routing', payload.router_ready ? 'ok' : 'attention'),
      );
      if (payload.landmarks?.catalog_ready) {
        statusGrid.append(metric(payload.landmarks.count?.toLocaleString() || 'Ready', 'Offline places', 'ok'));
      }
    })
    .catch(() => {
      aiState.textContent = 'Local service starting';
      statusGrid.replaceChildren(metric('Starting', 'Local service', 'attention'));
    });
})();
