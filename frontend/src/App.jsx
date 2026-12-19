
import { useEffect, useRef, useState } from "react";
import UsersPage from "./components/UsersPage";
import AuthPage from "./components/AuthPage";
import ChatPage from "./components/ChatPage";
import DocumentsPage from "./components/DocumentsPage";
import AdminPage from "./components/AdminPage";
import HelpPage from "./components/HelpPage";

import { authAPI, API_BASE_URL } from "./services/api";

import {
  LayoutDashboard,
  MessageSquare,
  FileText,
  Settings,
  Sparkles,
  ShieldCheck,
  ArrowRight,
  ArrowUp,
  Trash2,
  LogOut,
  ChevronDown,
  ChevronUp,
  Users,
} from "lucide-react";


import "./App.css";

// Sidebar navigation
const navigation = [
  {
    id: "dashboard",
    icon: LayoutDashboard,
    label: "Dashboard",
  },
  {
    id: "chat",
    icon: MessageSquare,
    label: "AI Knowledge Chat",
  },
  {
    id: "documents",
    icon: FileText,
    label: "Documents",
  },
  {
    id: "users",
    icon: Users,
    label: "User Management",
  },
  {
    id: "admin",
    icon: Settings,
    label: "Administration",
  },
];

function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [profileOpen, setProfileOpen] = useState(false);
  const profileButtonRef = useRef(null);

  // User permissions
  const permissions = Array.isArray(user?.permissions)
    ? user.permissions
    : [];

  const canUseChat = permissions.includes("chat:use");

  const canReadDocuments = permissions.includes("document:read");

  const canUploadDocuments = permissions.includes("document:upload");

  const canDeleteDocuments = permissions.includes("document:delete");

  const canManageUsers = permissions.includes("user:manage");

  const isAdmin = (user?.role || "").toLowerCase() === "admin";

  // The Administration panel is for global administrators only; the
  // backend enforces the same rule on every /admin endpoint.
  const canAccessAdministration =
    isAdmin &&
    [
      "user:manage",
      "role:manage",
      "department:manage",
      "audit:read",
    ].some((permission) => permissions.includes(permission));

  // Show only permitted navigation items
  const visibleNavigation = navigation.filter((item) => {
    if (item.id === "users") {
      return canManageUsers;
    }

    if (item.id === "admin") {
      return canAccessAdministration;
    }

    if (item.id === "chat") {
      return canUseChat;
    }

    if (item.id === "documents") {
      return (
        canReadDocuments ||
        canUploadDocuments ||
        canDeleteDocuments
      );
    }

    return true;
  });


  // Close profile menu with Escape and return keyboard focus.
  useEffect(() => {
    if (!profileOpen) return;

    function handleProfileKeyDown(event) {
      if (event.key === "Escape") {
        event.preventDefault();
        setProfileOpen(false);
        profileButtonRef.current?.focus();
      }
    }

    document.addEventListener("keydown", handleProfileKeyDown);

    return () => {
      document.removeEventListener("keydown", handleProfileKeyDown);
    };
  }, [profileOpen]);


  // Backend health check
  useEffect(() => {
    const controller = new AbortController();

    fetch(`${API_BASE_URL}/health`, {
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend connection failed");
        }

        return response.json();
      })
      .then(setHealth)
      .catch((err) => {
        if (err.name !== "AbortError") {
          setError(err.message);
        }
      });

    return () => controller.abort();
  }, []);

  // Restore authenticated session
  useEffect(() => {
    let mounted = true;

    async function restoreSession() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setAuthLoading(false);
        return;
      }

      try {
        const profile = await authAPI.getProfile();

        if (mounted) {
          setUser(profile);
        }
      } catch {
        authAPI.logout();

        if (mounted) {
          setUser(null);
        }
      } finally {
        if (mounted) {
          setAuthLoading(false);
        }
      }
    }

    restoreSession();

    return () => {
      mounted = false;
    };
  }, []);

  // Handle successful login
  const handleLogin = (profile) => {
    setUser(profile);
    setActivePage("dashboard");
    setProfileOpen(false);
  };

  // Handle logout
  const handleLogout = () => {
    authAPI.logout();
    setUser(null);
    setActivePage("dashboard");
    setProfileOpen(false);
  };

  // Current navigation item
  const activeItem =
    activePage === "help"
      ? { id: "help", label: "Help Center" }
      : visibleNavigation.find((item) => item.id === activePage);

  // Authentication loading screen
  if (authLoading) {
    return (
      <div className="auth-loading" role="status" aria-live="polite">
        Loading your workspace...
      </div>
    );
  }

  // Show login/register page when not authenticated
  if (!user) {
    return <AuthPage onLogin={handleLogin} />;
  }

  return (
    <div className="app-shell">
      {/* Sidebar */}
      <aside className="sidebar">
        {/* Brand */}
        <div className="brand">
          <div className="brand-icon">K</div>

          <div>
            <h2>KnowledgeAI</h2>
            <span>Enterprise Platform</span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="nav-section" aria-label="Main navigation">
          <p className="nav-heading">WORKSPACE</p>

          {visibleNavigation.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${
                activePage === item.id ? "active" : ""
              }`}
              aria-current={activePage === item.id ? "page" : undefined}
              onClick={() => {
                setActivePage(item.id);
                setProfileOpen(false);
              }}
            >
              <span className="nav-icon">
                <item.icon
                  size={19}
                  strokeWidth={1.8}
                />
              </span>

              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        {/* Sidebar bottom */}
        <div className="sidebar-bottom">
          {/* Help card */}
          <button
            type="button"
            className={`help-card help-card-button ${
              activePage === "help" ? "active" : ""
            }`}
            aria-current={activePage === "help" ? "page" : undefined}
            onClick={() => {
              setActivePage("help");
              setProfileOpen(false);
            }}
          >
            <div className="help-icon">?</div>

            <strong>Need assistance?</strong>

            <p>
              Open the Help Center: guides, troubleshooting and
              contacting an administrator.
            </p>
          </button>

          {/* User profile menu */}
          <div className="profile-menu-wrap">
            {profileOpen && (
              <div
                className="profile-menu"
                id="profile-menu"
                aria-label="User profile menu"
              >
                <div className="profile-menu-heading">
                  <div className="avatar profile-menu-avatar">
                    {user.full_name?.charAt(0).toUpperCase() || "U"}
                  </div>

                  <div>
                    <strong>
                      {user.full_name || "User"}
                    </strong>

                    <span>{user.email}</span>
                  </div>
                </div>

                <div className="profile-menu-divider" />

                <div className="profile-detail">
                  <span>Account role</span>

                  <strong>
                    {user.role || "Not assigned"}
                  </strong>
                </div>

                <div className="profile-detail">
                  <span>Department</span>

                  <strong>
                    {user.department_name || "Not assigned"}
                  </strong>
                </div>

                <div className="profile-menu-divider" />

                <button
                  type="button"
                  className="profile-logout-button"
                  onClick={handleLogout}
                >
                  <LogOut
                    size={17}
                    strokeWidth={1.8}
                  />

                  Sign out
                </button>
              </div>
            )}

            {/* Profile toggle */}
            <button
              type="button"
              ref={profileButtonRef}
              className="profile profile-trigger"
              onClick={() => setProfileOpen((current) => !current)}
              aria-expanded={profileOpen}
              aria-controls="profile-menu"
              aria-label={
                profileOpen
                  ? "Close user profile menu"
                  : "Open user profile menu"
              }
            >

              <div className="avatar">
                {user.full_name?.charAt(0).toUpperCase() || "U"}
              </div>

              <div className="profile-info">
                <strong>{user.full_name}</strong>
                <span>{user.role}</span>
              </div>

              <span className="profile-chevron">
                {profileOpen ? (
                  <ChevronDown
                    size={16}
                    strokeWidth={1.8}
                  />
                ) : (
                  <ChevronUp
                    size={16}
                    strokeWidth={1.8}
                  />
                )}
              </span>
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <main className="main-area" id="main-content" aria-label="Workspace content">
        {/* Topbar */}
        <header className="topbar">
          <div>
            <span className="breadcrumb">
              Workspace
            </span>

            <span className="breadcrumb-divider">
              /
            </span>

            <strong>
              {activeItem?.label || "Workspace"}
            </strong>
          </div>

          <div className="topbar-right">
            <span className="environment-label">
              LOCAL ENVIRONMENT
            </span>

            <div className="connection-status" role="status" aria-live="polite">
              <span
                className={`status-dot ${
                  health ? "online" : ""
                }`}
              />

              {health
                ? "Backend connected"
                : error
                  ? "Backend offline"
                  : "Connecting..."}
            </div>
          </div>
        </header>

        {/* Page content */}
        <div className="page-content">
          {/* Dashboard */}
          {activePage === "dashboard" && (
            <>
              {/* Welcome section */}
              <section className="welcome-section">
                <div>
                  <p className="eyebrow">
                    ENTERPRISE KNOWLEDGE INTELLIGENCE
                  </p>

                  <h1>
                    Welcome,{" "}
                    {user.full_name?.split(" ")[0] || "User"}
                  </h1>

                  <p className="welcome-description">
                    Search, understand, and manage your
                    organization's knowledge in one place.
                  </p>
                </div>

                <div
                  className="welcome-art"
                  aria-hidden="true"
                >
                  <div className="art-circle">
                    <Sparkles
                      size={19}
                      strokeWidth={1.8}
                    />
                  </div>
                </div>
              </section>

              {/* Workspace overview */}
              <section className="section-heading">
                <div>
                  <h2>Workspace overview</h2>
                  <p>Your platform at a glance.</p>
                </div>
              </section>

              {/* Statistics */}
              <section className="stats-grid">
                <article className="stat-card">
                  <div className="stat-icon blue">
                    <FileText
                      size={19}
                      strokeWidth={1.8}
                    />
                  </div>

                  <span className="stat-label">
                    Documents
                  </span>

                  <strong>
                    {canReadDocuments
                      ? "Available"
                      : "Restricted"}
                  </strong>

                  <p>
                    Company-wide and department document access
                  </p>
                </article>

                <article className="stat-card">
                  <div className="stat-icon green">
                    <Sparkles
                      size={19}
                      strokeWidth={1.8}
                    />
                  </div>

                  <span className="stat-label">
                    AI Assistant
                  </span>

                  <strong>
                    {canUseChat
                      ? "Available"
                      : "Restricted"}
                  </strong>

                  <p>
                    Agentic RAG chat integration
                  </p>
                </article>

                <article className="stat-card">
                  <div className="stat-icon yellow">
                    <ShieldCheck
                      size={19}
                      strokeWidth={1.8}
                    />
                  </div>

                  <span className="stat-label">
                    Access control
                  </span>

                  <strong>{user.role}</strong>

                  <p>
                    Authenticated account permissions
                  </p>
                </article>
              </section>

              {/* Dashboard panels */}
              <section className="dashboard-grid">
                {/* Quick actions */}
                <article className="panel quick-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Quick actions</h2>

                      <p>
                        Available actions for your account.
                      </p>
                    </div>
                  </div>

                  {/* Chat action */}
                  {canUseChat && (
                    <button
                      className="action-row"
                      onClick={() => setActivePage("chat")}
                    >
                      <span className="action-icon blue">
                        <Sparkles
                          size={19}
                          strokeWidth={1.8}
                        />
                      </span>

                      <span>
                        <strong>
                          Ask the AI assistant
                        </strong>

                        <small>
                          Find answers from your documents
                        </small>
                      </span>

                      <span className="action-arrow">
                        <ArrowRight
                          size={17}
                          strokeWidth={1.8}
                        />
                      </span>
                    </button>
                  )}

                  {/* View documents action */}
                  {canReadDocuments && (
                    <button
                      className="action-row"
                      onClick={() => setActivePage("documents")}
                    >
                      <span className="action-icon green">
                        <FileText
                          size={19}
                          strokeWidth={1.8}
                        />
                      </span>

                      <span>
                        <strong>View documents</strong>

                        <small>
                          Explore accessible documents
                        </small>
                      </span>

                      <span className="action-arrow">
                        <ArrowRight
                          size={17}
                          strokeWidth={1.8}
                        />
                      </span>
                    </button>
                  )}

                  {/* Upload documents action */}
                  {canUploadDocuments && (
                    <button
                      className="action-row"
                      onClick={() => setActivePage("documents")}
                    >
                      <span className="action-icon blue">
                        <ArrowUp
                          size={19}
                          strokeWidth={1.8}
                        />
                      </span>

                      <span>
                        <strong>Upload documents</strong>

                        <small>
                          {isAdmin
                            ? "Add company-wide or department documents"
                            : "Add documents to your department"}
                        </small>
                      </span>

                      <span className="action-arrow">
                        <ArrowRight
                          size={17}
                          strokeWidth={1.8}
                        />
                      </span>
                    </button>
                  )}

                  {/* Delete documents action */}
                  {canDeleteDocuments && (
                    <button
                      className="action-row"
                      onClick={() => setActivePage("documents")}
                    >
                      <span className="action-icon green">
                        <Trash2
                          size={19}
                          strokeWidth={1.8}
                        />
                      </span>

                      <span>
                        <strong>
                          Manage document removal
                        </strong>

                        <small>
                          Manage permitted document deletions
                        </small>
                      </span>

                      <span className="action-arrow">
                        <ArrowRight
                          size={17}
                          strokeWidth={1.8}
                        />
                      </span>
                    </button>
                  )}

                  {/* Administration action */}
                  {canAccessAdministration && (
                    <button
                      className="action-row"
                      onClick={() => setActivePage("admin")}
                    >
                      <span className="action-icon blue">
                        <Settings
                          size={19}
                          strokeWidth={1.8}
                        />
                      </span>

                      <span>
                        <strong>Administration</strong>

                        <small>
                          Manage enterprise settings
                        </small>
                      </span>

                      <span className="action-arrow">
                        <ArrowRight
                          size={17}
                          strokeWidth={1.8}
                        />
                      </span>
                    </button>
                  )}

                  {/* No available actions */}
                  {!canUseChat &&
                    !canReadDocuments &&
                    !canUploadDocuments &&
                    !canDeleteDocuments &&
                    !canAccessAdministration && (
                      <p>
                        No workspace actions are currently
                        available.
                      </p>
                    )}
                </article>

                {/* System status */}
                <article className="panel system-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>System status</h2>

                      <p>
                        Backend connectivity check.
                      </p>
                    </div>
                  </div>

                  <div className="system-row">
                    <span>FastAPI backend</span>

                    <span
                      className={`system-badge ${
                        health
                          ? "healthy"
                          : "unavailable"
                      }`}
                    >
                      {health
                        ? "Connected"
                        : error
                          ? "Unavailable"
                          : "Checking"}
                    </span>
                  </div>

                  {health && (
                    <>
                      <div className="system-row">
                        <span>Service status</span>
                        <strong>{health.status}</strong>
                      </div>

                      <div className="system-row">
                        <span>Backend</span>
                        <strong>{health.backend}</strong>
                      </div>
                    </>
                  )}

                  {error && (
                    <p className="connection-error">
                      {error}
                    </p>
                  )}
                </article>
              </section>
            </>
          )}

          {/* Keep ChatPage mounted to preserve conversation state. */}
          {canUseChat && (
            <ChatPage
              isActive={activePage === "chat"}
            />
          )}

          {/* Documents */}
          {activePage === "documents" &&
            (canReadDocuments ||
              canUploadDocuments ||
              canDeleteDocuments) && (
              <DocumentsPage
                user={user}
                isActive={activePage === "documents"}
              />
            )}
          {/* User Management */}
          {activePage === "users" && canManageUsers && (
            <UsersPage
              isActive={activePage === "users"}
              currentUser={user}
            />
          )}

          {/* Administration */}
          {activePage === "admin" && canAccessAdministration && (
            <AdminPage
              currentUser={user}
              isActive={activePage === "admin"}
            />
          )}

          {/* Help Center */}
          {activePage === "help" && (
            <HelpPage
              user={user}
              isActive={activePage === "help"}
            />
          )}

          {/* Footer */}
          <footer className="footer">
            Enterprise AI Knowledge Intelligence Platform

            <span>
              Phase 10 - Frontend development
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;
