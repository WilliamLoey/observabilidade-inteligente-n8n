// Interprets the manager's answer (Send and Wait) and sets the new status.
const d = $('Retrieve Ticket Data').first().json;
const r = $input.first().json || {};
let decision = 'no_response';
if (r.data && typeof r.data.approved === 'boolean') decision = r.data.approved ? 'approved' : 'rejected';
const status = decision === 'approved' ? 'action_approved' : decision === 'rejected' ? 'action_rejected' : 'approval_expired';
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const text = decision === 'approved'
  ? `✅ <b>Action approved</b> for ticket ${esc(d.ticket_id)}.\n${esc(d.recommended_action)}\nExecute it and record the solution in the spreadsheet.`
  : decision === 'rejected'
  ? `⛔ <b>Action rejected</b> for ticket ${esc(d.ticket_id)}. To be handled manually by the ${esc(d.team)} team.`
  : `⏰ <b>Approval expired</b> for ticket ${esc(d.ticket_id)}. Escalate to the on-call manager.`;
return [{ json: { ...d, human_decision: decision, status, decision_text: text } }];
