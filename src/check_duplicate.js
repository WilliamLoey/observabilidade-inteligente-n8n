// Checks whether the hash already exists in the Tickets sheet (output of the previous node).
const current = $('Validate Data').first().json;
const rows = $input.all().map(i => i.json).filter(r => r && r.ticket_id);
const unavailable = $input.first().json && $input.first().json.error;
const existing = rows.find(r => String(r.hash) === String(current.hash));
return [{ json: {
  ...current,
  duplicate: !!existing,
  existing_ticket_id: existing ? existing.ticket_id : null,
  dedup: unavailable ? 'unavailable' : 'ok',
}}];
