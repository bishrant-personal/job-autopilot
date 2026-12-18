// "Where am I?" for any company site. Read-only: it clicks nothing. Run it in the page (sitebrowser.py does, or
// the browser's JavaScript tool). Returns the kind of page, the buttons that matter and any blocker.
(() => {
  const deep = (sel, root = document, out = []) => {
    out.push(...root.querySelectorAll(sel));
    for (const el of root.querySelectorAll('*')) if (el.shadowRoot) deep(sel, el.shadowRoot, out);
    return out; };
  const prefix = window.__jaPrefix || 'f0-';
  const ref = el => { if (!el.dataset.ja) { window.__jaN = (window.__jaN || 0) + 1; el.dataset.ja = prefix + window.__jaN; } return el.dataset.ja; };
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none' && s.opacity !== '0'; };
  const body = clean(document.body?.innerText).slice(0, 40000);
  const heads = deep('h1, h2, h3, [role="heading"]').filter(vis).map(e => clean(e.innerText)).join(' | ').slice(0, 600);
  const nameOf = b => clean(b.innerText || b.value || b.getAttribute('aria-label') || b.title).slice(0, 90);
  const buttons = deep('button, a[href], [role="button"], input[type="submit"], input[type="button"]')
    .filter(b => vis(b) && !b.disabled && b.getAttribute('aria-disabled') !== 'true').map(el => ({ el, text: nameOf(el) })).filter(b => b.text);
  const pick = (re, not) => buttons.find(b => re.test(b.text) && !(not && not.test(b.text)));
  const asBtn = b => b ? { ref: ref(b.el), text: b.text, ...(b.el.href ? { href: b.el.href } : {}) } : null;

  const inputs = deep('input, select, textarea').filter(el => el.type === 'file' || (el.type !== 'hidden' && vis(el)));
  const typed = inputs.filter(el => !['submit', 'button', 'search', 'image', 'reset'].includes(el.type));
  const label = el => clean([el.labels?.[0]?.innerText, el.getAttribute('aria-label'), el.placeholder, el.name, el.id].filter(Boolean).join(' '));
  const pw = typed.filter(el => el.type === 'password');
  const email = typed.find(el => el.type === 'email' || /e-?mail|user ?name/i.test(label(el)));
  const files = typed.filter(el => el.type === 'file');

  // ---- blockers
  const cap = { widget: '', visible: false, solved: false, popup: false };
  for (const f of deep('iframe')) {
    const s = f.src || '', r = f.getBoundingClientRect(), shown = vis(f);
    const kind = /recaptcha/.test(s) ? 'recaptcha' : /hcaptcha/.test(s) ? 'hcaptcha' : /challenges\.cloudflare/.test(s) ? 'turnstile' : /arkoselabs|funcaptcha/.test(s) ? 'arkose' : '';
    if (!kind) continue;
    cap.widget = cap.widget || kind;
    if (/bframe|frame=challenge|enforcement/.test(s) ? shown && r.height > 200 && r.top > -500 : false) cap.popup = cap.visible = true;
    else if (shown && r.width >= 200 && !/size=invisible/.test(s)) cap.visible = true;
  }
  const tokens = deep('[name="g-recaptcha-response"], [name="h-captcha-response"], [name="cf-turnstile-response"]');
  cap.solved = tokens.some(t => t.value);
  const wall = body.length < 1500 && /just a moment|checking your browser|verify (that )?you are (a )?human|are you a robot|press (&|and) hold|unusual traffic|security check/i.test(body + ' ' + document.title);
  const denied = body.length < 1500 && /access denied|access to this page has been denied|request blocked|you have been blocked|access is (temporarily )?restricted|detected unusual activity/i.test(body);

  const payInput = typed.some(el => /^cc-/.test(el.autocomplete || '') || /card number|cvv|cvc|\biban\b|account number|sort code/i.test(label(el)));
  const payFrame = deep('iframe').some(f => vis(f) && /js\.stripe\.com.*(card|payment)|braintree|adyen|paypal\.com|checkout\.com/i.test(f.src));
  const payText = /application fee|processing fee|payment (is )?required|pay (now|to apply)|proceed to (payment|checkout)/i.test(body) && !!pick(/\b(pay|checkout|purchase)\b/i);
  const code = typed.find(el => el.autocomplete === 'one-time-code' || /verification code|security code|one[- ]time|passcode|\bOTP\b|\d[- ]digit code|enter (the )?code/i.test(label(el)));

  const SSO = /(sign ?in|log ?in|sign up|continue|apply) (with|using) (google|linkedin|apple|microsoft|facebook|indeed|seek|xing)/i;
  const APPLY = /^(apply|apply (now|here|online|today)|apply (for|to) (this )?(job|position|role|vacancy|opening).*|apply (on|at|via) .*(site|website)|i'?m interested|start (your |my )?application|begin (your |my )?application|continue (your |my |to )?application|submit (your |a )?(resume|cv)|jetzt bewerben|bewerben|postuler.*|solicitar.*|candidatar.*|solliciteer.*|ansök.*)$/i;
  const APPLY_NOT = /filter|coupon|with (linkedin|indeed|seek|xing|facebook|google)/i;
  const SUBMIT = /^(submit|submit (my |your |this )?(application|form|profile)|send (my |your )?application|complete (my |your )?application|finish( application)?|apply|apply now|bewerbung (ab)?senden|envoyer.*|enviar.*)$/i;
  const NEXT = /^(next|next step|continue|save (and|&) (continue|next)|save changes and continue|review|review (my |your )?application|proceed|weiter|suivant)$/i;
  const MANUAL = /^(apply manually|fill (out|in) manually|enter manually|manual(ly)? apply|apply without.*|continue without.*|skip (resume )?(upload|parsing).*)$/i;
  const CREATE = /^(create (an |your |my )?account|sign up|register|new user.*|don'?t have an account.*|create (an )?account\/sign in|get started)$/i;
  const SIGNIN = /^(sign ?in|log ?in|log ?on|already have an account.*|returning (user|candidate|applicant).*|existing user.*)$/i;

  // Many forms repeat a plain "Apply" link at the top that only scrolls down: the real button says submit or is one.
  const pickSubmit = () => { const all = buttons.filter(b => SUBMIT.test(b.text) && !APPLY_NOT.test(b.text));
    return all.find(b => !/^apply/i.test(b.text) && !b.el.href) || all.find(b => b.el.type === 'submit' && b.el.form) || all.filter(b => !b.el.href).pop() || all.pop(); };

  const signupish = pw.length >= 2 || (pw.length === 1 && /create (an |your )?account|sign up|register/i.test(heads) && !/^(sign|log) ?in/i.test(heads));
  const apply = pick(APPLY, APPLY_NOT), submit = pickSubmit(), next = pick(NEXT), manual = pick(MANUAL);
  const listSearch = typed.length > 0 && typed.every(el => /search|keyword|location|city|category|department|country|radius|sort|alert|language/i.test(label(el)));
  const person = typed.filter(el => /first|last|full|given|family|surname|\bname\b|e-?mail|phone|resume|cv|address|linkedin|cover/i.test(label(el)) || el.type === 'file').length;
  const isForm = !listSearch && !pw.length && (files.length > 0 || ((person >= 2 || typed.length >= 3) && !!(submit || next) &&
    !(apply && typed.length <= 2 && /^apply/i.test(submit?.text || ''))));  // a posting with a small "email me jobs" box is not the form

  const DONE = /(your )?application (has been |was |is )?(successfully )?(submitted|received|sent|complete)|thank(s| you) for (applying|your application|submitting)|we('ve| have) (successfully )?received your application|successfully (applied|submitted)|bewerbung (wurde )?(erfolgreich )?(gesendet|eingegangen|übermittelt)/i;
  const ALREADY = /you('ve| have)? already (applied|submitted)|already submitted an application|previously applied (to|for) this/i;
  const CLOSED = /no longer (accepting applications|available|open|active|posted)|(position|job|role|vacancy|posting|requisition)( you are looking for)? (has been |is |has )(now )?(filled|closed|expired|removed)|job not found|posting (not found|unavailable)|applications? (are|is) (now )?closed/i;
  const MAILED = /(check|verify|confirm) your (e-?mail|inbox)|we('ve| have)? (just )?(sent|e-?mailed) (you )?(a|an|the) .{0,40}(e-?mail|link|code)/i;

  let kind = 'other';
  if (wall) kind = 'captcha';
  else if (denied) kind = 'denied';
  else if (payInput || payFrame || payText) kind = 'payment';
  else if (DONE.test(body) && !isForm && !pw.length) kind = 'done';
  else if (ALREADY.test(body) && !isForm) kind = 'already-applied';
  else if (code && !files.length && typed.length <= 8) kind = 'code';
  else if (signupish) kind = 'signup';
  else if (pw.length) kind = 'login';
  else if (email && typed.length <= 2 && !files.length && (pick(SIGNIN) || pick(NEXT)) && /sign ?in|log ?in|account|welcome/i.test(heads + ' ' + document.title)) kind = 'login';
  else if (CLOSED.test(body) && !isForm && !apply) kind = 'closed';
  else if (manual && !isForm) kind = 'chooser';
  else if (isForm) kind = 'form';
  else if (MAILED.test(body) && body.length < 4000) kind = 'check-email';
  else if (apply) kind = 'posting';
  else if ((pick(SIGNIN) || pick(CREATE)) && body.length < 2500 && /sign ?in|log ?in|account/i.test(heads)) kind = 'login-choice';
  else if (submit && /review/i.test(heads)) kind = 'review';
  if (kind === 'form' && /review/i.test(heads) && submit && !next && typed.length < 3) kind = 'review';

  const consent = deep('[id*="cookie" i], [class*="cookie" i], [id*="consent" i], [class*="consent" i], #onetrust-banner-sdk, [aria-label*="cookie" i]').some(vis);
  const cookie = consent ? (pick(/^(reject|decline|refuse|deny)( all)?( cookies| optional cookies| non-essential.*)?$|^(only |use )?(necessary|essential)( cookies)?( only)?$|^continue without accepting$|ablehnen/i)
    || pick(/^(accept|allow|agree|ok|got it|i understand)( all)?( cookies)?$/i)) : null;
  const errors = [...new Set(deep('[role="alert"], [class*="error" i], [data-automation-id*="error" i]').filter(vis).map(e => clean(e.innerText)).filter(t => t && t.length < 240))].slice(0, 8);

  return { url: location.href, title: clean(document.title).slice(0, 120), heading: heads.slice(0, 200), kind, inputs: typed.length, text_length: body.length,
    captcha: cap, cookie: asBtn(cookie), apply: asBtn(apply), submit: kind === 'form' || kind === 'review' ? asBtn(submit) : null, next: asBtn(next), manual: asBtn(manual),
    create_account: asBtn(pick(CREATE)), sign_in: asBtn(pick(SIGNIN)), sso: buttons.filter(b => SSO.test(b.text)).map(asBtn).slice(0, 4),
    errors, buttons: buttons.filter(b => b.text.length < 60).map(asBtn).slice(0, 40) };
})()
