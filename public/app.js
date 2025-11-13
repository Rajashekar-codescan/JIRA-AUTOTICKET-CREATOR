const $ = (sel) => document.querySelector(sel);

async function generateAndCreate() {
  console.log("Button clicked");
  const text = $('#inputText').value.trim();
  const projectKey = $('#projectKey').value.trim().toUpperCase();

  if (!text || !projectKey) {
    alert('Please enter both Project Key and Description.');
    return;
  }

  const btn = $('#generateBtn');
  btn.disabled = true;
  const original = btn.textContent;
  btn.textContent = 'Working...';

  try {
    console.log("Sending /api/parse...");
    const parseRes = await fetch('/api/parse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, project_key: projectKey })
    });
    const parsed = await parseRes.json();
    console.log("Parse response:", parsed);

    if (!parseRes.ok) throw new Error(parsed.detail || "Parse failed.");

    const ul = $('#ticketsList');
    ul.innerHTML = '';
    parsed.tickets.forEach((t) => {
      const li = document.createElement('li');
      li.innerHTML = `
        <strong>[${t.type || 'Story'}]</strong> ${t.title}
        <div class="meta">Priority: ${t.priority || 'Medium'} • Labels: ${(t.labels || []).join(', ')}</div>
        <div>${t.summary || ''}</div>`;
      ul.appendChild(li);
    });
    $('#preview').classList.remove('hidden');

    console.log("Sending /api/create...");
    const createRes = await fetch('/api/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tickets: parsed.tickets, project_key: projectKey, dedupe: true })
    });
    const created = await createRes.json();
    console.log("Create response:", created);

    if (!createRes.ok) throw new Error(created.detail || "Create failed.");

    const rl = $('#resultsList');
    rl.innerHTML = '';
    created.results.forEach((r) => {
      const li = document.createElement('li');
      if (r.createdKey && r.url) {
        li.innerHTML = `✅ <a href="${r.url}" target="_blank">${r.createdKey}</a> — ${r.requested.title}`;
      } else {
        li.innerHTML = `⚠️ Skipped: ${r.requested.title} (${r.skippedReason || 'unknown error'})`;
      }
      rl.appendChild(li);
    });
    $('#results').classList.remove('hidden');

  } catch (err) {
    console.error(err);
    alert(err.message || String(err));
  } finally {
    btn.disabled = false;
    btn.textContent = original;
  }
}

document.addEventListener('DOMContentLoaded', () => {
  console.log("DOM ready");
  $('#generateBtn').addEventListener('click', generateAndCreate);
});
