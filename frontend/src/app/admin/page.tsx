"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Plus, RefreshCw, Trash2, Upload, Users, FileText, AlertCircle, CheckCircle2, X } from "lucide-react";
import { api } from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import type { AdminDocument, AdminUser, Collection, User } from "@/types";

const ROLES       = ["employee", "finance", "engineering", "marketing", "hr", "c_level"] as const;
const COLLECTIONS = ["general", "finance", "engineering", "marketing", "hr"] as const;

type Tab = "users" | "documents";

interface Toast { id: string; type: "success" | "error"; message: string }

export default function AdminPage() {
  const router = useRouter();
  const [user,      setUser]      = useState<User | null>(null);
  const [tab,       setTab]       = useState<Tab>("users");
  const [users,     setUsers]     = useState<AdminUser[]>([]);
  const [docs,      setDocs]      = useState<AdminDocument[]>([]);
  const [toasts,    setToasts]    = useState<Toast[]>([]);
  const [loading,   setLoading]   = useState(false);
  const [ingesting, setIngesting] = useState(false);

  const [newUser, setNewUser] = useState({ username: "", password: "", role: "employee" as typeof ROLES[number] });
  const [creating,    setCreating]    = useState(false);
  const [showForm,    setShowForm]    = useState(false);

  const [showUpload,  setShowUpload]  = useState(false);
  const [uploading,   setUploading]   = useState(false);
  const [uploadFile,  setUploadFile]  = useState<File | null>(null);
  const [uploadDir,   setUploadDir]   = useState<Collection>("general");
  const fileInputRef = useRef<HTMLInputElement>(null);

  function toast(type: "success" | "error", message: string) {
    const id = crypto.randomUUID();
    setToasts(t => [...t, { id, type, message }]);
    setTimeout(() => setToasts(t => t.filter(x => x.id !== id)), 4000);
  }

  const loadUsers = useCallback(async () => {
    try { setUsers(await api.admin.listUsers()); }
    catch { toast("error", "Failed to load users."); }
  }, []);

  const loadDocs = useCallback(async () => {
    try { setDocs(await api.admin.listDocuments()); }
    catch { toast("error", "Failed to load documents."); }
  }, []);

  useEffect(() => {
    const token = localStorage.getItem("finbot_token");
    if (!token) { router.push("/login"); return; }

    const cached = localStorage.getItem("finbot_user");
    if (cached) {
      const u: User = JSON.parse(cached);
      if (u.role !== "c_level") { router.push("/chat"); return; }
      setUser(u);
    }

    api.me().then(u => {
      if (u.role !== "c_level") { router.push("/chat"); return; }
      setUser(u);
    }).catch(() => {
      localStorage.removeItem("finbot_token");
      router.push("/login");
    });
  }, [router]);

  useEffect(() => {
    if (!user) return;
    setLoading(true);
    Promise.all([loadUsers(), loadDocs()]).finally(() => setLoading(false));
  }, [user, loadUsers, loadDocs]);

  async function handleCreateUser(e: React.FormEvent) {
    e.preventDefault();
    if (!newUser.username.trim() || !newUser.password.trim()) return;
    setCreating(true);
    try {
      await api.admin.createUser(newUser.username.trim(), newUser.password, newUser.role);
      toast("success", `User "${newUser.username}" created.`);
      setNewUser({ username: "", password: "", role: "employee" });
      setShowForm(false);
      await loadUsers();
    } catch (err: unknown) {
      toast("error", err instanceof Error ? err.message : "Failed to create user.");
    } finally {
      setCreating(false);
    }
  }

  async function handleDeleteUser(username: string) {
    if (!confirm(`Delete user "${username}"? This cannot be undone.`)) return;
    try {
      await api.admin.deleteUser(username);
      toast("success", `User "${username}" deleted.`);
      setUsers(u => u.filter(x => x.username !== username));
    } catch {
      toast("error", "Failed to delete user.");
    }
  }

  async function handleDeleteDoc(directory: string, filename: string) {
    if (!confirm(`Remove "${filename}" from the index?`)) return;
    try {
      await api.admin.deleteDocument(directory, filename);
      toast("success", `"${filename}" removed.`);
      setDocs(d => d.filter(x => !(x.directory === directory && x.filename === filename)));
    } catch {
      toast("error", "Failed to remove document.");
    }
  }

  async function handleIngest() {
    if (!confirm("Re-ingest all documents from the data/ directory? This may take several minutes.")) return;
    setIngesting(true);
    try {
      await api.admin.triggerIngest();
      toast("success", "Ingestion started in background. Refresh documents after a minute.");
    } catch {
      toast("error", "Failed to start ingestion.");
    } finally {
      setIngesting(false);
    }
  }

  async function handleUploadDoc(e: React.FormEvent) {
    e.preventDefault();
    if (!uploadFile) return;
    setUploading(true);
    try {
      await api.admin.uploadDocument(uploadDir, uploadFile);
      toast("success", `"${uploadFile.name}" uploaded and ingestion started.`);
      setUploadFile(null);
      setShowUpload(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
      await loadDocs();
    } catch (err: unknown) {
      toast("error", err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  const ROLE_BADGE: Record<string, string> = {
    employee:    "bg-slate-100 text-slate-600",
    finance:     "bg-emerald-50 text-emerald-700",
    engineering: "bg-blue-50 text-blue-700",
    marketing:   "bg-amber-50 text-amber-700",
    hr:          "bg-rose-50 text-rose-700",
    c_level:     "bg-violet-50 text-violet-700",
  };

  const COLL_BADGE: Record<string, string> = {
    general:     "bg-slate-100 text-slate-600",
    finance:     "bg-emerald-50 text-emerald-700",
    engineering: "bg-blue-50 text-blue-700",
    marketing:   "bg-amber-50 text-amber-700",
    hr:          "bg-rose-50 text-rose-700",
  };

  return (
    <div className="flex h-screen bg-slate-100">
      <Sidebar user={user} />

      {/* Toast stack */}
      <div className="fixed top-4 right-4 z-50 space-y-2 pointer-events-none">
        {toasts.map(t => (
          <div
            key={t.id}
            className={`flex items-center gap-2 px-4 py-3 rounded-xl shadow-lg border text-sm pointer-events-auto
              ${t.type === "success"
                ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                : "bg-red-50 border-red-200 text-red-800"}`}
          >
            {t.type === "success"
              ? <CheckCircle2 className="w-4 h-4 shrink-0" />
              : <AlertCircle  className="w-4 h-4 shrink-0" />}
            {t.message}
          </div>
        ))}
      </div>

      <main className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="h-14 bg-white border-b border-slate-200 flex items-center px-6 gap-4 shrink-0">
          <h1 className="font-semibold text-slate-900 text-sm">Admin</h1>
          <div className="flex items-center gap-1 ml-auto">
            <span className="text-xs text-slate-400">Signed in as</span>
            <span className="ml-1 text-xs font-medium text-violet-700 bg-violet-50 px-2 py-0.5 rounded-full">
              C-Level
            </span>
          </div>
        </header>

        {/* Tab bar */}
        <div className="bg-white border-b border-slate-200 px-6 flex gap-0 shrink-0">
          {([["users", Users, "Users"], ["documents", FileText, "Documents"]] as const).map(([key, Icon, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 -mb-px transition-colors ${
                tab === key
                  ? "border-brand text-brand"
                  : "border-transparent text-slate-500 hover:text-slate-700"
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
              {key === "users"     && <span className="text-xs bg-slate-100 text-slate-500 rounded-full px-1.5 py-0.5 ml-1">{users.length}</span>}
              {key === "documents" && <span className="text-xs bg-slate-100 text-slate-500 rounded-full px-1.5 py-0.5 ml-1">{docs.length}</span>}
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-6">
          {loading ? (
            <div className="flex items-center justify-center h-40 text-slate-400 text-sm">Loading…</div>
          ) : tab === "users" ? (
            /* ── Users tab ─────────────────────────────────── */
            <div className="space-y-4 max-w-4xl">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="font-semibold text-slate-900">User Management</h2>
                  <p className="text-xs text-slate-400 mt-0.5">Manage access credentials and roles</p>
                </div>
                <button
                  onClick={() => setShowForm(v => !v)}
                  className="flex items-center gap-1.5 bg-brand hover:bg-brand-dark text-white text-sm font-medium px-3 py-2 rounded-lg transition"
                >
                  {showForm ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
                  {showForm ? "Cancel" : "New User"}
                </button>
              </div>

              {showForm && (
                <form
                  onSubmit={handleCreateUser}
                  className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4"
                >
                  <p className="font-medium text-slate-800 text-sm">Create New User</p>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">Username</label>
                      <input
                        type="text"
                        value={newUser.username}
                        onChange={e => setNewUser(u => ({ ...u, username: e.target.value }))}
                        placeholder="johndoe"
                        required
                        className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">Password</label>
                      <input
                        type="password"
                        value={newUser.password}
                        onChange={e => setNewUser(u => ({ ...u, password: e.target.value }))}
                        placeholder="••••••••"
                        required
                        className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">Role</label>
                      <select
                        value={newUser.role}
                        onChange={e => setNewUser(u => ({ ...u, role: e.target.value as typeof ROLES[number] }))}
                        className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand bg-white"
                      >
                        {ROLES.map(r => (
                          <option key={r} value={r}>{r.replace("_", " ")}</option>
                        ))}
                      </select>
                    </div>
                  </div>
                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={creating}
                      className="bg-brand hover:bg-brand-dark disabled:opacity-60 text-white text-sm font-medium px-4 py-2 rounded-lg transition"
                    >
                      {creating ? "Creating…" : "Create User"}
                    </button>
                  </div>
                </form>
              )}

              <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 bg-slate-50">
                      <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wider">Username</th>
                      <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wider">Role</th>
                      <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wider hidden sm:table-cell">Collections</th>
                      <th className="px-5 py-3" />
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {users.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="px-5 py-8 text-center text-slate-400 text-xs">No users found.</td>
                      </tr>
                    ) : users.map(u => (
                      <tr key={u.username} className="hover:bg-slate-50 transition-colors">
                        <td className="px-5 py-3.5 font-medium text-slate-800">{u.username}</td>
                        <td className="px-5 py-3.5">
                          <span className={`text-xs px-2 py-0.5 rounded-full font-medium capitalize ${ROLE_BADGE[u.role] ?? "bg-slate-100 text-slate-600"}`}>
                            {u.role.replace("_", " ")}
                          </span>
                        </td>
                        <td className="px-5 py-3.5 hidden sm:table-cell">
                          <div className="flex flex-wrap gap-1">
                            {u.accessible_collections.map(c => (
                              <span key={c} className="text-xs bg-slate-100 text-slate-500 px-1.5 py-0.5 rounded">{c}</span>
                            ))}
                          </div>
                        </td>
                        <td className="px-5 py-3.5 text-right">
                          <button
                            onClick={() => handleDeleteUser(u.username)}
                            disabled={u.username === user?.username}
                            title={u.username === user?.username ? "Cannot delete yourself" : `Delete ${u.username}`}
                            className="text-slate-400 hover:text-red-500 disabled:opacity-30 disabled:cursor-not-allowed transition-colors p-1 rounded"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            /* ── Documents tab ──────────────────────────────── */
            <div className="space-y-4 max-w-4xl">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="font-semibold text-slate-900">Document Index</h2>
                  <p className="text-xs text-slate-400 mt-0.5">Documents currently indexed in Qdrant</p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={loadDocs}
                    className="flex items-center gap-1.5 text-slate-500 hover:text-slate-700 text-sm font-medium px-3 py-2 border border-slate-200 bg-white rounded-lg transition hover:bg-slate-50"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    Refresh
                  </button>
                  <button
                    onClick={() => setShowUpload(v => !v)}
                    className="flex items-center gap-1.5 text-slate-600 hover:text-slate-900 text-sm font-medium px-3 py-2 border border-slate-200 bg-white rounded-lg transition hover:bg-slate-50"
                  >
                    {showUpload ? <X className="w-3.5 h-3.5" /> : <Upload className="w-3.5 h-3.5" />}
                    {showUpload ? "Cancel" : "Upload"}
                  </button>
                  <button
                    onClick={handleIngest}
                    disabled={ingesting}
                    className="flex items-center gap-1.5 bg-brand hover:bg-brand-dark disabled:opacity-60 text-white text-sm font-medium px-3 py-2 rounded-lg transition"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${ingesting ? "animate-spin" : ""}`} />
                    {ingesting ? "Starting…" : "Re-ingest All"}
                  </button>
                </div>
              </div>

              {showUpload && (
                <form
                  onSubmit={handleUploadDoc}
                  className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4"
                >
                  <p className="font-medium text-slate-800 text-sm">Upload Document</p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">Collection</label>
                      <select
                        value={uploadDir}
                        onChange={e => setUploadDir(e.target.value as Collection)}
                        className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand bg-white"
                      >
                        {COLLECTIONS.map(c => (
                          <option key={c} value={c}>{c}</option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">
                        File <span className="text-slate-400 font-normal">(.pdf, .md, .docx, .csv)</span>
                      </label>
                      <input
                        ref={fileInputRef}
                        type="file"
                        accept=".pdf,.md,.docx,.csv"
                        required
                        onChange={e => setUploadFile(e.target.files?.[0] ?? null)}
                        className="w-full px-3 py-1.5 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand file:mr-2 file:text-xs file:font-medium file:border-0 file:bg-slate-100 file:text-slate-600 file:rounded file:px-2 file:py-1"
                      />
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-slate-400">
                      The file will be saved to <code className="bg-slate-100 px-1 rounded">data/{uploadDir}/</code> and ingested automatically.
                    </p>
                    <button
                      type="submit"
                      disabled={uploading || !uploadFile}
                      className="bg-brand hover:bg-brand-dark disabled:opacity-60 text-white text-sm font-medium px-4 py-2 rounded-lg transition"
                    >
                      {uploading ? "Uploading…" : "Upload & Ingest"}
                    </button>
                  </div>
                </form>
              )}

              <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 bg-slate-50">
                      <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wider">Document</th>
                      <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wider">Collection</th>
                      <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wider hidden sm:table-cell">Size</th>
                      <th className="px-5 py-3" />
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {docs.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="px-5 py-8 text-center text-slate-400 text-xs">
                          No documents indexed. Use &quot;Re-ingest All&quot; to index documents from the data/ directory.
                        </td>
                      </tr>
                    ) : docs.map(d => (
                      <tr key={`${d.directory}/${d.filename}`} className="hover:bg-slate-50 transition-colors">
                        <td className="px-5 py-3.5">
                          <div className="flex items-center gap-2">
                            <FileText className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                            <span className="font-medium text-slate-800 truncate max-w-[240px]">{d.filename}</span>
                          </div>
                        </td>
                        <td className="px-5 py-3.5">
                          <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${COLL_BADGE[d.collection] ?? "bg-slate-100 text-slate-600"}`}>
                            {d.collection}
                          </span>
                        </td>
                        <td className="px-5 py-3.5 text-slate-500 hidden sm:table-cell">{d.size_kb} KB</td>
                        <td className="px-5 py-3.5 text-right">
                          <button
                            onClick={() => handleDeleteDoc(d.directory, d.filename)}
                            title={`Remove ${d.filename}`}
                            className="text-slate-400 hover:text-red-500 transition-colors p-1 rounded"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {docs.length > 0 && (
                <p className="text-xs text-slate-400 text-center">
                  {docs.length} document{docs.length !== 1 ? "s" : ""} indexed across{" "}
                  {[...new Set(docs.map(d => d.collection))].join(", ")} collection{[...new Set(docs.map(d => d.collection))].length !== 1 ? "s" : ""}
                </p>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
