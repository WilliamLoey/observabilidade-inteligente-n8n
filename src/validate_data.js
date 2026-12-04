// Validates the ticket fields and builds the deduplication hash.
const d = $input.first().json;
const errors = [];
const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email || '');
if (!d.name || d.name.length < 2)          errors.push('name: required (at least 2 characters)');
if (!emailOk)                               errors.push('email: invalid format');
if (!d.message || d.message.length < 10)   errors.push('message: required (at least 10 characters)');
if (!['web','email','app','telegram','other'].includes(d.channel)) errors.push("channel: use web, email, app, telegram or other");

let zip_code = d.zip_code || '';
let zip_warning = '';
if (zip_code && !/^\d{8}$/.test(zip_code)) { zip_warning = `ZIP code '${zip_code}' ignored: invalid format`; zip_code = ''; }

// Simple hash (FNV-1a) of email + normalized message → deduplication
const base = `${d.email}|${(d.message || '').toLowerCase().replace(/\s+/g, ' ').trim()}`;
let h = 0x811c9dc5;
for (let i = 0; i < base.length; i++) { h ^= base.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
const hash = 'h' + h.toString(16).padStart(8, '0') + base.length.toString(36);

return [{ json: { ...d, zip_code, zip_warning, valid: errors.length === 0, errors, hash } }];
