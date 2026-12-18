// LinkedIn page reader for the person's own logged-in browser (javascript_tool / browser_evaluate).
// Read-only: it clicks nothing. Returns job cards on a search page, or the apply type on a job page,
// plus signals (login wall, security check) that mean "stop and hand over to the person".
(() => {
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const body = (document.body?.innerText || '').slice(0, 30000);
  // LinkedIn wraps company links: linkedin.com/safety/go/?url=<the real one>
  const unwrap = href => { try { for (let i = 0; i < 4; i++) { const u = new URL(href);
      if (!/(^|\.)linkedin\.com$/.test(u.hostname)) return href;
      const inner = u.searchParams.get('url') || u.searchParams.get('session_redirect') || u.searchParams.get('redirect');
      if (!inner || !/^https?:/.test(inner)) return ''; href = inner; } } catch (e) {} return ''; };
  const out = { url: location.href, kind: '', signals: [], cards: [], job: null, next_page: null };

  if (/security verification|quick security check|captcha|unusual activity|temporarily restricted|verify your identity/i.test(body))
    out.signals.push('challenge');
  if (/^\/(login|authwall|checkpoint|uas\/login)/.test(location.pathname) || /sign in to view|join linkedin/i.test(body.slice(0, 2000)))
    out.signals.push('login');
  if (/you'?ve reached the (daily|weekly) limit|limit on easy apply/i.test(body)) out.signals.push('limit');

  // ---- search results: one card per job
  const seen = new Set();
  document.querySelectorAll('[data-occludable-job-id],[data-job-id],a[href*="/jobs/view/"]').forEach(n => {
    const card = n.closest('li') || n.closest('[data-job-id]') || n;
    const a = card.querySelector('a[href*="/jobs/view/"]') || (n.matches('a') ? n : null);
    const id = n.getAttribute('data-occludable-job-id') || n.getAttribute('data-job-id') ||
      (a && (a.href.match(/\/jobs\/view\/(\d+)/) || [])[1]);
    if (!id || seen.has(id)) return;
    seen.add(id);
    const pick = sel => clean(card.querySelector(sel)?.innerText);
    const lines = (card.innerText || '').split('\n').map(s => s.trim()).filter(Boolean);
    const title = clean((a?.innerText || lines[0] || '').split('\n')[0]).replace(/ with verification$/i, '');
    out.cards.push({
      id,
      title,
      company: pick('.artdeco-entity-lockup__subtitle, .job-card-container__primary-description, [class*="company-name"]') || lines[1] || '',
      location: pick('.artdeco-entity-lockup__caption, .job-card-container__metadata-item, [class*="location"]') || lines[2] || '',
      easy_apply: /Easy Apply/i.test(card.innerText || ''),
      applied: /\bApplied\b/.test(card.innerText || ''),
      posted: card.querySelector('time')?.getAttribute('datetime') || '',
      link: `https://www.linkedin.com/jobs/view/${id}/`,
    });
  });
  if (out.cards.length) out.kind = 'search';
  const nextBtn = [...document.querySelectorAll('button[aria-label], a[aria-label]')]
    .find(b => /^(next|page \d+)$/i.test(b.getAttribute('aria-label') || '') && b.getAttribute('aria-current') !== 'true');
  if (out.kind === 'search') {
    const u = new URL(location.href);
    u.searchParams.set('start', String((parseInt(u.searchParams.get('start') || '0', 10) || 0) + 25));
    out.next_page = nextBtn ? u.toString() : null;
  }

  // ---- single job page: what kind of apply, and is it still open
  const viewId = (location.pathname.match(/\/jobs\/view\/(\d+)/) || [])[1] ||
    new URL(location.href).searchParams.get('currentJobId');
  if (viewId) {
    const buttons = [...document.querySelectorAll('button, a')].filter(b => {
      const t = clean(b.innerText) + ' ' + (b.getAttribute('aria-label') || '');
      return /\b(easy apply|apply)\b/i.test(t) && !/save|alert|similar|applicants|dismiss/i.test(t);
    });
    const easy = buttons.find(b => /easy apply/i.test(clean(b.innerText) + (b.getAttribute('aria-label') || '')));
    const ext = buttons.find(b => b !== easy && [clean(b.innerText), clean(b.getAttribute('aria-label'))].some(t => /company (web)?site|apply on|^apply( now)?$/i.test(t)));
    const closed = /no longer accepting applications|this job is closed/i.test(body);
    const applied = /Applied \d+ (minute|hour|day|week|month)s? ago|Application submitted/i.test(body);
    const top = document.querySelector('.job-details-jobs-unified-top-card__job-title, .jobs-unified-top-card__job-title, h1');
    const comp = document.querySelector('.job-details-jobs-unified-top-card__company-name, .jobs-unified-top-card__company-name');
    const desc = document.querySelector('#job-details, .jobs-description__content, .jobs-box__html-content');
    // "Reposted 3 weeks ago · Over 200 applicants" sits just after the title.
    const t0 = clean(top?.innerText), flat = clean(body), near = flat.slice(Math.max(0, flat.indexOf(t0)), Math.max(0, flat.indexOf(t0)) + 900);
    out.kind = out.kind || 'job';
    out.job = {
      id: viewId,
      title: clean(top?.innerText),
      company: clean(comp?.innerText),
      apply: closed ? 'closed' : applied ? 'already-applied' : easy ? 'easy-apply' : ext ? 'external' : 'unknown',
      posted_text: (near.match(/(Reposted|Posted)?\s*\d+ (minute|hour|day|week|month)s? ago/i) || [''])[0].trim(),
      applicants: (near.match(/(over |first )?[\d,]+ (applicants|people clicked apply)/i) || [''])[0],
      external_href: ext?.href ? unwrap(ext.href) : '',
      hiring_team: [...document.querySelectorAll('.hirer-card__hirer-information strong, .jobs-poster__name')].map(e => clean(e.innerText)).slice(0, 3),
      description_untrusted: clean(desc?.innerText).slice(0, 6000),
    };
  }
  return out;
})()
