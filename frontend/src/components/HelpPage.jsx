import { useEffect, useState } from "react";
import {
  BookOpen,
  FileSearch,
  LifeBuoy,
  LockKeyhole,
  MessageSquare,
  Send,
} from "lucide-react";

import { supportAPI } from "../services/api";
import "./HelpPage.css";

const CATEGORIES = [
  { value: "login", label: "Login or account" },
  { value: "permissions", label: "Permissions / access" },
  { value: "documents", label: "Documents" },
  { value: "chat", label: "AI chat answers" },
  { value: "other", label: "Something else" },
];

const TROUBLESHOOTING = [
  {
    q: "I cannot sign in",
    a: "Use your company email address and check your password. Passwords are case-sensitive. If your account was deactivated you will see \"Account is inactive\" - contact an administrator. After a password reset, sign in with the new password.",
  },
  {
    q: "The assistant says it could not find the information",
    a: "The answer may not exist in documents you can access. Try different keywords (for example \"annual leave\" instead of \"vacation\"), ask a shorter, more specific question, and check the Documents page to confirm the policy has been uploaded. Documents that are department-specific are visible only to that department.",
  },
  {
    q: "I cannot see a document my colleague can see",
    a: "Documents are either Company-wide or limited to one department. If it belongs to another department you will not see it. If you think you should have access, ask an administrator to check your department assignment.",
  },
  {
    q: "A menu item is missing (Documents, Administration...)",
    a: "Menu items depend on your role and permissions. Employees do not see Administration. If something you need is missing, use Report an issue below.",
  },
  {
    q: "I cannot upload a document",
    a: "Only roles with upload permission can upload. Allowed formats are PDF, DOCX, TXT, XLSX and CSV up to 10 MB. Department users upload to their own department; company-wide uploads are done by administrators.",
  },
  {
    q: "My session ended unexpectedly",
    a: "Sessions expire for security. Sign in again. If it keeps happening, report it below.",
  },
];

function Section({ icon: Icon, title, children }) {
  return (
    <section className="help-section">
      <h2>
        <Icon size={18} /> {title}
      </h2>
      {children}
    </section>
  );
}

export default function HelpPage({ user, isActive }) {
  const [contacts, setContacts] = useState([]);
  const [category, setCategory] = useState("other");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const canChat = (user?.permissions || []).includes("chat:use");

  useEffect(() => {
    if (!isActive) return;

    let cancelled = false;

    supportAPI
      .contacts()
      .then((data) => {
        if (!cancelled) setContacts(data);
      })
      .catch(() => {
        if (!cancelled) setContacts([]);
      });

    return () => {
      cancelled = true;
    };
  }, [isActive]);

  async function submit(event) {
    event.preventDefault();
    setSending(true);
    setError("");
    setSuccess("");

    try {
      const result = await supportAPI.report(category, message.trim());
      setSuccess(result.message || "Your report was sent.");
      setMessage("");
    } catch (err) {
      setError(err.message || "Unable to send your report.");
    } finally {
      setSending(false);
    }
  }

  if (!isActive) return null;

  return (
    <section className="help-page" aria-labelledby="help-title">
      <div className="help-heading">
        <p className="eyebrow">HELP CENTER</p>
        <h1 id="help-title">How can we help?</h1>
        <p>
          Guides for using KnowledgeAI, plus a way to reach an administrator.
        </p>
      </div>

      <Section icon={BookOpen} title="Using the application">
        <ol>
          <li>
            <strong>Dashboard</strong> shows what you can do with your account.
          </li>
          <li>
            <strong>AI Knowledge Chat</strong> answers questions from company
            documents you are allowed to read.
          </li>
          <li>
            <strong>Documents</strong> lists those documents, who can access
            them, and (with permission) lets you upload or remove files.
          </li>
          <li>
            Your name and role are in the bottom-left corner. Use{" "}
            <em>Sign out</em> there when you finish, especially on shared
            computers.
          </li>
        </ol>
      </Section>

      <Section icon={MessageSquare} title="How to ask good questions">
        <ul>
          <li>Ask one clear question at a time, for example: <em>"How many paid leave days do employees get per year?"</em></li>
          <li>Use the words your policies use (leave, remote work, reimbursement).</li>
          <li>For follow-ups, just continue the conversation - the assistant remembers recent messages. Start <em>+ New conversation</em> when you change topic.</li>
          <li>If the answer is "I could not find this information in the available documents", rephrase it, or the document may not be uploaded or shared with you.</li>
          {!canChat && (
            <li>
              <strong>Note:</strong> your account does not currently have chat
              access. Contact an administrator.
            </li>
          )}
        </ul>
      </Section>

      <Section icon={FileSearch} title="Understanding document sources">
        <p>
          Under each document-based answer, choose <strong>View sources</strong> to see which files the answer came from. Always check important decisions against the original document.
        </p>
        <ul>
          <li><strong>Company-wide</strong> documents are available to every employee.</li>
          <li><strong>Department</strong> documents are available only to that department and administrators.</li>
          <li>AI answers can contain mistakes - sources let you verify them.</li>
        </ul>
      </Section>

      <Section icon={LockKeyhole} title="Login and permission troubleshooting">
        <div className="faq-list">
          {TROUBLESHOOTING.map((item) => (
            <details key={item.q}>
              <summary>{item.q}</summary>
              <p>{item.a}</p>
            </details>
          ))}
        </div>
      </Section>

      <Section icon={LifeBuoy} title="Contact an administrator / Report an issue">
        <div className="help-contact-grid">
          <div>
            <h3>Administrators</h3>
            {contacts.length === 0 ? (
              <p className="help-muted">No administrator contacts are available.</p>
            ) : (
              <ul className="contact-list">
                {contacts.map((contact) => (
                  <li key={contact.email}>
                    <strong>{contact.full_name}</strong>
                    <a href={`mailto:${contact.email}`}>{contact.email}</a>
                  </li>
                ))}
              </ul>
            )}
            <p className="help-muted">
              You are signed in as {user?.email}
              {user?.department_name ? ` (${user.department_name})` : ""}.
            </p>
          </div>

          <form onSubmit={submit} className="help-form">
            <h3>Report an issue</h3>

            <label>
              Topic
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                {CATEGORIES.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
            </label>

            <label>
              What happened?
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                minLength={10}
                maxLength={1000}
                rows={4}
                placeholder="Describe the problem. Never include passwords."
                required
              />
            </label>

            <small className="help-muted">{message.length}/1000</small>

            {error && <div className="help-alert error" role="alert">{error}</div>}
            {success && <div className="help-alert success" role="status">{success}</div>}

            <button
              type="submit"
              className="primary-button help-submit"
              disabled={sending || message.trim().length < 10}
            >
              <Send size={14} /> {sending ? "Sending..." : "Send report"}
            </button>
          </form>
        </div>
      </Section>
    </section>
  );
}
