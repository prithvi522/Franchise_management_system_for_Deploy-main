import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { getApi } from "@/utils/api";

export default function PasswordResetConfirm() {
  const params = new URLSearchParams(useLocation().search);
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setMessage("");
    if (newPassword !== confirmPassword) {
      setError("The new passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      const response = await getApi().post("accounts/password-reset/confirm/", {
        uid: params.get("uid"),
        token: params.get("token"),
        new_password: newPassword,
      });
      setMessage(response.data.detail);
    } catch (requestError) {
      const detail = requestError.response?.data?.new_password || requestError.response?.data?.detail;
      setError(Array.isArray(detail) ? detail.join(" ") : detail || "The reset link is invalid or expired.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4">
      <form onSubmit={submit} className="w-full max-w-md space-y-4 rounded-xl bg-white p-7 shadow-lg">
        <h1 className="text-2xl font-semibold">Choose a new password</h1>
        <input className="w-full rounded border p-2" type="password" autoComplete="new-password" placeholder="New password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required />
        <input className="w-full rounded border p-2" type="password" autoComplete="new-password" placeholder="Confirm new password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} required />
        {message && <p role="status" className="text-sm text-green-800">{message}</p>}
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        {!message && <button className="w-full rounded bg-red-600 px-4 py-2 font-semibold text-white disabled:opacity-60" disabled={loading}>{loading ? "Saving…" : "Save new password"}</button>}
        <Link className="block text-center text-sm text-red-700 underline" to="/login">Back to sign in</Link>
      </form>
    </main>
  );
}
