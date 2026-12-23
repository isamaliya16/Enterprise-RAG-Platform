
import { useCallback, useEffect, useState } from "react";
import { documentAPI, usersAPI } from "../services/api";
import { selectedUploadDepartmentId } from "../services/uploadDepartment";
import "./DocumentsPage.css";

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ALLOWED_TYPES = [".pdf", ".docx", ".txt", ".xlsx", ".csv"];

function DocumentsPage({ user, isActive }) {
  const [documents, setDocuments] = useState([]);
  const [totalDocuments, setTotalDocuments] = useState(0);
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [changingId, setChangingId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const isAdmin = (user?.role || "").toLowerCase() === "admin";

  const [departments, setDepartments] = useState([]);
  const [accessLevel, setAccessLevel] = useState("company");
  const [uploadDepartmentId, setUploadDepartmentId] = useState("");

  const permissions = user?.permissions || [];
  const canUpload = permissions.includes("document:upload");
  const canDelete = permissions.includes("document:delete");

  const loadDocuments = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const result = await documentAPI.list();
      setDocuments(result.documents || []);
      setTotalDocuments(result.total_documents || 0);
    } catch (err) {
      setError(err.message || "Unable to load documents.");
      setDocuments([]);
      setTotalDocuments(0);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isActive) {
      loadDocuments();
    }
  }, [isActive, loadDocuments]);

  useEffect(() => {
    if (!isActive || !isAdmin) return;

    let cancelled = false;

    async function loadDepartments() {
      try {
        const result = await usersAPI.options();

        if (!cancelled) {
          setDepartments(result.departments || []);
        }
      } catch (err) {
        if (!cancelled) {
          setError("Could not load departments: " + err.message);
        }
      }
    }

    loadDepartments();

    return () => {
      cancelled = true;
    };
  }, [isActive, isAdmin]);

  const handleFileChange = (event) => {
    const file = event.target.files?.[0];

    setError("");
    setSuccess("");

    if (!file) {
      setSelectedFile(null);
      return;
    }

    const extension = `.${file.name.split(".").pop().toLowerCase()}`;

    if (!ALLOWED_TYPES.includes(extension)) {
      setError("Unsupported file type. Select PDF, DOCX, TXT, XLSX or CSV.");
      setSelectedFile(null);
      event.target.value = "";
      return;
    }

    if (file.size === 0) {
      setError("The selected file is empty.");
      setSelectedFile(null);
      event.target.value = "";
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setError("File size must not exceed 10 MB.");
      setSelectedFile(null);
      event.target.value = "";
      return;
    }

    setSelectedFile(file);
  };

  const handleUpload = async () => {
    if (!selectedFile || !canUpload) return;

    const selectedDepartment = selectedUploadDepartmentId(uploadDepartmentId, departments);

    if (
      isAdmin &&
      accessLevel === "department" &&
      selectedDepartment === null
    ) {
      setError("Select a department for department-specific documents.");
      return;
    }

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      const result = await documentAPI.upload(
        selectedFile,
        isAdmin ? accessLevel : "department",
        isAdmin && accessLevel === "department"
          ? selectedDepartment
          : null
      );

      setSuccess(result.message || "Document uploaded successfully.");
      setSelectedFile(null);

      setAccessLevel("company");
      setUploadDepartmentId("");

      const input = document.getElementById("document-file-input");
      if (input) input.value = "";

      await loadDocuments();
    } catch (err) {
      setError(err.message || "Unable to upload the document.");
    } finally {
      setUploading(false);
    }
  };

  const handleAccessChange = async (document, value) => {
    if (!isAdmin || !value || changingId !== null) return;

    setChangingId(document.document_id);
    setError("");
    setSuccess("");

    try {
      if (value === "company") {
        await documentAPI.changeAccess(
          document.document_id,
          "company"
        );
      } else if (value.startsWith("dept:")) {
        await documentAPI.changeAccess(
          document.document_id,
          "department",
          Number(value.replace("dept:", ""))
        );
      }

      setSuccess(`Access updated for "${document.filename}".`);
      await loadDocuments();
    } catch (err) {
      setError(err.message || "Unable to change document access.");
    } finally {
      setChangingId(null);
    }
  };

  const handleDelete = async (document) => {
    if (!canDelete || deletingId !== null) return;

    const confirmed = window.confirm(
      `Are you sure you want to delete "${document.filename}"? This action cannot be undone.`
    );

    if (!confirmed) return;

    setDeletingId(document.document_id);
    setError("");
    setSuccess("");

    try {
      const result = await documentAPI.delete(document.document_id);

      setSuccess(
        result.message || "Document deletion request completed."
      );

      await loadDocuments();
    } catch (err) {
      setError(err.message || "Unable to delete the document.");
    } finally {
      setDeletingId(null);
    }
  };

  if (!isActive) return null;

  return (
    <section
      className="documents-page"
      aria-labelledby="documents-page-title"
    >
      <div className="documents-heading">
        <div>
          <p className="eyebrow">KNOWLEDGE BASE</p>
          <h1 id="documents-page-title">Documents</h1>
          <p>Manage and explore your organization's documents.</p>
        </div>

        <button
          type="button"
          className="documents-refresh"
          onClick={loadDocuments}
          disabled={loading}
          aria-label={loading ? "Refreshing documents" : "Refresh documents"}
        >
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      <div className="document-summary">
        <div>
          <span>Total accessible documents</span>
          <strong>{totalDocuments}</strong>
        </div>

        <div>
          <span>{isAdmin ? "Your access" : "Your department"}</span>
          <strong>
            {isAdmin
              ? "All documents (Administrator)"
              : user?.department_name || "Company-wide only"}
          </strong>
        </div>
      </div>

      {canUpload && (
        <section
          className="document-upload panel"
          aria-labelledby="upload-heading"
        >
          <div className="panel-heading">
            <div>
              <h2 id="upload-heading">Upload a document</h2>
              <p id="upload-file-help">
                Supported formats: PDF, DOCX, TXT, XLSX and CSV.
                Maximum file size: 10 MB.
              </p>
            </div>
          </div>

          {isAdmin ? (
            <fieldset className="access-fieldset">
              <legend>Who can access this document?</legend>

              <label className="access-option">
                <input
                  type="radio"
                  name="access-level"
                  value="company"
                  checked={accessLevel === "company"}
                  onChange={() => setAccessLevel("company")}
                  disabled={uploading}
                />
                <span>
                  <strong>Company-wide</strong>
                  <small>All authorized employees can search and read it.</small>
                </span>
              </label>

              <label className="access-option">
                <input
                  type="radio"
                  name="access-level"
                  value="department"
                  checked={accessLevel === "department"}
                  onChange={() => setAccessLevel("department")}
                  disabled={uploading}
                />
                <span>
                  <strong>Department-specific</strong>
                  <small>Only the selected department and Admins.</small>
                </span>
              </label>

              {accessLevel === "department" && (
                <div className="access-department">
                  <label htmlFor="upload-department">Department</label>
                  <select
                    id="upload-department"
                    value={uploadDepartmentId}
                    onChange={(event) =>
                      setUploadDepartmentId(event.target.value)
                    }
                    disabled={uploading}
                  >
                    <option value="">Select a department</option>
                    {departments.filter((department) =>
                      Number.isSafeInteger(department.id) && department.id > 0
                    ).map((department) => (
                      <option key={department.id} value={department.id}>
                        {department.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </fieldset>
          ) : (
            <p className="upload-scope-note">
              {user?.department_name
                ? `Documents you upload are available to the ${user.department_name} department.`
                : "You need a department assignment to upload documents. Contact an administrator."}
            </p>
          )}

          <div className="upload-controls">
            <div>
              <label htmlFor="document-file-input">
                Choose a document
              </label>

              <input
                id="document-file-input"
                name="document"
                type="file"
                accept=".pdf,.docx,.txt,.xlsx,.csv"
                onChange={handleFileChange}
                disabled={uploading}
                aria-describedby="upload-file-help"
              />
            </div>

            <button
              type="button"
              className="primary-button"
              onClick={handleUpload}
              disabled={!selectedFile || uploading}
              aria-busy={uploading}
            >
              {uploading ? "Uploading..." : "Upload document"}
            </button>
          </div>

          {selectedFile && (
            <p className="selected-file" role="status" aria-live="polite">
              Selected: {selectedFile.name}
            </p>
          )}
        </section>
      )}

      {!canUpload && (
        <p className="permission-note">
          Your account does not have document upload permission.
        </p>
      )}

      {error && (
        <div className="document-alert error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="document-alert success" role="status" aria-live="polite">
          {success}
        </div>
      )}

      <section
        className="document-list panel"
        aria-labelledby="document-list-heading"
        aria-busy={loading}
      >
        <div className="panel-heading">
          <div>
            <h2 id="document-list-heading">Available documents</h2>
            <p>Documents accessible under your account permissions.</p>
          </div>

          <span className="document-count">
            {totalDocuments} documents
          </span>
        </div>

        {loading ? (
          <div className="document-empty" role="status">
            Loading documents...
          </div>
        ) : documents.length === 0 ? (
          <div className="document-empty">
            <h3>No documents available</h3>
            <p>Documents accessible to your account will appear here.</p>
          </div>
        ) : (
          <div
            className="document-table-wrapper"
            role="region"
            aria-label="Available documents table"
            tabIndex={0}
          >
            <table className="document-table">
              <caption className="sr-only">
                Documents accessible to your account, including file type,
                access level, chunk count, storage status and available actions.
              </caption>

              <thead>
                <tr>
                  <th scope="col">Document</th>
                  <th scope="col">Type</th>
                  <th scope="col">Access</th>
                  <th scope="col">Chunks</th>
                  <th scope="col">Storage</th>
                  {canDelete && <th scope="col">Action</th>}
                </tr>
              </thead>

              <tbody>
                {documents.map((document) => (
                  <tr key={document.document_id}>
                    <td className="document-name">{document.filename}</td>
                    <td>{document.file_type}</td>

                    <td>
                      {isAdmin ? (
                        <select
                          className="access-select"
                          aria-label={`Access level for ${document.filename}`}
                          value={
                            document.access_scope === "company"
                              ? "company"
                              : document.access_scope === "department" &&
                                  document.department_id
                                ? `dept:${document.department_id}`
                                : "legacy"
                          }
                          onChange={(event) =>
                            handleAccessChange(document, event.target.value)
                          }
                          disabled={changingId !== null}
                        >
                          {(!document.access_scope ||
                            !["company", "department"].includes(document.access_scope)) && (
                            <option value="legacy" disabled>
                              Not set (admin only)
                            </option>
                          )}

                          <option value="company">Company-wide</option>

                          {departments.map((department) => (
                            <option
                              key={department.id}
                              value={`dept:${department.id}`}
                            >
                              {department.name}
                            </option>
                          ))}
                        </select>
                      ) : document.access_scope === "company" ? (
                        <span className="access-badge company">
                          Company-wide
                        </span>
                      ) : document.access_scope === "department" ? (
                        <span className="access-badge department">
                          {document.department_name || "Department"}
                        </span>
                      ) : (
                        <span className="access-badge restricted">
                          Restricted
                        </span>
                      )}
                    
                    </td>

                    <td>{document.total_chunks}</td>

                    <td>
                      <span
                        className={`storage-status ${
                          document.original_exists === true ? "available" : "missing"
                        }`}
                        aria-label={
                          document.original_exists === null
                            ? "Storage status unavailable"
                            : document.original_exists
                              ? "Original file available"
                              : "Original file missing"
                        }
                      >
                        {document.original_exists === null
                          ? "Unavailable"
                          : document.original_exists ? "Available" : "Missing"}
                      </span>
                    </td>

                    {canDelete && (
                      <td>
                        <button
                          type="button"
                          className="delete-document-button"
                          onClick={() => handleDelete(document)}
                          disabled={deletingId !== null}
                          aria-label={`Delete document ${document.filename}`}
                        >
                          {deletingId === document.document_id
                            ? "Deleting..."
                            : document.status === "deleting" ? "Retry deletion" : "Delete"}
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </section>
  );
}

export default DocumentsPage;
