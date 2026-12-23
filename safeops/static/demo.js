'use strict';

const el = id => document.getElementById(id);

const asyncRequest = async (path, method = "GET", body = undefined) => {
    const token = el('token').value.trim();
    if (!token) throw new Error('Token is required');
    const response = await fetch(path, {
        method,
        credentials: "omit",
        headers: {
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json"
        },
        ...(body === undefined ? {} : { body: JSON.stringify(body) })
    });
    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }
    return await response.json();
};

async function investigateClick() {
  // Clear input and output elements
  el('proposal-id').value = '';
  el('digest').value = '';
  el("proposal").textContent = '';
  el("output").textContent = '';

  // Get query value from input
  const query = el('query').value;

  try {
    // Send POST request to /investigate with query
    const result = await asyncRequest('/investigate', 'POST', { query });

    // Render result JSON in output
    el("output").textContent = JSON.stringify(result, null, 2);

    // Check if proposal exists in result
    if (result.proposal) {
      // Assign proposal-id and digest values
      el('proposal-id').value = result.proposal.id;
      el('digest').value = result.proposal.digest;

      // Render proposal in proposal element
      el("proposal").textContent = JSON.stringify(result.proposal, null, 2);
    }
  } catch (error) {
    // Handle error and display error message
    el("output").textContent = error.message;
  }
}

const inspectClick = async () => {
    try {
        const id = el('proposal-id').value;
        if (!/^[a-f0-9]{32}$/.test(id)) {
            el('output').textContent = 'Invalid proposal ID';
            return;
        }
        const proposal = await asyncRequest(`/proposals/${id}`, 'GET');
        el('proposal').textContent = JSON.stringify(proposal, null, 2);
        el('digest').value = proposal.digest;
    } catch (error) {
        el('output').textContent = error.message;
    }
};

const approveClick = async () => {
    try {
        const id = el('proposal-id').value;
        const digest = el('digest').value;
        if (!/^[a-f0-9]{32}$/.test(id) || !/^[a-f0-9]{64}$/.test(digest)) {
            el('output').textContent = 'Invalid proposal ID or digest';
            return;
        }
        if (!confirm('Are you sure you want to approve this proposal?')) return;
        await asyncRequest(`/approvals/${id}`, 'POST', { digest });
        el('output').textContent = 'Proposal approved';
    } catch (error) {
        el('output').textContent = error.message;
    }
};

const auditClick = async () => {
    try {
        const audit = await asyncRequest('/audit', 'GET');
        el('audit-output').textContent = JSON.stringify(audit, null, 2);
    } catch (error) {
        el('output').textContent = error.message;
    }
};

const ticketClick = async () => {
    try {
        const id = el('ticket-id').value;
        if (!/^T-[0-9]{3}$/.test(id)) {
            el('output').textContent = 'Invalid ticket ID';
            return;
        }
        const ticket = await asyncRequest(`/tickets/${id}`, 'GET');
        el('output').textContent = JSON.stringify(ticket, null, 2);
    } catch (error) {
        el('output').textContent = error.message;
    }
};

el('investigate').addEventListener('click', investigateClick);
el('inspect').addEventListener('click', inspectClick);
el('approve').addEventListener('click', approveClick);
el('audit').addEventListener('click', auditClick);
el('ticket').addEventListener('click', ticketClick);
