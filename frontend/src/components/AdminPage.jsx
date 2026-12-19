import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Building2,
  ClipboardList,
  FileText,
  KeyRound,
  LayoutDashboard,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
  Users,
  X,
} from "lucide-react";

import { adminAPI } from "../services/api";
import UsersPage from "./UsersPage";
import DocumentsPage from "./DocumentsPage";
import "./AdminPage.css";

const TABS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "users", label: "Users", icon: Users },
  { id: "departments", label: "Departments", icon: Building2 },
  { id: "roles", label: "Roles & Permissions", icon: KeyRound },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "audit", label: "Audit Logs", icon: ClipboardList },
];

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "-" : date.toLocaleString();
}

function Feedback({ error, success, onClear }) {
  if (!error && !success) return null;

  return (
    <div
      className={`admin-alert ${error ? "error" : "success"}`}
      role={error ? "alert" : "status"}
    >
      <span>{error || success}</span>
      <button type="button" onClick={onClear} aria-label="Dismiss message">
        <X size={14} />
      </button>
    </div>
  );
}

/* ------------------------------------------------------------ Overview */
function OverviewTab({ active }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      setData(await adminAPI.overview());
    } catch (err) {
      setError(err.message || "Unable to load the system overview.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (active) load();
  }, [active, load]);

  const health = data?.health || {};
  const labels = {
    database: "PostgreSQL database",
    qdrant: "Qdrant vector database",
    ollama: "Ollama language model",
    storage: "Document storage",
  };

  return (
    <div className="admin-tab">
      <div className="admin-tab-heading">
        <div>
          <h2>System overview</h2>
          <p>Live status of users, documents and platform services.</p>
        </div>
        <button
          type="button"
          className="admin-button"
          onClick={load}
          disabled={loading}
        >
          <RefreshCw size={15} /> {loading ? "Checking..." : "Refresh"}
        </button>
      </div>

      <Feedback error={error} onClear={() => setError("")} />

      {data && (
        <>
          <div className="admin-cards">
            <article className="admin-card">
              <span>Users</span>
              <strong>{data.users.total}</strong>
              <small>
                {data.users.active} active · {data.users.inactive} inactive
              </small>
            </article>
            <article className="admin-card">
              <span>Departments</span>
              <strong>{data.departments}</strong>
              <small>Configured in the platform</small>
            </article>
            <article className="admin-card">
              <span>Documents</span>
              <strong>{data.documents.total}</strong>
              <small>
                {data.documents.company} company-wide ·{" "}
                {data.documents.department} department
              </small>
            </article>
            <article className="admin-card">
              <span>Audit events</span>
              <strong>{data.audit_events}</strong>
              <small>Recorded security events</small>
            </article>
          </div>

          {data.documents.unassigned > 0 && (
            <div className="admin-alert warning" role="status">
              <span>
                {data.documents.unassigned} document(s) have no access level
                and are visible to Admins only. Open the Documents tab and
                choose Company-wide or a department for each one.
              </span>
            </div>
          )}

          <div className="admin-panel">
            <h3>
              <Activity size={16} /> Health status
            </h3>
            {Object.keys(labels).map((key) => {
              const item = health[key];
              return (
                <div className="health-row" key={key}>
                  <div>
                    <strong>{labels[key]}</strong>
                    <small>{item?.detail || "No data"}</small>
                  </div>
                  <span className={`health-badge ${item?.status || "down"}`}>
                    {item?.status === "ok"
                      ? "Healthy"
                      : item?.status === "degraded"
                        ? "Degraded"
                        : "Unavailable"}
                  </span>
                </div>
              );
            })}
          </div>

          <div className="admin-panel">
            <h3>
              <Users size={16} /> Users by role
            </h3>
            <div className="role-chips">
              {Object.entries(data.users.by_role).map(([role, count]) => (
                <span className="role-chip" key={role}>
                  {role}: <strong>{count}</strong>
                </span>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

/* --------------------------------------------------------- Departments */
function DepartmentsTab({ active }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [editing, setEditing] = useState(null); // null | {id?, name, description}
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      setItems(await adminAPI.departments());
    } catch (err) {
      setError(err.message || "Unable to load departments.");
    }
  }, []);

  useEffect(() => {
    if (active) load();
  }, [active, load]);

  async function save(event) {
    event.preventDefault();
    setSaving(true);
    setError("");

    const payload = {
      name: editing.name.trim(),
      description: editing.description?.trim() || null,
    };

    try {
      if (editing.id) {
        await adminAPI.updateDepartment(editing.id, payload);
        setSuccess("Department updated.");
      } else {
        await adminAPI.createDepartment(payload);
        setSuccess("Department created.");
      }
      setEditing(null);
      await load();
    } catch (err) {
      setError(err.message || "Unable to save the department.");
    } finally {
      setSaving(false);
    }
  }

  async function remove(department) {
    if (!window.confirm(`Delete the "${department.name}" department?`)) return;

    setError("");

    try {
      await adminAPI.deleteDepartment(department.id);
      setSuccess("Department deleted.");
      await load();
    } catch (err) {
      setError(err.message || "Unable to delete the department.");
    }
  }

  return (
    <div className="admin-tab">
      <div className="admin-tab-heading">
        <div>
          <h2>Departments</h2>
          <p>Departments control who can read department-specific documents.</p>
        </div>
        <button
          type="button"
          className="admin-button primary"
          onClick={() => setEditing({ name: "", description: "" })}
        >
          <Plus size={15} /> New department
        </button>
      </div>

      <Feedback
        error={error}
        success={success}
        onClear={() => {
          setError("");
          setSuccess("");
        }}
      />

      {editing && (
        <form className="admin-panel admin-form" onSubmit={save}>
          <h3>{editing.id ? "Edit department" : "New department"}</h3>
          <label>
            Name
            <input
              value={editing.name}
              onChange={(e) => setEditing({ ...editing, name: e.target.value })}
              minLength={2}
              maxLength={100}
              required
            />
          </label>
          <label>
            Description
            <input
              value={editing.description || ""}
              onChange={(e) =>
                setEditing({ ...editing, description: e.target.value })
              }
              maxLength={255}
            />
          </label>
          <div className="admin-form-actions">
            <button
              type="button"
              className="admin-button"
              onClick={() => setEditing(null)}
              disabled={saving}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="admin-button primary"
              disabled={saving}
            >
              {saving ? "Saving..." : "Save"}
            </button>
          </div>
        </form>
      )}

      <div className="admin-table-wrap">
        <table className="admin-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Description</th>
              <th>Users</th>
              <th>Documents</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.length === 0 && (
              <tr>
                <td colSpan={5}>No departments yet.</td>
              </tr>
            )}
            {items.map((department) => (
              <tr key={department.id}>
                <td>
                  <strong>{department.name}</strong>
                </td>
                <td>{department.description || "-"}</td>
                <td>{department.user_count}</td>
                <td>{department.document_count}</td>
                <td>
                  <div className="admin-row-actions">
                    <button
                      type="button"
                      title="Edit"
                      aria-label={`Edit ${department.name}`}
                      onClick={() => setEditing({ ...department })}
                    >
                      <Pencil size={15} />
                    </button>
                    <button
                      type="button"
                      title="Delete"
                      aria-label={`Delete ${department.name}`}
                      onClick={() => remove(department)}
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ------------------------------------------------- Roles & Permissions */
function RolesTab({ active }) {
  const [data, setData] = useState({ roles: [], permissions: [] });
  const [selection, setSelection] = useState({});
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [savingId, setSavingId] = useState(null);

  const load = useCallback(async () => {
    try {
      const result = await adminAPI.roles();
      setData(result);
      setSelection(
        Object.fromEntries(
          result.roles.map((role) => [role.id, new Set(role.permission_ids)])
        )
      );
    } catch (err) {
      setError(err.message || "Unable to load roles.");
    }
  }, []);

  useEffect(() => {
    if (active) load();
  }, [active, load]);

  function toggle(roleId, permissionId) {
    setSelection((current) => {
      const next = new Set(current[roleId]);
      if (next.has(permissionId)) next.delete(permissionId);
      else next.add(permissionId);
      return { ...current, [roleId]: next };
    });
  }

  async function save(role) {
    setSavingId(role.id);
    setError("");
    setSuccess("");

    try {
      await adminAPI.setRolePermissions(role.id, [...selection[role.id]]);
      setSuccess(`Permissions saved for the ${role.name} role.`);
      await load();
    } catch (err) {
      setError(err.message || "Unable to save permissions.");
    } finally {
      setSavingId(null);
    }
  }

  return (
    <div className="admin-tab">
      <div className="admin-tab-heading">
        <div>
          <h2>Roles &amp; permissions</h2>
          <p>
            Choose what each role can do. Changes apply the next time a user
            signs in or reloads the page.
          </p>
        </div>
      </div>

      <Feedback
        error={error}
        success={success}
        onClear={() => {
          setError("");
          setSuccess("");
        }}
      />

      <div className="role-grid">
        {data.roles.map((role) => {
          const isAdminRole = role.name.toLowerCase() === "admin";
          const selected = selection[role.id] || new Set();
          const changed =
            selected.size !== role.permission_ids.length ||
            role.permission_ids.some((id) => !selected.has(id));

          return (
            <section className="admin-panel role-card" key={role.id}>
              <div className="role-card-head">
                <div>
                  <h3>{role.name}</h3>
                  <small>
                    {role.description || "No description"} · {role.user_count}{" "}
                    user(s)
                  </small>
                </div>
                <button
                  type="button"
                  className="admin-button primary"
                  disabled={!changed || savingId === role.id}
                  onClick={() => save(role)}
                >
                  {savingId === role.id ? "Saving..." : "Save"}
                </button>
              </div>

              {data.permissions.map((permission) => (
                <label className="permission-row" key={permission.id}>
                  <input
                    type="checkbox"
                    checked={selected.has(permission.id)}
                    onChange={() => toggle(role.id, permission.id)}
                  />
                  <span>
                    <strong>{permission.name}</strong>
                    <small>{permission.description || ""}</small>
                  </span>
                </label>
              ))}

              {isAdminRole && (
                <p className="admin-note">
                  Core administrator permissions are protected and cannot be
                  removed.
                </p>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}

/* ----------------------------------------------------------- Audit logs */
function AuditTab({ active }) {
  const PAGE = 25;
  const [logs, setLogs] = useState({ total: 0, items: [], actions: [] });
  const [offset, setOffset] = useState(0);
  const [action, setAction] = useState("");
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      setLogs(
        await adminAPI.auditLogs({
          limit: PAGE,
          offset,
          action,
          search: appliedSearch,
        })
      );
    } catch (err) {
      setError(err.message || "Unable to load audit logs.");
    } finally {
      setLoading(false);
    }
  }, [offset, action, appliedSearch]);

  useEffect(() => {
    if (active) load();
  }, [active, load]);

  return (
    <div className="admin-tab">
      <div className="admin-tab-heading">
        <div>
          <h2>Audit logs</h2>
          <p>Logins, document changes, user and permission updates, reports.</p>
        </div>
        <button
          type="button"
          className="admin-button"
          onClick={load}
          disabled={loading}
        >
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      <Feedback error={error} onClear={() => setError("")} />

      <form
        className="audit-filters"
        onSubmit={(event) => {
          event.preventDefault();
          setOffset(0);
          setAppliedSearch(search.trim());
        }}
      >
        <select
          value={action}
          aria-label="Filter by action"
          onChange={(event) => {
            setOffset(0);
            setAction(event.target.value);
          }}
        >
          <option value="">All actions</option>
          {logs.actions.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search user email or details..."
          aria-label="Search audit logs"
        />
        <button type="submit" className="admin-button">
          Search
        </button>
      </form>

      <div className="admin-table-wrap">
        <table className="admin-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>User</th>
              <th>Action</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {logs.items.length === 0 && (
              <tr>
                <td colSpan={4}>{loading ? "Loading..." : "No events found."}</td>
              </tr>
            )}
            {logs.items.map((item) => (
              <tr key={item.id}>
                <td className="nowrap">{formatDate(item.created_at)}</td>
                <td>{item.actor_email || "-"}</td>
                <td>
                  <span className="action-chip">{item.action}</span>
                </td>
                <td className="details-cell">{item.details || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="audit-pager">
        <span>
          {logs.total === 0
            ? "0 events"
            : `${offset + 1}-${Math.min(offset + PAGE, logs.total)} of ${logs.total}`}
        </span>
        <div>
          <button
            type="button"
            className="admin-button"
            disabled={offset === 0 || loading}
            onClick={() => setOffset(Math.max(0, offset - PAGE))}
          >
            Previous
          </button>
          <button
            type="button"
            className="admin-button"
            disabled={offset + PAGE >= logs.total || loading}
            onClick={() => setOffset(offset + PAGE)}
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------ Container */
export default function AdminPage({ currentUser, isActive }) {
  const [tab, setTab] = useState("overview");

  // Defence in depth: the server enforces this too.
  if ((currentUser?.role || "").toLowerCase() !== "admin") {
    return (
      <section className="admin-page">
        <div className="admin-alert error" role="alert">
          Administrator access is required to view this page.
        </div>
      </section>
    );
  }

  return (
    <section className="admin-page" aria-labelledby="admin-title">
      <div className="admin-heading">
        <p className="eyebrow">ADMINISTRATION</p>
        <h1 id="admin-title">Administration Dashboard</h1>
        <p>Manage users, departments, permissions, documents and monitor the platform.</p>
      </div>

      <div className="admin-tabs" role="tablist" aria-label="Administration sections">
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={tab === item.id}
            className={`admin-tab-button ${tab === item.id ? "active" : ""}`}
            onClick={() => setTab(item.id)}
          >
            <item.icon size={16} />
            {item.label}
          </button>
        ))}
      </div>

      <div role="tabpanel">
        {tab === "overview" && <OverviewTab active={isActive} />}
        {tab === "users" && (
          <UsersPage isActive={isActive} currentUser={currentUser} />
        )}
        {tab === "departments" && <DepartmentsTab active={isActive} />}
        {tab === "roles" && <RolesTab active={isActive} />}
        {tab === "documents" && (
          <DocumentsPage user={currentUser} isActive={isActive} />
        )}
        {tab === "audit" && <AuditTab active={isActive} />}
      </div>
    </section>
  );
}
