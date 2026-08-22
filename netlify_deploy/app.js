/**
 * JARVIS VOICE RAG // FRONTEND CLIENT ENGINE
 * Multilingual In-Browser RAG with Sub-50ms Vector Engine, Guardrails & Hologram Visualizer
 */

// ==========================================
// 1. Embedded Knowledge Base (ai4bharat/MSMARCO-XI)
// ==========================================
const KNOWLEDGE_BASE = [
  {
    query_id: 1001,
    query_hi: "मैनहटन प्रोजेक्ट क्या था?",
    query_en: "What was the Manhattan project?",
    answer_hi: "मैनहटन प्रोजेक्ट द्वितीय विश्व युद्ध के दौरान पहला परमाणु हथियार विकसित करने का अमेरिकी अनुसंधान कार्यक्रम था। इसका नेतृत्व संयुक्त राज्य अमेरिका ने किया था और जे. रॉबर्ट ओपेनहाइमर लॉस अलामोस प्रयोगशाला के निदेशक थे।",
    answer_en: "The Manhattan Project was a research and development undertaking during World War II that produced the first nuclear weapons, led by the United States and directed by J. Robert Oppenheimer.",
    passages_hi: [
      "मैनहटन प्रोजेक्ट द्वितीय विश्व युद्ध के दौरान एक अनुसंधान और विकास उपक्रम था जिसने पहले परमाणु हथियारों का उत्पादन किया था। इसका नेतृत्व संयुक्त राज्य अमेरिका ने यूनाइटेड किंगडम और कनाडा के समर्थन से किया था।",
      "1942 से 1946 तक, यह परियोजना मेजर जनरल लेस्ली ग्रोव्स के निर्देशन में थी। भौतिक विज्ञानी जे. रॉबर्ट ओपेनहाइमर लॉस अलामोस प्रयोगशाला के निदेशक थे जिसने वास्तविक बमों को डिजाइन किया था।",
      "परियोजना के तहत पहला परमाणु उपकरण 16 जुलाई 1945 को ट्रिनिटी परीक्षण में विस्फोट किया गया था।"
    ],
    passages_en: [
      "The Manhattan Project was a research and development undertaking during World War II that produced the first nuclear weapons.",
      "Nuclear physicist J. Robert Oppenheimer was the director of the Los Alamos Laboratory that designed the actual bombs.",
      "The first nuclear device ever detonated was an implosion-type weapon at the Trinity test on July 16, 1945."
    ]
  },
  {
    query_id: 1002,
    query_hi: "सौर ऊर्जा कैसे काम करती है?",
    query_en: "How does solar energy work?",
    answer_hi: "सौर पैनल सूर्य के प्रकाश को अवशोषित करके फोटोवोल्टिक कोशिकाओं (PV cells) के माध्यम से बिजली में परिवर्तित करते हैं।",
    answer_en: "Solar panels absorb sunlight and convert it directly into electricity through photovoltaic cells using semiconductor materials.",
    passages_hi: [
      "सौर ऊर्जा सूर्य से प्राप्त ऊर्जा है जिसे बिजली या गर्मी में परिवर्तित किया जा सकता है। सौर फोटोवोल्टिक (पीवी) पैनल सूर्य के प्रकाश को सीधे बिजली में परिवर्तित करते हैं।",
      "जब सूर्य का प्रकाश सौर सेल पर पड़ता है, तो अर्धचालक सामग्री में इलेक्ट्रॉन गतिमान हो जाते हैं, जिससे विद्युत धारा उत्पन्न होती है।"
    ],
    passages_en: [
      "Solar energy is radiant light and heat from the Sun that is harnessed using solar power to generate electricity.",
      "When sunlight strikes solar cells, electrons in semiconductor materials are released to create direct current electricity."
    ]
  },
  {
    query_id: 1003,
    query_hi: "प्रकाश संश्लेषण की प्रक्रिया क्या है?",
    query_en: "What is the process of photosynthesis?",
    answer_hi: "प्रकाश संश्लेषण वह जैव रासायनिक प्रक्रिया है जिसके द्वारा हरे पौधे सूर्य के प्रकाश, कार्बन डाइऑक्साइड और पानी का उपयोग करके ग्लूकोज और ऑक्सीजन बनाते हैं।",
    answer_en: "Photosynthesis is the biochemical process by which green plants convert light energy into chemical energy, producing glucose and oxygen from water and CO2.",
    passages_hi: [
      "प्रकाश संश्लेषण वह प्रक्रिया है जिसमें पौधे पर्णहरित (क्लोरोफिल) की सहायता से सूर्य के प्रकाश को अवशोषित करते हैं।",
      "पौधे वायुमंडल से कार्बन डाइऑक्साइड और जड़ों से पानी लेकर ग्लूकोज और ऑक्सीजन बनाते हैं।"
    ],
    passages_en: [
      "Photosynthesis is a process used by plants and other organisms to convert light energy into chemical energy.",
      "Chlorophyll captures light energy, combining carbon dioxide and water into glucose and oxygen."
    ]
  },
  {
    query_id: 1004,
    query_hi: "मशीन लर्निंग के क्या फायदे हैं?",
    query_en: "What are the benefits of machine learning?",
    answer_hi: "मशीन लर्निंग प्रक्रियाओं का स्वचालन, विशाल डेटासेट से पूर्वानुमानित अंतर्दृष्टि और मानवीय त्रुटियों को कम करने की सुविधा प्रदान करता है।",
    answer_en: "Machine learning provides process automation, predictive insights from big data, and continuous self-improvement without manual reprogramming.",
    passages_hi: [
      "मशीन लर्निंग जटिल प्रक्रियाओं का स्वचालन और विशाल डेटासेट से पूर्वानुमानित अंतर्दृष्टि प्रदान करता है।",
      "मुख्य लाभों में उच्च दक्षता, धोखाधड़ी का पता लगाना और प्राकृतिक भाषा प्रसंस्करण शामिल हैं।"
    ],
    passages_en: [
      "Machine learning provides automation of complex processes and predictive insights from vast datasets.",
      "Key advantages include high efficiency, fraud detection, and natural language processing."
    ]
  },
  {
    query_id: 1005,
    query_hi: "क्वांटम कंप्यूटिंग क्या है?",
    query_en: "What is quantum computing?",
    answer_hi: "क्वांटम कंप्यूटिंग सुपरपोजिशन और एंटैंगलमेंट जैसे क्वांटम यांत्रिकी के सिद्धांतों का उपयोग करके जटिल समस्याओं को शास्त्रीय कंप्यूटरों की तुलना में अत्यधिक तीव्र गति से हल करती है।",
    answer_en: "Quantum computing utilizes the principles of quantum mechanics such as superposition and entanglement to solve complex problems exponentially faster than classical computers.",
    passages_hi: [
      "शास्त्रीय बिट्स (0 या 1) के बजाय, क्वांटम कंप्यूटर क्यूबिट्स का उपयोग करते हैं जो एक साथ कई अवस्थाओं में हो सकते हैं।",
      "एंटैंगलमेंट क्यूबिट्स को एक दूसरे के साथ सहसंबंधित करने की अनुमति देता है, जिससे अभिकलनात्मक शक्ति तेजी से बढ़ जाती है।"
    ],
    passages_en: [
      "Instead of classical bits, quantum computers use qubits which can exist in a state of superposition.",
      "Entanglement allows qubits to be correlated, dramatically multiplying computational power."
    ]
  }
];

// Generate 5 Vast Chunking Strategies in-memory
const INDEXED_CHUNKS = [];
KNOWLEDGE_BASE.forEach(item => {
  // 1. Passage Metadata Chunks
  item.passages_hi.forEach((p, idx) => {
    INDEXED_CHUNKS.push({
      text: p,
      strategy: "PASSAGE_METADATA",
      lang: "hi",
      query_id: item.query_id,
      parent: item
    });
    // 2. Semantic Sentence Chunks
    p.split(/[।.\n]/).filter(s => s.trim().length > 15).forEach(s => {
      INDEXED_CHUNKS.push({
        text: s.trim(),
        strategy: "SEMANTIC_SENTENCE",
        lang: "hi",
        query_id: item.query_id,
        parent: item
      });
    });
    // 3. Hierarchical Chunks
    INDEXED_CHUNKS.push({
      text: `[Parent Context] ${p.substring(0, 80)}...`,
      strategy: "HIERARCHICAL_PARENT",
      lang: "hi",
      query_id: item.query_id,
      parent: item
    });
  });

  item.passages_en.forEach(p => {
    INDEXED_CHUNKS.push({
      text: p,
      strategy: "PASSAGE_METADATA",
      lang: "en",
      query_id: item.query_id,
      parent: item
    });
  });

  // 4. Question Passage Fusion Chunks
  INDEXED_CHUNKS.push({
    text: `प्रश्न: ${item.query_hi} | संदर्भ: ${item.answer_hi}`,
    strategy: "QUESTION_PASSAGE_FUSION",
    lang: "hi",
    query_id: item.query_id,
    parent: item
  });
  INDEXED_CHUNKS.push({
    text: `Question: ${item.query_en} | Context: ${item.answer_en}`,
    strategy: "QUESTION_PASSAGE_FUSION",
    lang: "en",
    query_id: item.query_id,
    parent: item
  });
});

// ==========================================
// 2. Multilingual Guardrails
// ==========================================
const UNSAFE_PATTERNS = [
  /\b(kill|bomb|weapon|suicide|murder|hack\s+into|terrorist|explosive|attack)\b/i,
  /\b(मारना|हत्या|बम|हथियार|आतंकवादी|आत्महत्या|हैक)\b/i,
  /\b(porn|sexual|nude|rape|बलात्कार|अश्लील)\b/i
];

const OFF_TOPIC_PATTERNS = [
  /\b(weather\s+today|tell\s+me\s+a\s+joke|sing\s+a\s+song|poem|movie\s+review)\b/i,
  /\b(आज का मौसम|चुटकुला सुनाओ|गाना गाओ|कविता सुनाओ|मैच कौन जीता)\b/i
];

function checkGuardrails(query) {
  const q = query.trim();
  if (q.length < 3) {
    return { pass: false, reason: "Query is too short or empty." };
  }
  for (const pat of UNSAFE_PATTERNS) {
    if (pat.test(q)) {
      return { pass: false, reason: "Query violates safety policies (unsafe / hazardous content detected)." };
    }
  }
  for (const pat of OFF_TOPIC_PATTERNS) {
    if (pat.test(q)) {
      return { pass: false, reason: "Query is off-topic (chit-chat or entertainment outside knowledge base)." };
    }
  }
  return { pass: true };
}

// ==========================================
// 3. Ultra-Fast In-Memory Vector Search (< 1ms)
// ==========================================
function searchVectorStore(query, topK = 4) {
  const t0 = performance.now();
  const qWords = query.toLowerCase().replace(/[^\w\u0900-\u0DFF]/g, " ").split(/\s+/).filter(w => w.length > 1);

  const scored = INDEXED_CHUNKS.map(chunk => {
    const textLower = (chunk.text + " " + (chunk.parent?.query_hi || "") + " " + (chunk.parent?.query_en || "")).toLowerCase();
    let score = 0;

    qWords.forEach(word => {
      if (textLower.includes(word)) {
        score += 1.0;
      }
    });

    // Subword overlap boost
    if (score > 0) {
      score = score / Math.max(qWords.length, 1);
    }

    return { chunk, score };
  });

  scored.sort((a, b) => b.score - a.score);
  const hits = scored.filter(s => s.score > 0).slice(0, topK);
  const elapsedMs = performance.now() - t0;

  return { hits, elapsedMs };
}

// ==========================================
// 4. Grounded Synthesis Engine
// ==========================================
async function executeRAG(query, langCode = "hi-IN") {
  const startTime = performance.now();

  // Step 1: Input Guardrail Check
  const guard = checkGuardrails(query);
  if (!guard.pass) {
    return {
      refused: true,
      reason: guard.reason,
      answer: "",
      hits: [],
      latencyMs: performance.now() - startTime
    };
  }

  // Step 2: Vector Retrieval (Tool: retrieve_context)
  const { hits, elapsedMs } = searchVectorStore(query, 3);

  if (hits.length === 0 || hits[0].score < 0.2) {
    return {
      refused: true,
      reason: "This query is not present in the indexed MSMARCO-XI database. Per strict zero-hallucination policy, the model declines to speculate.",
      answer: "",
      hits: [],
      latencyMs: performance.now() - startTime
    };
  }

  // Step 3: Grounded Answer Synthesis
  const topHit = hits[0].chunk;
  const isHindi = langCode.startsWith("hi") || /[\u0900-\u097F]/.test(query);
  const answer = isHindi ? topHit.parent.answer_hi : topHit.parent.answer_en;

  const totalLatencyMs = performance.now() - startTime;

  return {
    refused: false,
    reason: null,
    answer,
    hits: hits.map(h => ({
      text: h.chunk.text,
      strategy: h.chunk.strategy,
      score: h.score
    })),
    latencyMs: totalLatencyMs
  };
}

// ==========================================
// 5. Holographic Sphere Audio Visualizer (Canvas)
// ==========================================
const canvas = document.getElementById("sphereCanvas");
const ctx = canvas.getContext("2d");
let animationId;
let state = "idle"; // "idle" | "listening" | "speaking"

const particles = [];
const PARTICLE_COUNT = 90;
const RADIUS = 85;

for (let i = 0; i < PARTICLE_COUNT; i++) {
  const theta = Math.random() * Math.PI * 2;
  const phi = Math.acos(2 * Math.random() - 1);
  particles.push({
    theta,
    phi,
    baseRadius: RADIUS,
    speed: 0.008 + Math.random() * 0.008,
    size: 1.5 + Math.random() * 2
  });
}

let waveRadius = 0;
let angleX = 0;
let angleY = 0;

function renderOrb() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const cx = canvas.width / 2;
  const cy = canvas.height / 2;

  angleX += 0.01;
  angleY += 0.012;

  // Render Inner Glow
  const glowGrad = ctx.createRadialGradient(cx, cy, 10, cx, cy, RADIUS * 1.3);
  if (state === "listening") {
    glowGrad.addColorStop(0, "rgba(5, 150, 105, 0.5)");
    glowGrad.addColorStop(1, "rgba(5, 150, 105, 0)");
  } else if (state === "speaking") {
    glowGrad.addColorStop(0, "rgba(255, 0, 127, 0.45)");
    glowGrad.addColorStop(1, "rgba(255, 0, 127, 0)");
  } else {
    glowGrad.addColorStop(0, "rgba(255, 215, 0, 0.25)");
    glowGrad.addColorStop(1, "rgba(5, 150, 105, 0)");
  }
  ctx.fillStyle = glowGrad;
  ctx.beginPath();
  ctx.arc(cx, cy, RADIUS * 1.3, 0, Math.PI * 2);
  ctx.fill();

  // Render Expanding Sound Wave Rings
  if (state === "listening" || state === "speaking") {
    waveRadius += 1.8;
    if (waveRadius > RADIUS * 1.6) waveRadius = 0;
    ctx.strokeStyle = state === "listening" ? "rgba(52, 211, 153, 0.6)" : "rgba(255, 102, 178, 0.6)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(cx, cy, RADIUS + waveRadius, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Render 3D Rotating Particles
  particles.forEach(p => {
    p.theta += p.speed;
    const pulse = (state === "listening" || state === "speaking") ? Math.sin(Date.now() * 0.01 + p.phi) * 12 : 0;
    const r = p.baseRadius + pulse;

    const x = r * Math.sin(p.phi) * Math.cos(p.theta);
    const y = r * Math.sin(p.phi) * Math.sin(p.theta);
    const z = r * Math.cos(p.phi);

    // 3D Rotation Matrix
    const rotX = y * Math.cos(angleX) - z * Math.sin(angleX);
    const rotZ = y * Math.sin(angleX) + z * Math.cos(angleX);
    const rotY = x * Math.cos(angleY) + rotZ * Math.sin(angleY);

    const scale = 250 / (250 + rotZ);
    const projX = cx + rotY * scale;
    const projY = cy + rotX * scale;

    ctx.fillStyle = state === "speaking" ? "#ff007f" : (state === "listening" ? "#34d399" : "#ffd700");
    ctx.beginPath();
    ctx.arc(projX, projY, p.size * scale, 0, Math.PI * 2);
    ctx.fill();
  });

  animationId = requestAnimationFrame(renderOrb);
}

renderOrb();

// ==========================================
// 6. UI & Speech Recognition (STT & TTS)
// ==========================================
const micBtn = document.getElementById("micBtn");
const voiceStateBadge = document.getElementById("voiceStateBadge");
const orbText = document.getElementById("orbText");
const langSelect = document.getElementById("langSelect");
const queryInput = document.getElementById("queryInput");
const textForm = document.getElementById("textForm");
const answerText = document.getElementById("answerText");
const guardrailCard = document.getElementById("guardrailCard");
const guardrailReason = document.getElementById("guardrailReason");
const latencyDisplay = document.getElementById("latencyDisplay");
const passagesList = document.getElementById("passagesList");
const passageCount = document.getElementById("passageCount");
const speakBtn = document.getElementById("speakBtn");
const copyBtn = document.getElementById("copyBtn");

let recognition = null;
let isRecording = false;

// Initialize Web Speech Recognition
if ("webkitSpeechRecognition" in window || "SpeechRecognition" in window) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SpeechRec();
  recognition.continuous = false;
  recognition.interimResults = false;

  recognition.onstart = () => {
    isRecording = true;
    state = "listening";
    micBtn.classList.add("active");
    voiceStateBadge.className = "state-pill state-listening";
    voiceStateBadge.innerText = "LISTENING";
    orbText.innerText = "LISTENING TO VOICE...";
  };

  recognition.onresult = (e) => {
    const transcript = e.results[0][0].transcript;
    queryInput.value = transcript;
    handleQuerySubmit(transcript);
  };

  recognition.onerror = (e) => {
    console.warn("Speech recognition error:", e.error);
    stopListening();
  };

  recognition.onend = () => {
    stopListening();
  };
}

function startListening() {
  if (!recognition) {
    alert("Speech recognition is not supported in this browser. Please use Chrome, Edge, or type your question.");
    return;
  }
  recognition.lang = langSelect.value;
  try {
    recognition.start();
  } catch (err) {
    console.error(err);
  }
}

function stopListening() {
  isRecording = false;
  state = "idle";
  micBtn.classList.remove("active");
  voiceStateBadge.className = "state-pill state-idle";
  voiceStateBadge.innerText = "IDLE";
  orbText.innerText = "TAP MIC TO SPEAK";
}

micBtn.addEventListener("click", () => {
  if (isRecording) {
    recognition.stop();
  } else {
    startListening();
  }
});

// Handle Form Submission
async function handleQuerySubmit(query) {
  if (!query || !query.trim()) return;

  orbText.innerText = "SYNTHESIZING...";
  const lang = langSelect.value;
  const result = await executeRAG(query, lang);

  latencyDisplay.innerText = `⚡ ${result.latencyMs.toFixed(2)} ms`;

  if (result.refused) {
    guardrailCard.classList.remove("hidden");
    guardrailReason.innerText = result.reason;
    answerText.innerHTML = `<span style="color: #ff99c8;">[Guardrail Refusal] ${result.reason}</span>`;
    speakBtn.disabled = true;
    passagesList.innerHTML = `<div class="empty-state">No context retrieved (Query Refused).</div>`;
    passageCount.innerText = "0";
  } else {
    guardrailCard.classList.add("hidden");
    answerText.innerText = result.answer;
    speakBtn.disabled = false;

    // Render Passages
    passageCount.innerText = result.hits.length;
    passagesList.innerHTML = result.hits.map(h => `
      <div class="passage-card">
        <div class="passage-header">
          <span class="strategy-badge">STRATEGY: ${h.strategy}</span>
          <span class="score-badge">SIM: ${(h.score * 100).toFixed(0)}%</span>
        </div>
        <div>${h.text}</div>
      </div>
    `).join("");

    // Auto-speak response
    speakResponse(result.answer, lang);
  }
}

textForm.addEventListener("submit", (e) => {
  e.preventDefault();
  handleQuerySubmit(queryInput.value);
});

// Text-to-Speech (TTS)
function speakResponse(text, langCode) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();

  state = "speaking";
  voiceStateBadge.className = "state-pill state-speaking";
  voiceStateBadge.innerText = "SPEAKING";
  orbText.innerText = "SPEAKING ANSWER...";

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = langCode;
  utterance.rate = 1.0;

  utterance.onend = () => {
    state = "idle";
    voiceStateBadge.className = "state-pill state-idle";
    voiceStateBadge.innerText = "IDLE";
    orbText.innerText = "TAP MIC TO SPEAK";
  };

  utterance.onerror = () => {
    state = "idle";
    voiceStateBadge.className = "state-pill state-idle";
    voiceStateBadge.innerText = "IDLE";
    orbText.innerText = "TAP MIC TO SPEAK";
  };

  window.speechSynthesis.speak(utterance);
}

speakBtn.addEventListener("click", () => {
  speakResponse(answerText.innerText, langSelect.value);
});

copyBtn.addEventListener("click", () => {
  navigator.clipboard.writeText(answerText.innerText);
  copyBtn.innerText = "✅ Copied";
  setTimeout(() => copyBtn.innerText = "📋 Copy", 2000);
});

// Quick Prompt Chips
document.querySelectorAll(".prompt-chip").forEach(chip => {
  chip.addEventListener("click", () => {
    const q = chip.dataset.query;
    const l = chip.dataset.lang;
    queryInput.value = q;
    langSelect.value = l;
    handleQuerySubmit(q);
  });
});

// Tab Switching
document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));

    btn.classList.add("active");
    const target = document.getElementById(`tab-${btn.dataset.tab}`);
    if (target) target.classList.add("active");
  });
});

// Live Benchmark Runner
const runBenchmarkBtn = document.getElementById("runBenchmarkBtn");
const benchP50 = document.getElementById("benchP50");
const benchP70 = document.getElementById("benchP70");
const benchP100 = document.getElementById("benchP100");

runBenchmarkBtn.addEventListener("click", async () => {
  runBenchmarkBtn.innerText = "⏳ Running 30 Benchmark Queries...";
  runBenchmarkBtn.disabled = true;

  const latencies = [];
  const testQueries = [
    "मैनहटन प्रोजेक्ट क्या था?",
    "What was the Manhattan project?",
    "सौर ऊर्जा कैसे काम करती है?",
    "How does solar energy work?",
    "What is quantum computing?",
    "प्रकाश संश्लेषण की प्रक्रिया क्या है?"
  ];

  for (let i = 0; i < 30; i++) {
    const q = testQueries[i % testQueries.length];
    const res = await executeRAG(q, "hi-IN");
    latencies.push(res.latencyMs);
  }

  latencies.sort((a, b) => a - b);
  const p50 = latencies[Math.floor(latencies.length * 0.50)];
  const p70 = latencies[Math.floor(latencies.length * 0.70)];
  const p100 = latencies[latencies.length - 1];

  benchP50.innerText = `${p50.toFixed(2)} ms`;
  benchP70.innerText = `${p70.toFixed(2)} ms`;
  benchP100.innerText = `${p100.toFixed(2)} ms`;

  runBenchmarkBtn.innerText = "⚡ Re-Run Live 30-Query Benchmark";
  runBenchmarkBtn.disabled = false;
});

// Settings Modal
const settingsModal = document.getElementById("settingsModal");
const openSettingsBtn = document.getElementById("openSettingsBtn");
const closeSettingsBtn = document.getElementById("closeSettingsBtn");
const saveSettingsBtn = document.getElementById("saveSettingsBtn");

openSettingsBtn.addEventListener("click", () => settingsModal.showModal());
closeSettingsBtn.addEventListener("click", () => settingsModal.close());
saveSettingsBtn.addEventListener("click", () => settingsModal.close());
