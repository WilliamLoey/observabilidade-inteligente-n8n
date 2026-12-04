// Merges the ViaCEP result (when a lookup happened) into the ticket data.
const data = $('Check Duplicate').first().json;
const input = $input.first().json || {};
let city = '', state = '', zip_status = data.zip_code ? 'not_queried' : 'no_zip';
if (data.zip_code) {
  if (input.error)             zip_status = 'api_unavailable';
  else if (input.erro)         zip_status = 'not_found';      // ViaCEP returns { "erro": true }
  else if (input.localidade) { city = input.localidade; state = input.uf || ''; zip_status = 'ok'; }
}
return [{ json: { ...data, city, state, zip_status } }];
