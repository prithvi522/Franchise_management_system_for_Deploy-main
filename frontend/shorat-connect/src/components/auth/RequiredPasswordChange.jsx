import { useState } from "react";
import { getApi } from "@/utils/api";

export default function RequiredPasswordChange({ onComplete }) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    if (newPassword !== confirmPassword) {
      setError("The new passwords do not match.");
      return;
    }
    setSaving(true);
    try {
      await getApi().post("accounts/change-password/", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      onComplete();
    } catch (requestError) {
      const detail = requestError.response?.data?.error;
      setError(Array.isArray(detail) ? detail.join(" ") : detail || "Password could not be changed. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4">
      <form onSubmit={submit} className="w-full max-w-md space-y-4 rounded-xl bg-white p-7 shadow-lg">
        <h1 className="text-2xl font-semibold text-slate-800">Change your initial password</h1>
        <p className="text-sm text-slate-600">Choose a new password before continuing to the system.</p>
        <label className="block text-sm font-medium">Initial password
          <input className="mt-1 w-full rounded border p-2" type="password" autoComplete="current-password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} required />
        </label>
        <label className="block text-sm font-medium">New password
          <input className="mt-1 w-full rounded border p-2" type="password" autoComplete="new-password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required />
        </label>
        <label className="block text-sm font-medium">Confirm new password
          <input className="mt-1 w-full rounded border p-2" type="password" autoComplete="new-password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} required />
        </label>
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button type="submit" disabled={saving} className="w-full rounded bg-red-600 px-4 py-2 font-semibold text-white disabled:opacity-60">
          {saving ? "Saving…" : "Save new password"}
        </button>
      </form>
    </main>
  );
}
