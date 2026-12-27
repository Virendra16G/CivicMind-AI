import { useCallback, useEffect, useState } from "react";
import { Shield } from "lucide-react";
import type {
  AdminUserItem,
  AuditLogItem,
  UserRole,
} from "../../../../shared/api-contracts/auth";
import { useAuth } from "../context/AuthContext";
import { listAdminUsers, listAuditLogs, updateAdminUserRole } from "../lib/authApi";

export function AdminUsersPage() {
  const { accessToken } = useAuth();
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setError(null);
    try {
      const [uRes, lRes] = await Promise.all([
        listAdminUsers(accessToken),
        listAuditLogs(accessToken),
      ]);
      setUsers(uRes.items);
      setLogs(lRes.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin data.");
    }
  }, [accessToken]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleRoleChange = async (userId: string, role: UserRole) => {
    if (!accessToken) return;
    const reason = window.prompt(
      `Enter an audit reason for changing this user's role to '${role}' (min 5 chars):`
    );
    if (!reason || reason.trim().length < 5) return;
    setError(null);
    setMessage(null);
    try {
      await updateAdminUserRole(accessToken, userId, role, reason.trim());
      setMessage("Role updated and recorded in audit log.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update role.");
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-700">
        <Shield className="h-4 w-4" />
        Administrator Console
      </div>
      <h1 className="mt-1 text-2xl font-bold text-[#0F2942]">
        User Roles & Privileged Audit Trail
      </h1>

      {error && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}
      {message && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          {message}
        </div>
      )}

      <div className="mt-6 overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-600">
            <tr>
              <th className="px-4 py-3">User</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Assign Role</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-3">
                  <div className="font-semibold text-slate-900">{u.full_name}</div>
                  <div className="text-xs text-slate-500">{u.email}</div>
                </td>
                <td className="px-4 py-3 font-mono text-xs">{u.role}</td>
                <td className="px-4 py-3 text-xs">
                  {u.is_active ? "Active" : "Suspended"} •{" "}
                  {u.is_verified ? "Verified" : "Unverified"}
                </td>
                <td className="px-4 py-3">
                  <select
                    value={u.role}
                    onChange={(e) => void handleRoleChange(u.id, e.target.value as UserRole)}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs"
                  >
                    <option value="citizen">citizen</option>
                    <option value="content_manager">content_manager</option>
                    <option value="admin">admin</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 className="mt-10 text-lg font-bold text-[#0F2942]">Recent Audit Logs</h2>
      <div className="mt-3 space-y-2">
        {logs.length === 0 ? (
          <p className="text-sm text-slate-500">No privileged audit events recorded yet.</p>
        ) : (
          logs.map((log) => (
            <div
              key={log.id}
              className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-700"
            >
              <span className="font-semibold text-[#0F2942]">{log.action}</span> —{" "}
              {log.changes_summary} (Reason: <em>{log.reason}</em>)
            </div>
          ))
        )}
      </div>
    </div>
  );
}
