// Form-field extractor shared by the browser path (fields.md) and `jobsearch.py fields` (Playwright).
(() => {
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return (r.width > 0 || r.height > 0 || el.type === 'file') && s.visibility !== 'hidden' && s.display !== 'none'; };
  const txt = el => (el?.innerText || el?.textContent || '').replace(/\s+/g, ' ').trim();
  const near = el => { let p = el.parentElement; for (let i = 0; i < 5 && p; i++, p = p.parentElement) {
      const t = [...p.querySelectorAll('label, legend, .label, [class*="label"], [class*="question"]')].map(txt).find(t => t && !GENERIC.test(t)); if (t) return t; } return ''; };
  const GENERIC = /^(attach|upload|browse|choose( a)? file|select|or|enter manually|drop files?.*)$/i;
  const labelOf = el => { const l = labelRaw(el); return GENERIC.test(l) || !l ? (near(el) || l) : l; };
  const labelRaw = el => {
    if (el.id) { const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`); if (l) return txt(l); }
    if (el.getAttribute('aria-label')) return el.getAttribute('aria-label');
    const lb = el.getAttribute('aria-labelledby');
    if (lb) return lb.split(' ').map(id => txt(document.getElementById(id))).join(' ');
    const wrap = el.closest('label'); if (wrap) return txt(wrap);
    const fs = el.closest('fieldset'); if (fs?.querySelector('legend')) return txt(fs.querySelector('legend'));
    return el.placeholder || el.name || '';
  };
  const sel = el => el.id ? `#${CSS.escape(el.id)}` : el.name ? `[name="${el.name}"]` : null;
  const seen = new Set(), out = [];
  for (const el of document.querySelectorAll('input, select, textarea, [contenteditable="true"], [role="combobox"]')) {
    const type = (el.type || el.getAttribute('role') || el.tagName).toLowerCase();
    if (['hidden', 'submit', 'button', 'image', 'reset', 'search'].includes(type) || !vis(el)) continue;
    const key = (type === 'radio' || type === 'checkbox') && el.name ? `${type}:${el.name}` : null;
    if (key && seen.has(key)) continue; if (key) seen.add(key);
    let options = null;
    if (el.tagName === 'SELECT') options = [...el.options].map(o => txt(o)).filter(Boolean).slice(0, 25);
    if (key) options = [...document.querySelectorAll(`input[name="${CSS.escape(el.name)}"]`)].map(o => labelOf(o)).slice(0, 25);
    const label = (key ? (txt(el.closest('fieldset')?.querySelector('legend')) || labelOf(el)) : labelOf(el)).slice(0, 300);
    if (seen.has('l:' + label) && !sel(el)) continue; seen.add('l:' + label);
    out.push({ label, type, required: el.required || el.getAttribute('aria-required') === 'true' || /\*\s*$/.test(label),
      options, filled: !!(el.value && type !== 'radio' && type !== 'checkbox') || el.checked || false, selector: sel(el) });
  }
  const frames = [...document.querySelectorAll('iframe')].map(f => f.src).filter(s => /greenhouse|lever|ashby|workday|smartrecruiters|icims|jobvite|bamboohr/i.test(s));
  return { url: location.href, step: txt(document.querySelector('h1, h2'))?.slice(0, 120), fields: out, frames };
})()
