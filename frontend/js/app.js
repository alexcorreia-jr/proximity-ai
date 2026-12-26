const $ = id => document.getElementById(id);
const video = $("video"), overlay = $("overlay"), ctx = overlay.getContext("2d");
const grab = document.createElement("canvas");
const FIELDS = ["red_m", "yellow_m", "confidence", "speed_threshold", "focal_ratio"];
const COLORS = { green: "#3ecf8e", yellow: "#f5b942", red: "#ff5d6c", unknown: "#4ea8ff" };
const LEVELS = { green: "Distância segura", yellow: "Aproximação", red: "Muito próximo", unknown: "Sem estimativa" };
const MOTION = { approaching: "aproximando", receding: "afastando", still: "parado", unknown: "analisando" };
let stream, ws, audio, last, running = false, lastBeep = 0;

async function api(path, method = "GET", body) {
  const r = await fetch("/api/" + path, { method, body: body && JSON.stringify(body),
    headers: { "Content-Type": "application/json", "X-Admin-Token": $("token").value } });
  if (!r.ok) throw new Error(r.status === 401 ? "Informe o token nos ajustes." : "Verifique os valores informados.");
  return r.json();
}
const say = t => $("status").textContent = t;
const items = (id, texts) => $(id).replaceChildren(...texts.map(t => Object.assign(document.createElement("li"), { textContent: t })));

async function start() {
  if (!navigator.mediaDevices) return say("A câmera exige HTTPS ou localhost.");
  running = true; $("toggle").textContent = "Encerrar monitoramento";
  audio ??= new AudioContext();
  try {
    const id = $("camera").value;
    stream = await navigator.mediaDevices.getUserMedia({ video: id ? { deviceId: { exact: id } } : { facingMode: "environment" } });
    if (!running) return release();
    video.srcObject = stream; await video.play();
    const cams = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === "videoinput");
    $("camera").replaceChildren(...cams.map((c, i) => new Option(c.label || `Câmera ${i + 1}`, c.deviceId)));
    $("camera").value = stream.getVideoTracks()[0].getSettings().deviceId;
    await api("monitoring/start", "POST");
    ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/detect`);
    ws.onopen = () => { if ($("token").value) ws.send($("token").value); say("Monitorando"); send(); };
    ws.onmessage = e => { const d = JSON.parse(e.data); d.error ? say(d.error) : render(d); setTimeout(send, 80); };
    ws.onclose = () => { if (running) stop("Conexão encerrada pelo servidor."); };
  } catch (e) {
    const msg = { NotAllowedError: "Permissão da câmera negada.", NotFoundError: "Nenhuma câmera encontrada.",
      NotReadableError: "A câmera está em uso por outro aplicativo." };
    stop(msg[e.name] || e.message);
  }
}
function send() {
  if (!running || ws?.readyState !== 1 || !video.videoWidth) return running && setTimeout(send, 200);
  const k = Math.min(1, 640 / Math.max(video.videoWidth, video.videoHeight));
  grab.width = video.videoWidth * k; grab.height = video.videoHeight * k;
  grab.getContext("2d").drawImage(video, 0, 0, grab.width, grab.height);
  grab.toBlob(b => { if (running && ws.readyState === 1) ws.send(b); }, "image/jpeg", 0.7);
}
function release() { stream?.getTracks().forEach(t => t.stop()); video.srcObject = null; }
function stop(message = "Câmera desligada") {
  running = false; ws?.close(); release(); last = null;
  api("monitoring/stop", "POST").catch(() => {});
  ctx.clearRect(0, 0, overlay.width, overlay.height); items("objects", []);
  $("level").dataset.level = "off"; $("levelText").textContent = "Sem leitura";
  $("count").textContent = "0 objetos"; $("toggle").textContent = "Iniciar monitoramento"; say(message);
}
function describe(o) {
  const dist = o.distance_m == null ? "distância indisponível" : `~${o.distance_m} m${o.truncated ? " (corte na borda)" : ""}`;
  return `${o.label}${o.id == null ? "" : " #" + o.id}: ${dist}, ${MOTION[o.motion]}`;
}
function beep(level) {
  const now = Date.now(), gap = level === "red" ? 500 : 1500;
  if (!$("sound").checked || !["red", "yellow"].includes(level) || now - lastBeep < gap) return;
  lastBeep = now;
  const o = audio.createOscillator(), g = audio.createGain();
  o.frequency.value = level === "red" ? 880 : 520; g.gain.value = 0.1;
  o.connect(g).connect(audio.destination); o.start(); o.stop(audio.currentTime + 0.18);
}
function render(d) {
  if (!running) return;
  last = d; overlay.width = d.width; overlay.height = d.height;
  ctx.lineWidth = 3; ctx.font = "16px system-ui";
  for (const o of d.detections) {
    const [x1, y1, x2, y2] = o.box;
    ctx.strokeStyle = ctx.fillStyle = COLORS[o.level];
    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
    ctx.fillText(`${o.label} ${Math.round(o.confidence * 100)}% ${o.distance_m == null ? "" : "~" + o.distance_m + " m"}`, x1 + 4, Math.max(16, y1 - 6));
  }
  const top = ["red", "yellow", "green", "unknown"].find(l => d.detections.some(o => o.level === l));
  $("level").dataset.level = top || "off"; $("levelText").textContent = LEVELS[top] || "Área livre";
  $("count").textContent = `${d.detections.length} objeto(s)`;
  items("objects", d.detections.map(describe));
  items("events", d.events.map(e => `${new Date(e.time * 1000).toLocaleTimeString()} ${e.label} a ~${e.distance_m} m: ${LEVELS[e.level]}`));
  beep(top);
}
async function save() {
  try {
    await api("settings", "PUT", Object.fromEntries(FIELDS.map(f => [f, Number($(f).value)])));
    say("Ajustes salvos");
  } catch (e) { say(e.message); }
}
$("toggle").onclick = () => running ? stop() : start();
$("camera").onchange = () => { if (running) { stop(); start(); } };
$("save").onclick = save;
$("calibrate").onclick = () => {
  const p = last?.detections.find(o => o.label === "person" && !o.truncated);
  if (!p) return say("Deixe uma pessoa de corpo inteiro visível.");
  $("focal_ratio").value = ((p.box[3] - p.box[1]) * $("known").value / ($("height").value * Math.max(last.width, last.height))).toFixed(3);
  save();
};
api("settings").then(s => FIELDS.forEach(f => $(f).value = s[f]));
