// The AI suggests, the code decides: validates each field, applies business rules and computes the SLA.
const data = $('Enrich Address').first().json;
const cfg  = $('Config').first().json;
const inp  = $input.first().json || {};

const CATEGORIES = ['billing', 'technical', 'sales', 'other'];
const PRIORITIES = ['critical', 'high', 'medium', 'low'];
const SENTIMENTS = ['positive', 'neutral', 'negative'];
const SLA = { critical: 2, high: 8, medium: 24, low: 72 };

let ai = null;
let ai_status = 'ok';
let ai_error = '';
if (inp.ai_raw === null) { ai_status = 'failed'; ai_error = inp.ai_error || 'agent unavailable'; }
else if (inp.output && typeof inp.output === 'object') ai = inp.output;
else {
  try { ai = JSON.parse(String(inp.output || '').replace(/```json|```/g, '')); }
  catch (e) { ai_status = 'failed'; ai_error = 'AI response is not valid JSON'; }
}

const norm = (v) => String(v || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').trim();
let category   = ai && CATEGORIES.includes(norm(ai.category)) ? norm(ai.category) : 'other';
let priority   = ai && PRIORITIES.includes(norm(ai.priority)) ? norm(ai.priority) : 'medium';
let sentiment  = ai && SENTIMENTS.includes(norm(ai.sentiment)) ? norm(ai.sentiment) : 'neutral';
let confidence = ai && !isNaN(Number(ai.confidence)) ? Math.max(0, Math.min(1, Number(ai.confidence))) : 0;
const clean = (v, n) => String(v || '').replace(/\s+/g, ' ').trim().slice(0, n);

const summary            = clean(ai?.summary, 300)            || clean(data.message, 200);
const probable_cause     = clean(ai?.probable_cause, 300);
const recommended_action = clean(ai?.recommended_action, 500);
const suggested_reply    = clean(ai?.suggested_reply, 1200);
const sourcesArr = Array.isArray(ai?.sources) ? ai.sources.map(s => clean(s, 40)).filter(Boolean).slice(0, 8) : [];
let no_context = ai ? Boolean(ai.no_context) || sourcesArr.length === 0 : true;

// Number of documents retrieved, from the agent's tool calls
let docs_retrieved = 0;
const steps = Array.isArray(inp.intermediateSteps) ? inp.intermediateSteps : [];
for (const s of steps) {
  if (!s?.action?.tool) continue;
  const obs = s.observation;
  try { const arr = typeof obs === 'string' ? JSON.parse(obs) : obs; if (Array.isArray(arr)) docs_retrieved += arr.length; }
  catch (e) { if (obs) docs_retrieved += 1; }
}
const tools_used = [...new Set(steps.map(s => s?.action?.tool).filter(Boolean))].join(', ');

// ---- business rules (always applied on top of the AI suggestion) ----
const msg = norm(data.message);
const bump = (p) => PRIORITIES[Math.max(0, PRIORITIES.indexOf(p) - 1)];
if (sentiment === 'negative' && priority === 'low') priority = 'medium';
if (/\b(procon|consumer protection|legal action|lawyer|attorney|lawsuit|cancel immediately)\b/.test(msg)) priority = bump(priority);
if (ai_status === 'ok' && confidence < Number(cfg.confidence_threshold || 0.6)) ai_status = 'low_confidence';

const requires_review = ai_status !== 'ok' || no_context;
const requires_approval = ai_status === 'ok' && (priority === 'critical' || Boolean(ai?.requires_approval));
const sla_hours = SLA[priority];
const sla_deadline = new Date(Date.now() + sla_hours * 3600 * 1000).toISOString();

const masked_email = String(data.email || '').replace(/^(.)(.*)(@.*)$/, (m, a, b, c) => a + '*'.repeat(Math.min(b.length, 5)) + c);

return [{ json: {
  ...data,
  category, priority, sentiment, confidence, summary, probable_cause, recommended_action,
  suggested_reply, sources: sourcesArr.join(', '), docs_retrieved, no_context, tools_used,
  ai_status, ai_error, requires_review, requires_approval, sla_hours, sla_deadline, masked_email,
  human_decision: requires_approval ? 'pending' : '',
}}];
