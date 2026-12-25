import { useState } from "react";
import { Link } from "react-router-dom";
import { getApi } from "@/utils/api";

export default function PasswordResetRequest() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);
    try {
      const response = await getApi().post("accounts/password-reset/request/", { email });
      setMessage(response.data.detail);
    } catch {
      setError("The request could not be processed. Please try again later.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4">
      <form onSubmit={submit} className="w-full max-w-md space-y-4 rounded-xl bg-white p-7 shadow-lg">
        <h1 className="text-2xl font-semibold">Reset your password</h1>
        <p className="text-sm text-slate-600">Enter the email address for your account.</p>
        <input className="w-full rounded border p-2" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
        {message && <p role="status" className="text-sm text-green-800">{message}</p>}
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button className="w-full rounded bg-red-600 px-4 py-2 font-semibold text-white disabled:opacity-60" disabled={loading}>
          {loading ? "Sending…" : "Send reset link"}
        </button>
        <Link className="block text-center text-sm text-red-700 underline" to="/login">Back to sign in</Link>
      </form>
    </main>
  );
}
