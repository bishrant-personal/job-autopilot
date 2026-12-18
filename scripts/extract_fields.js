// Form-field extractor shared by the browser path (fields.md), `jobsearch.py fields` and sitebrowser.py (Playwright).
(() => {
  // Walk open shadow roots too: SmartRecruiters and some company sites build their forms from web components.
  const deep = (sel, root = document, out = []) => {
    out.push(...root.querySelectorAll(sel));
    for (const el of root.querySelectorAll('*')) if (el.shadowRoot) deep(sel, el.shadowRoot, out);
    return out; };
  const prefix = window.__jaPrefix || 'f0-';
  const ref = el => { if (!el.dataset.ja) { window.__jaN = (window.__jaN || 0) + 1; el.dataset.ja = prefix + window.__jaN; } return el.dataset.ja; };
  const vis = el => { if (el.type === 'file') return true; const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return (r.width > 0 || r.height > 0) && s.visibility !== 'hidden' && s.display !== 'none'; };
  // Styled radios and checkboxes hide the real input and show its label instead.
  const choiceVis = el => vis(el) || [...(el.labels || [])].some(vis);
  const txt = el => (el?.innerText || el?.textContent || '').replace(/\s+/g, ' ').trim();
  const GENERIC = /^(attach|upload|browse|choose( a)? file|select( one)?|or|enter manually|drop files?.*)$/i;
  const byId = (el, id) => { const r = el.getRootNode(); return (r.getElementById ? r.getElementById(id) : null) || document.getElementById(id); };
  const near = el => { let p = el.parentElement; for (let i = 0; i < 5 && p; i++, p = p.parentElement) {
      // past the field's own box, the next label belongs to another question
      if (el.matches('input, textarea') && !/radio|checkbox/.test(el.type) && [...p.querySelectorAll('input:not([type=hidden]), select, textarea')].filter(vis).length > 1) return '';
      const t = [...p.querySelectorAll('label, legend, .label, [class*="label"], [class*="question"]')].map(txt).find(t => t && !GENERIC.test(t)); if (t) return t; } return ''; };
  const labelRaw = el => {
    if (el.labels?.length) return txt(el.labels[0]);
    const host = el.getRootNode().host;
    const lb = el.getAttribute('aria-labelledby');
    if (lb) { const t = lb.split(' ').map(id => txt(byId(el, id))).join(' ').trim(); if (t) return t; }
    if (el.getAttribute('aria-label')) return el.getAttribute('aria-label');
    const wrap = el.closest('label'); if (wrap) return txt(wrap);
    const fs = el.closest('fieldset'); if (fs?.querySelector('legend')) return txt(fs.querySelector('legend'));
    return host?.getAttribute('label') || el.placeholder || near(el) || el.name || el.id || (el.type === 'file' ? 'File upload' : '');
  };
  const labelOf = el => { const l = labelRaw(el); return GENERIC.test(l) || !l ? (near(el) || l) : l; };
  const groupLabel = el => { const g = el.closest('fieldset, [role="radiogroup"], [role="group"]');
    if (!g) return near(el.closest('label') || el);
    const lb = g.getAttribute('aria-labelledby');
    return txt(g.querySelector('legend')) || (lb && lb.split(' ').map(id => txt(byId(g, id))).join(' ')) || g.getAttribute('aria-label') || near(g); };
  const sel = el => el.id ? `#${CSS.escape(el.id)}` : el.name ? `[name="${CSS.escape(el.name)}"]` : null;
  const all = deep('input, select, textarea, [contenteditable="true"], [role="combobox"], button[aria-haspopup="listbox"]');
  const seen = new Set(), out = [];
  for (const el of all) {
    const type = el.tagName === 'BUTTON' ? 'listbox' : (el.getAttribute('role') === 'combobox' ? 'combobox' : (el.type || el.tagName).toLowerCase());
    const choice = type === 'radio' || type === 'checkbox';
    if (['hidden', 'submit', 'button', 'image', 'reset', 'search'].includes(type) || !(choice ? choiceVis(el) : vis(el)) || el.disabled ||
        (el.getAttribute('aria-hidden') === 'true' && el.tabIndex < 0 && type !== 'file')) continue;  // dropdown libraries keep a hidden twin of the real box
    const key = choice && el.name ? `${type}:${el.form ? [...document.forms].indexOf(el.form) : ''}:${el.name}` : null;
    if (key && seen.has(key)) continue; if (key) seen.add(key);
    const peers = key ? all.filter(o => o.type === type && o.name === el.name && o.form === el.form) : [el];
    const grouped = peers.length > 1;
    let options = null, optionRefs = null;
    if (el.tagName === 'SELECT') options = [...el.options].map(o => txt(o)).filter(Boolean).slice(0, 60);
    if (choice) { options = peers.map(labelOf).slice(0, 60); optionRefs = peers.map(ref).slice(0, 60); }
    const label = ((grouped && groupLabel(el)) || labelOf(el)).slice(0, 300);
    if (seen.has('l:' + label) && !sel(el)) continue; seen.add('l:' + label);
    const value = choice ? peers.filter(p => p.checked).map(labelOf).join('; ') : type === 'file' ? [...(el.files || [])].map(f => f.name).join('; ')
      : type === 'listbox' ? txt(el) : el.tagName === 'SELECT' ? (el.value ? txt(el.selectedOptions[0]) : '') : type === 'password' ? '' : (el.value ?? txt(el));
    const filled = choice ? peers.some(p => p.checked) : type === 'listbox' ? !/^(select|choose|please|--)/i.test(txt(el)) && !!txt(el)
      : type === 'combobox' ? !!(el.value || txt(el.closest('[class*="control"]')?.querySelector('[class*="single-value" i], [class*="singleValue"]'))) : type === 'password' ? !!el.value : !!value;
    const invalid = el.getAttribute('aria-invalid') === 'true';
    const errId = el.getAttribute('aria-errormessage') || (invalid && el.getAttribute('aria-describedby'));
    out.push({ ref: ref(el), label, type, required: el.required || el.getAttribute('aria-required') === 'true' || /[*\u2731\uFF0A]\s*$/.test(label) ||
        (grouped && (peers.some(p => p.required) || /[*\u2731\uFF0A]\s*$/.test(label))) || el.closest('[role="radiogroup"]')?.getAttribute('aria-required') === 'true',
      options, optionRefs, value: String(value || '').slice(0, 120), filled, ...(invalid ? { invalid: true, error: errId ? txt(byId(el, errId.split(' ')[0])).slice(0, 160) : '' } : {}),
      autocomplete: el.getAttribute('autocomplete') || '', selector: sel(el) });
  }
  const frames = [...document.querySelectorAll('iframe')].map(f => f.src)
    .filter(s => /greenhouse|lever|ashby|workday|smartrecruiters|icims|jobvite|bamboohr|workable|breezy|personio|recruitee|teamtailor|taleo|successfactors|oraclecloud|paylocity|ultipro|ukg|adp\.com|rippling|applytojob|jazz/i.test(s));
  return { url: location.href, step: txt(document.querySelector('h1, h2'))?.slice(0, 120), fields: out, frames };
})()
