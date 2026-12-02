// Valida os campos do chamado e gera o hash de deduplicação.
const d = $input.first().json;
const erros = [];
const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email || '');
if (!d.nome || d.nome.length < 2)        erros.push('nome: obrigatório (mínimo 2 caracteres)');
if (!emailOk)                             erros.push('email: formato inválido');
if (!d.mensagem || d.mensagem.length < 10) erros.push('mensagem: obrigatória (mínimo 10 caracteres)');
if (!['site','email','app','telegram','outro'].includes(d.canal)) erros.push("canal: use site, email, app, telegram ou outro");

let cep = d.cep || '';
let cep_aviso = '';
if (cep && !/^\d{8}$/.test(cep)) { cep_aviso = `CEP '${cep}' ignorado: formato inválido`; cep = ''; }

// Hash simples (FNV-1a) de e-mail + mensagem normalizada → deduplicação
const base = `${d.email}|${(d.mensagem || '').toLowerCase().replace(/\s+/g, ' ').trim()}`;
let h = 0x811c9dc5;
for (let i = 0; i < base.length; i++) { h ^= base.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
const hash = 'h' + h.toString(16).padStart(8, '0') + base.length.toString(36);

return [{ json: { ...d, cep, cep_aviso, valido: erros.length === 0, erros, hash } }];
