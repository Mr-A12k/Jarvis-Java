import { useEffect, useState } from 'react';
import { apiHeaders } from '@/api';

type Props = { token: string; command: string };
export default function MailReview({ token, command }: Props) {
  const [to, setTo] = useState('');
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState(command);
  const [status, setStatus] = useState('');
  const [approved, setApproved] = useState(false);

  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const channel = new BroadcastChannel("jarvis-gmail");
    channel.onmessage = async ({data}) => {
      setApproved(false);
      const response = await fetch("/api/v1/mail/callback", {
        method: "POST", headers: {...apiHeaders(token), "Content-Type": "application/json"},
        body: JSON.stringify(data),
      }).catch(() => null);
      setStatus(response?.ok ? "Gmail connected" : "Connection failed. Retry Gmail sign-in.");
    };
    return () => channel.close();
  }, [token]);
  async function connect() {
    const popup = window.open("about:blank", "_blank");
    if (!popup) return setStatus("Allow the sign-in popup and retry.");
    popup.opener = null;
    setApproved(false);
    try {
      const response = await fetch("/api/v1/mail/connect", {
        method: "POST", headers: {...apiHeaders(token), "Content-Type": "application/json"},
        body: JSON.stringify({origin: location.origin}),
      });
      if (!response.ok) throw new Error();
      popup.location.replace((await response.json()).url);
    } catch {
      popup.close();
      setStatus("Configure the Gmail desktop OAuth client and open JARVIS on 127.0.0.1.");
    }
  }
  function changed(fn: (s: string) => void, value: string) { fn(value); setStatus(''); setApproved(false); }
  async function send() {
    if (busy || !approved) return;
    setBusy(true);
    setStatus('Preparing exact draft for approval…');
    try {
      const base = { ...apiHeaders(token), 'Content-Type': 'application/json' };
      const issued = await fetch('/api/v1/mail/approve', { method: 'POST', headers: base, body: JSON.stringify({ to, subject, body }) });
      const approval = await issued.json();
      if (!issued.ok) throw new Error(approval.message || approval.detail || 'Could not approve draft');
      
      setStatus('Sending approved draft…');
      const response = await fetch('/api/v1/mail/send', { method: 'POST', headers: { ...base, 'X-Mail-Approval': 'approved' }, body: JSON.stringify({ draft: { to, subject, body }, draftId: approval.draftId }) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message || result.detail || 'Send failed');
      setStatus(`Sent (message ${result.messageId})`);
    } catch (e) { setStatus(e instanceof Error ? e.message : 'Send failed'); } finally { setApproved(false); setBusy(false); }
  }
  return <section className="mail-review" aria-label="Review email draft">
    <h3>Review email</h3>
    <fieldset disabled={busy || status.startsWith('Sent')}>
    <button type="button" onClick={connect}>Connect Gmail</button>
    <label>To<input type="email" value={to} onChange={e => changed(setTo,e.target.value)} /></label>
    <label>Subject<input value={subject} onChange={e => changed(setSubject,e.target.value)} /></label>
    <label>Message<textarea rows={8} value={body} onChange={e => changed(setBody,e.target.value)} /></label>
    <label className="mail-review__approval"><input type="checkbox" checked={approved} onChange={e => {setApproved(e.target.checked);setStatus('');}} /> I approve sending this exact email</label>
    <button disabled={!approved || !to || !subject || !body || busy || status.startsWith('Sent')} onClick={send}>{busy ? 'Sending…' : 'Send email'}</button>
    </fieldset>
    {status && <p role="status">{status}</p>}
  </section>;
}
