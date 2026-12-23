
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Search,
  Users,
  UserCheck,
  UserX,
  ShieldCheck,
  Pencil,
  KeyRound,
  X,
  RefreshCw,
} from "lucide-react";
import { usersAPI } from "../services/api";
import "./UsersPage.css";

export default function UsersPage({ isActive, currentUser }) {
  const [users, setUsers] = useState([]);
  const [options, setOptions] = useState({ roles: [], departments: [] });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selectedUser, setSelectedUser] = useState(null);
  const [modalType, setModalType] = useState("");
  const [saving, setSaving] = useState(false);

  const [roleId, setRoleId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [accountIsActive, setAccountIsActive] = useState(true);
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      setUsers(await usersAPI.list());
      try {
        setOptions(await usersAPI.options());
      } catch {
        setOptions({ roles: [], departments: [] });
        setError("User accounts loaded, but editing options are unavailable. Refresh to retry.");
      }
    } catch (err) {
      setError(err.message || "Unable to load users.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isActive) loadData();
  }, [isActive, loadData]);

  const filteredUsers = useMemo(() => {
    const term = search.trim().toLowerCase();

    return users.filter(
      (user) =>
        (!roleFilter || user.role === roleFilter) &&
        (!statusFilter || user.is_active === (statusFilter === "active")) &&
        (!term || [user.full_name, user.email, user.role, user.department_name]
          .some((value) => (value || "").toLowerCase().includes(term)))
    );
  }, [users, search, roleFilter, statusFilter]);

  const roles = useMemo(
    () => [...new Set(users.map((user) => user.role).filter(Boolean))].sort(),
    [users]
  );

  const activeCount = users.filter((user) => user.is_active).length;
  const inactiveCount = users.length - activeCount;
  const adminCount = users.filter(
    (user) => user.role.toLowerCase() === "admin"
  ).length;

  function openEdit(user) {
    setSelectedUser(user);
    setRoleId(
      String(options.roles.find(
        (role) => role.name.toLowerCase() === user.role.toLowerCase()
      )?.id || "")
    );
    setDepartmentId(
      user.department_id == null ? "" : String(user.department_id)
    );
    setAccountIsActive(user.is_active);
    setModalType("edit");
    setError("");
    setSuccess("");
  }

  function openReset(user) {
    setSelectedUser(user);
    setNewPassword("");
    setConfirmPassword("");
    setModalType("reset");
    setError("");
    setSuccess("");
  }

  function closeModal() {
    if (saving) return;
    setSelectedUser(null);
    setModalType("");
    setNewPassword("");
    setConfirmPassword("");
  }

  async function handleUpdate(event) {
    event.preventDefault();

    if (!selectedUser) return;

    const updates = {};

    const currentRoleId = Number(
      options.roles.find(
        (role) =>
          role.name.toLowerCase() ===
          selectedUser.role.toLowerCase()
      )?.id || 0
    );

    // Do not send role_id for the currently logged-in Admin.
    if (
      selectedUser.id !== currentUser?.id &&
      Number(roleId) !== currentRoleId
    ) {
      updates.role_id = Number(roleId);
    }

    const currentDepartmentId =
      selectedUser.department_id == null
        ? ""
        : String(selectedUser.department_id);

    if (departmentId !== currentDepartmentId) {
      updates.department_id =
        departmentId === "" ? null : Number(departmentId);
    }

    if (accountIsActive !== selectedUser.is_active) {
      updates.is_active = accountIsActive;
    }

    if (Object.keys(updates).length === 0) {
      setError("No changes detected.");
      return;
    }

    setSaving(true);
    setError("");

    try {
      await usersAPI.update(selectedUser.id, updates);

      setSuccess(
        `${selectedUser.full_name}'s account was updated.`
      );

      setModalType("");
      setSelectedUser(null);

      await loadData();

    } catch (err) {
      setError(err.message || "Unable to update user.");

    } finally {
      setSaving(false);
    }
  }
  async function handleResetPassword(event) {
    event.preventDefault();

    if (newPassword.length < 12 || newPassword.length > 128) {
      setError("Password must contain 12 to 128 characters.");
      return;
    }

    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSaving(true);
    setError("");

    try {
      await usersAPI.resetPassword(selectedUser.id, newPassword);
      setSuccess(`Password reset successfully for ${selectedUser.email}.`);
      setModalType("");
      setSelectedUser(null);
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      setError(err.message || "Unable to reset password.");
    } finally {
      setSaving(false);
    }
  }

  if (!isActive) return null;

  return (
    <section className="users-page">
      <div className="users-heading">
        <div>
          <p className="eyebrow">ADMINISTRATION</p>
          <h1>User Management</h1>
          <p>Manage user accounts, roles and department access.</p>
        </div>

        <button
          className="users-refresh-button"
          onClick={loadData}
          disabled={loading}
          type="button"
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && !modalType && (
        <div className="users-alert error" role="alert">{error}</div>
      )}

      {success && (
        <div className="users-alert success" role="status">
          {success}
          <button onClick={() => setSuccess("")} aria-label="Dismiss message">
            <X size={15} />
          </button>
        </div>
      )}

      <div className="users-stats">
        <article className="users-stat-card">
          <span className="users-stat-icon blue"><Users size={19} /></span>
          <div><span>Total users</span><strong>{users.length}</strong></div>
        </article>

        <article className="users-stat-card">
          <span className="users-stat-icon green"><UserCheck size={19} /></span>
          <div><span>Active users</span><strong>{activeCount}</strong></div>
        </article>

        <article className="users-stat-card">
          <span className="users-stat-icon yellow"><UserX size={19} /></span>
          <div><span>Inactive users</span><strong>{inactiveCount}</strong></div>
        </article>

        <article className="users-stat-card">
          <span className="users-stat-icon purple"><ShieldCheck size={19} /></span>
          <div><span>Administrators</span><strong>{adminCount}</strong></div>
        </article>
      </div>

      <div className="users-table-panel">
        <div className="users-table-heading">
          <div>
            <h2>All users</h2>
            <p>{filteredUsers.length} account(s) found</p>
          </div>

          <div className="users-filters">
          <div className="users-search">
            <Search size={17} />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search name, email, role..."
              aria-label="Search users"
            />
          </div>
          <select aria-label="Filter by role" value={roleFilter} onChange={(event) => setRoleFilter(event.target.value)}>
            <option value="">All roles</option>
            {roles.map((role) => <option key={role} value={role}>{role}</option>)}
          </select>
          <select aria-label="Filter by status" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
            <option value="">All statuses</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
          </select>
          </div>
        </div>

        {loading ? (
          <div className="users-empty">Loading users...</div>
        ) : error && users.length === 0 ? (
          <div className="users-empty">Unable to load user accounts.</div>
        ) : filteredUsers.length === 0 ? (
          <div className="users-empty">{users.length ? "No matching users found." : "No user accounts yet."}</div>
        ) : (
          <div className="users-table-wrap">
            <table className="users-table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Department</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredUsers.map((user) => (
                  <tr key={user.id}>
                    <td>
                      <div className="users-identity">
                        <span className="users-avatar">
                          {user.full_name?.charAt(0).toUpperCase() || "U"}
                        </span>
                        <div>
                          <strong>{user.full_name}</strong>
                          <span>{user.email}</span>
                        </div>
                      </div>
                    </td>
                    <td>
                      <span className={`role-label ${user.role.toLowerCase()}`}>
                        {user.role}
                      </span>
                    </td>
                    <td>{user.department_name || "Unassigned"}</td>
                    <td>
                      <span className={`user-status ${user.is_active ? "active" : "inactive"}`}>
                        {user.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td>
                      <div className="users-actions">
                        <button
                          type="button"
                          title="Edit user"
                          aria-label={`Edit ${user.full_name}`}
                          onClick={() => openEdit(user)}
                        >
                          <Pencil size={16} />
                        </button>
                        <button
                          type="button"
                          title="Reset password"
                          aria-label={`Reset password for ${user.full_name}`}
                          onClick={() => openReset(user)}
                        >
                          <KeyRound size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modalType && selectedUser && (
        <div className="users-modal-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget) closeModal();
        }}>
          <section
            className="users-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="users-modal-title"
          >
            <div className="users-modal-heading">
              <div>
                <h2 id="users-modal-title">
                  {modalType === "edit" ? "Edit user" : "Reset password"}
                </h2>
                <p>{selectedUser.full_name} · {selectedUser.email}</p>
              </div>
              <button type="button" onClick={closeModal} disabled={saving} aria-label="Close">
                <X size={19} />
              </button>
            </div>

            {error && <div className="users-alert error" role="alert">{error}</div>}

            {modalType === "edit" ? (
              <form onSubmit={handleUpdate}>
                <label>
                  Role
                  <select
                    value={roleId}
                    onChange={(event) => setRoleId(event.target.value)}
                    disabled={selectedUser.id === currentUser?.id}
                    required
                  >
                    <option value="">Select role</option>
                    {options.roles.map((role) => (
                      <option key={role.id} value={role.id}>{role.name}</option>
                    ))}
                  </select>
                </label>

                <label>
                  Department
                  <select
                    value={departmentId}
                    onChange={(event) => setDepartmentId(event.target.value)}
                  >
                    <option value="">Unassigned</option>
                    {options.departments.map((department) => (
                      <option key={department.id} value={department.id}>
                        {department.name}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="users-checkbox-label">
                  <input
                    type="checkbox"
                    checked={accountIsActive}
                    onChange={(event) => setAccountIsActive(event.target.checked)}
                    disabled={selectedUser.id === currentUser?.id}
                  />
                  Account active
                </label>

                {selectedUser.id === currentUser?.id && (
                  <p className="users-form-note">
                    You can update your own department, but your role and
                    active status are locked to prevent losing admin access.
                  </p>
                )}

                <div className="users-modal-actions">
                  <button type="button" className="secondary-button" onClick={closeModal} disabled={saving}>
                    Cancel
                  </button>
                  <button type="submit" className="primary-button" disabled={saving || !roleId}>
                    {saving ? "Saving..." : "Save changes"}
                  </button>
                </div>
              </form>
            ) : (
              <form onSubmit={handleResetPassword}>
                <label>
                  New password
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(event) => setNewPassword(event.target.value)}
                    minLength={12}
                    maxLength={128}
                    autoComplete="new-password"
                    required
                  />
                </label>

                <label>
                  Confirm new password
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    minLength={12}
                    maxLength={128}
                    autoComplete="new-password"
                    required
                  />
                </label>

                <p className="users-form-note">
                  Password must be between 12 and 128 characters. The existing password cannot be viewed.
                </p>

                <div className="users-modal-actions">
                  <button type="button" className="secondary-button" onClick={closeModal} disabled={saving}>
                    Cancel
                  </button>
                  <button type="submit" className="primary-button" disabled={saving}>
                    {saving ? "Resetting..." : "Reset password"}
                  </button>
                </div>
              </form>
            )}
          </section>
        </div>
      )}
    </section>
  );
}
