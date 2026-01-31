/**
 * Ollama Voice Chat - Main application (UX improved)
 */
(function () {
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
  const WS_URL = `${protocol}//${location.host}/ws`;
  let ws = null;
  let vad = null;
  let audioPlayer = null;
  let mediaRecorder = null;
  let audioContext = null;
  let isPTT = false;
  let useServerVad = false;
  let sessionActive = false;
  let currentAssistantEl = null;
  let currentAssistantText = '';
  let reconnectAttempts = 0;
  let userStopped = false;
  const MAX_RECONNECT = 3;

  const $ = (id) => document.getElementById(id);
  const initOverlay = $('init-overlay');
  const app = $('app');
  const startBtn = $('start-btn');
  const stopBtn = $('stop-btn');
  const pttBtn = $('ptt-btn');
  const messagesEl = $('messages');
  const interimEl = $('interim');
  const thinkingEl = $('thinking');
  const statusDot = $('status-dot');
  const statusText = $('status-text');
  const pttControl = document.querySelector('.ptt-control');
  const toastContainer = $('toast-container');

  function setStatus(state, text) {
    if (statusDot) {
      statusDot.className = 'status-dot ' + state;
    }
    if (statusText) {
      statusText.textContent = text;
    }
  }

  function showToast(message, type = '') {
    const toast = document.createElement('div');
    toast.className = 'toast ' + type;
    toast.textContent = message;
    toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.style.animation = 'toastIn 0.3s ease reverse';
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  function showThinking(show) {
    thinkingEl.classList.toggle('hidden', !show);
  }

  function addMessage(role, text) {
    const div = document.createElement('div');
    div.className = `message ${role}`;
    div.setAttribute('role', 'article');
    if (role === 'assistant' && window.renderSimpleMarkdown) {
      div.innerHTML = window.renderSimpleMarkdown(text);
    } else {
      div.textContent = text;
    }
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function setInterim(text) {
    interimEl.textContent = text || '';
  }

  async function initAudioContext() {
    if (audioContext) return audioContext;
    audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const buffer = audioContext.createBuffer(1, 1, 22050);
    const source = audioContext.createBufferSource();
    source.buffer = buffer;
    source.connect(audioContext.destination);
    source.start(0);
    return audioContext;
  }

  function connectWebSocket(stream) {
    ws = new WebSocket(WS_URL);
    ws.binaryType = 'arraybuffer';
    setStatus('', '接続中...');

    ws.onopen = () => {
      reconnectAttempts = 0;
      setStatus('listening', '聞いています');
      const mode = useServerVad ? 'server_vad' : (isPTT ? 'ptt' : 'vad');
      ws.send(JSON.stringify({ type: 'audio', mode }));
      if (isPTT) {
        startPTT(stream);
      } else {
        startVAD(stream);
      }
    };

    ws.onmessage = async (ev) => {
      if (ev.data instanceof ArrayBuffer) {
        setStatus('speaking', '再生中');
        await audioPlayer.playChunk(ev.data);
        setStatus('listening', '聞いています');
      } else {
        const msg = JSON.parse(ev.data);
        switch (msg.type) {
          case 'stt_interim':
            setInterim(msg.text);
            break;
          case 'stt_final':
            setInterim('');
            if (msg.text) addMessage('user', msg.text);
            setStatus('processing', '処理中...');
            break;
            case 'llm_chunk':
              showThinking(false);
              setStatus('speaking', '応答中');
              currentAssistantText += msg.text || '';
              if (currentAssistantEl) {
                currentAssistantEl.innerHTML = window.renderSimpleMarkdown
                  ? window.renderSimpleMarkdown(currentAssistantText)
                  : currentAssistantText;
              } else {
                const div = document.createElement('div');
                div.className = 'message assistant';
                div.setAttribute('role', 'article');
                div.innerHTML = window.renderSimpleMarkdown
                  ? window.renderSimpleMarkdown(currentAssistantText)
                  : currentAssistantText;
                messagesEl.appendChild(div);
                currentAssistantEl = div;
              }
              messagesEl.scrollTop = messagesEl.scrollHeight;
              break;
            case 'tts_config':
              if (msg.sample_rate && audioPlayer) {
                audioPlayer.sampleRate = msg.sample_rate;
              }
              break;
            case 'thinking':
              showThinking(true);
              setStatus('processing', '考え中...');
              currentAssistantEl = null;
              currentAssistantText = '';
            if (window.FillerAudio && audioContext) {
              window.FillerAudio.play(audioContext);
            }
            break;
          case 'interrupt_ack':
            audioPlayer?.stop();
            setStatus('listening', '聞いています');
            break;
          case 'session_end':
            stopSession();
            break;
          case 'error':
            console.error(msg.message);
            showToast(msg.message || 'エラーが発生しました', 'error');
            setStatus('error', 'エラー');
            break;
        }
      }
    };

    ws.onclose = () => {
      sessionActive = false;
      if (!userStopped && reconnectAttempts < MAX_RECONNECT && (vad || mediaRecorder)) {
        reconnectAttempts++;
        showToast('再接続しています...', '');
        setTimeout(() => connectWebSocket(stream), 1500);
      } else {
        setStatus('', '切断');
      }
    };

    ws.onerror = () => {
      showToast('接続エラー', 'error');
    };
  }

  async function startSession() {
    userStopped = false;
    try {
      startBtn.classList.add('loading');
      startBtn.textContent = '初期化中...';
      await initAudioContext();
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      initOverlay.classList.add('hidden');
      app.classList.remove('hidden');

      audioPlayer = new AudioPlayer(22050);
      await audioPlayer.init();

      if (window.VUMeter && $('vu-meter') && audioContext) {
        const source = audioContext.createMediaStreamSource(stream);
        const analyser = audioContext.createAnalyser();
        analyser.fftSize = 256;
        source.connect(analyser);
        window._vuMeter = new window.VUMeter(analyser, $('vu-meter'));
        window._vuMeter.start();
      }

      sessionActive = true;
      connectWebSocket(stream);
      showToast('接続しました', 'success');
    } catch (err) {
      console.error('Start failed:', err);
      showToast('マイクの許可が必要です', 'error');
    } finally {
      startBtn.classList.remove('loading');
      startBtn.textContent = 'スタート';
    }
  }

  async function startVAD(stream) {
    try {
      vad = await window.VADBridge.createVAD(
        async (bytes) => {
          if (ws?.readyState === WebSocket.OPEN && sessionActive) {
            ws.send(bytes);
          }
        },
        () => {
          if (ws?.readyState === WebSocket.OPEN && sessionActive) {
            ws.send(JSON.stringify({ type: 'interrupt' }));
          }
        }
      );
      vad.start();
    } catch (err) {
      console.warn('Web VAD failed, fallback to PTT with server VAD:', err);
      isPTT = true;
      useServerVad = true;
      pttControl?.classList.remove('hidden');
      const pttRadio = document.querySelector('input[value="ptt"]');
      if (pttRadio) pttRadio.checked = true;
      if (ws?.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'audio', mode: 'server_vad' }));
      }
      startPTT(stream);
    }
  }

  function startPTT(stream) {
    pttControl?.classList.remove('hidden');
    const chunks = [];

    const startRecord = (e) => {
      e.preventDefault();
      chunks.length = 0;
      pttBtn.classList.add('recording');
      mediaRecorder = new MediaRecorder(stream);
      mediaRecorder.ondataavailable = (ev) => {
        if (ev.data.size) chunks.push(ev.data);
      };
      mediaRecorder.start(100);
    };

    const stopRecord = (e) => {
      e.preventDefault();
      pttBtn.classList.remove('recording');
      if (mediaRecorder?.state === 'recording') {
        mediaRecorder.stop();
        mediaRecorder.onstop = async () => {
          const blob = new Blob(chunks, { type: 'audio/webm' });
          const buf = await blob.arrayBuffer();
          const resampled = await resampleTo16k(buf);
          if (ws?.readyState === WebSocket.OPEN && resampled) {
            ws.send(resampled);
          }
        };
      }
    };

    pttBtn.onmousedown = pttBtn.ontouchstart = startRecord;
    pttBtn.onmouseup = pttBtn.ontouchend = stopRecord;
    pttBtn.onmouseleave = (e) => {
      if (mediaRecorder?.state === 'recording') stopRecord(e);
    };
  }

  async function resampleTo16k(webmBuffer) {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const decoded = await ctx.decodeAudioData(webmBuffer.slice(0));
    const channel = decoded.getChannelData(0);
    const sourceRate = decoded.sampleRate;
    const targetRate = 16000;
    const ratio = sourceRate / targetRate;
    const newLen = Math.floor(channel.length / ratio);
    const resampled = new Float32Array(newLen);
    for (let i = 0; i < newLen; i++) {
      const idx = i * ratio;
      const i0 = Math.floor(idx);
      const i1 = Math.min(i0 + 1, channel.length - 1);
      resampled[i] = channel[i0] * (1 - (idx - i0)) + channel[i1] * (idx - i0);
    }
    const int16 = new Int16Array(newLen);
    for (let i = 0; i < newLen; i++) {
      const s = Math.max(-1, Math.min(1, resampled[i]));
      int16[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
    }
    return new Uint8Array(int16.buffer);
  }

  function stopSession() {
    userStopped = true;
    sessionActive = false;
    reconnectAttempts = MAX_RECONNECT;
    vad?.pause?.();
    vad?.destroy?.();
    vad = null;
    mediaRecorder = null;
    window._vuMeter?.stop();
    window._vuMeter = null;
    audioPlayer?.stop();
    if (ws?.readyState === WebSocket.OPEN) ws.close();
    ws = null;
    app.classList.add('hidden');
    initOverlay.classList.remove('hidden');
    showToast('会話を終了しました');
  }

  startBtn.onclick = () => startSession();
  stopBtn.onclick = () => stopSession();

  document.querySelectorAll('input[name="mode"]').forEach((radio) => {
    radio.onchange = () => {
      isPTT = radio.value === 'ptt';
      if (sessionActive && ws?.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'audio', mode: useServerVad ? 'server_vad' : (isPTT ? 'ptt' : 'vad') }));
      }
    };
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if ($('settings-panel')?.classList.contains('hidden')) {
        stopSession();
      } else {
        $('settings-panel').classList.add('hidden');
      }
    }
    if (e.key === ' ' && isPTT && sessionActive && !e.target.matches('input, button')) {
      e.preventDefault();
      if (pttBtn) pttBtn.dispatchEvent(new MouseEvent('mousedown'));
    }
  });
  document.addEventListener('keyup', (e) => {
    if (e.key === ' ' && isPTT && sessionActive && !e.target.matches('input, button')) {
      e.preventDefault();
      if (pttBtn) pttBtn.dispatchEvent(new MouseEvent('mouseup'));
    }
  });

  $('settings-btn')?.addEventListener('click', async () => {
    const panel = $('settings-panel');
    const content = $('settings-content');
    panel.classList.remove('hidden');
    $('settings-btn')?.setAttribute('aria-expanded', 'true');
    try {
      const r = await fetch('/api/settings');
      const s = await r.json();
      content.innerHTML = `
        <p><strong>終了ワード:</strong> ${(s.end_phrases || []).join(', ')}</p>
        <p><strong>無音検知時間:</strong> ${s.silence_duration_ms || 1000}ms</p>
        <p><strong>最大音声長:</strong> ${s.max_audio_bytes || 960000} バイト</p>
        <p><a href="/profiler.html" target="_blank">プロファイリング画面を開く</a></p>
      `;
    } catch (_) {
      content.innerHTML = '<p>設定の取得に失敗しました</p>';
    }
    $('settings-close')?.focus();
  });
  $('settings-close')?.addEventListener('click', () => {
    $('settings-panel')?.classList.add('hidden');
    $('settings-btn')?.setAttribute('aria-expanded', 'false');
  });

  $('theme-btn')?.addEventListener('click', () => {
    document.body.classList.toggle('theme-light');
    const isLight = document.body.classList.contains('theme-light');
    $('theme-btn').textContent = isLight ? '☀' : '🌙';
    $('theme-btn').setAttribute('aria-label', isLight ? 'ダークモードへ' : 'ライトモードへ');
    try {
      localStorage.setItem('theme', isLight ? 'light' : 'dark');
    } catch (_) {}
  });
  try {
    if (localStorage.getItem('theme') === 'light') {
      document.body.classList.add('theme-light');
      $('theme-btn').textContent = '☀';
      $('theme-btn')?.setAttribute('aria-label', 'ダークモードへ');
    }
  } catch (_) {}
})();
