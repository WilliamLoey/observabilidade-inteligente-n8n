// Builds the notification text (escaped HTML) and consolidates the routing.
const d = $input.first().json;
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const emoji = { critical: '🔴', high: '🟠', medium: '🟡', low: '🟢' }[d.priority] || '⚪';
const lines = [
  `${emoji} <b>Ticket ${esc(d.ticket_id)}</b> — ${esc(d.team)}`,
  `Priority: <b>${esc(d.priority)}</b> | Category: ${esc(d.category)} | Sentiment: ${esc(d.sentiment)}`,
  `Customer: ${esc(d.name)} (${esc(d.masked_email)})${d.city ? ' · ' + esc(d.city) + '/' + esc(d.state) : ''}`,
  `SLA: ${d.sla_hours} h (until ${esc(String(d.sla_deadline).slice(0, 16).replace('T', ' '))} UTC)`,
  ``,
  `<b>Summary:</b> ${esc(d.summary)}`,
  d.probable_cause ? `<b>Probable cause:</b> ${esc(d.probable_cause)}` : null,
  d.recommended_action ? `<b>Recommended action:</b> ${esc(d.recommended_action)}` : null,
  `<b>Sources consulted:</b> ${esc(d.sources || 'none')} (${d.docs_retrieved} chunk(s))`,
  d.no_context ? `⚠️ Not enough knowledge base coverage for this case.` : null,
  d.ai_status !== 'ok' ? `⚠️ Human review required (AI: ${esc(d.ai_status)}${d.ai_error ? ' – ' + esc(d.ai_error) : ''})` : null,
  d.requires_approval ? `🛂 Action awaiting manager approval.` : null,
  d.suggested_reply ? `\n<b>Suggested reply:</b>\n${esc(d.suggested_reply)}` : null,
  `\nAI confidence: ${Math.round((d.confidence || 0) * 100)}%`,
].filter(l => l !== null);
return [{ json: { ...d, notification_text: lines.join('\n').slice(0, 4000) } }];
