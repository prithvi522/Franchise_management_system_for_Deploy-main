import React, { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Eye, EyeOff } from "lucide-react";
import { getApi } from "@/utils/api";

const EMPTY_FORM = {
  name: "",
  email: "",
  password: "",
  location: "",
  start_date: "",
  status: "active",
};

export default function FranchiseManagement() {
  const [franchises, setFranchises] = useState([]);
  const [open, setOpen] = useState(false);
  const [selectedFranchise, setSelectedFranchise] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const loadFranchises = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await getApi().get("franchise/");
      const data = response.data;
      setFranchises(Array.isArray(data) ? data : data?.results || []);
    } catch (err) {
      console.error("Failed to load franchises:", err);
      setError(err?.response?.data?.detail || "Unable to load franchises.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFranchises();
  }, []);

  const openCreate = () => {
    setSelectedFranchise(null);
    setForm(EMPTY_FORM);
    setShowPassword(false);
    setError("");
    setOpen(true);
  };

  const openEdit = (franchise) => {
    setSelectedFranchise(franchise);
    setForm({
      name: franchise.name || "",
      email: franchise.user_email || "",
      password: "",
      location: franchise.location || "",
      start_date: franchise.start_date || "",
      status: franchise.status || "active",
    });
    setShowPassword(false);
    setError("");
    setOpen(true);
  };

  const handleSave = async (event) => {
    event.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.location.trim() || !form.start_date) {
      setError("Franchise name, email, location and start date are required.");
      return;
    }
    if (!selectedFranchise && !form.password) {
      setError("An initial password is required for a new franchise account.");
      return;
    }
    if (form.password && (
      form.password.length < 8 ||
      form.password.includes(" ") ||
      (/[A-Za-z]/.test(form.password) && !/^[A-Z]/.test(form.password))
    )) {
      setError("Password must be at least 8 characters, contain no spaces, and start with an uppercase letter when it contains letters.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      const api = getApi();
      if (selectedFranchise) {
        const payload = {
          name: form.name.trim(),
          location: form.location.trim(),
          start_date: form.start_date,
          status: form.status,
        };
        if (form.email.toLowerCase() !== selectedFranchise.user_email?.toLowerCase()) {
          payload.email = form.email.toLowerCase();
        }
        if (form.password) payload.password = form.password;
        await api.patch(`franchise/${selectedFranchise.id}/`, payload);
      } else {
        await api.post("franchise/", {
          name: form.name.trim(),
          email: form.email.trim().toLowerCase(),
          password: form.password,
          location: form.location.trim(),
          start_date: form.start_date,
          status: form.status,
        });
      }

      setOpen(false);
      setSelectedFranchise(null);
      setForm(EMPTY_FORM);
      await loadFranchises();
    } catch (err) {
      console.error("Failed to save franchise:", err);
      const details = err?.response?.data;
      setError(
        typeof details === "object"
          ? Object.entries(details).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`).join(" | ")
          : details || "Unable to save franchise."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (franchise) => {
    if (!window.confirm(`Delete franchise "${franchise.name}" and its linked staff accounts?`)) return;
    try {
      await getApi().delete(`franchise/${franchise.id}/`);
      setFranchises((previous) => previous.filter((item) => item.id !== franchise.id));
    } catch (err) {
      console.error("Failed to delete franchise:", err);
      setError(err?.response?.data?.detail || "Unable to delete franchise.");
    }
  };

  return (
    <div className="space-y-6 p-4 md:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold">Franchise Management</h1>
          <p className="text-sm text-gray-500">Manage franchise records and login accounts.</p>
        </div>
        <Button className="bg-red-600 text-white hover:bg-red-700" onClick={openCreate}>+ Add Franchise</Button>
      </div>

      {error && !open && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      <div className="overflow-x-auto rounded-xl border bg-white">
        {loading ? <p className="p-8 text-center text-gray-500">Loading franchises...</p> : (
          <table className="min-w-[750px] w-full border-collapse text-sm">
            <thead className="bg-gray-100 text-left text-gray-600">
              <tr>{["Name", "Email", "Location", "Start Date", "Status", "Actions"].map((heading) => <th key={heading} className="border-b px-4 py-3">{heading}</th>)}</tr>
            </thead>
            <tbody>
              {franchises.length ? franchises.map((franchise) => (
                <tr key={franchise.id} className="hover:bg-gray-50">
                  <td className="border-b px-4 py-3 font-medium">{franchise.name}</td>
                  <td className="border-b px-4 py-3">{franchise.user_email || "-"}</td>
                  <td className="border-b px-4 py-3">{franchise.location || "-"}</td>
                  <td className="border-b px-4 py-3">{franchise.start_date || "-"}</td>
                  <td className="border-b px-4 py-3 capitalize">{franchise.status || "-"}</td>
                  <td className="border-b px-4 py-3">
                    <div className="flex gap-2">
                      <Button size="sm" variant="outline" onClick={() => openEdit(franchise)}>Edit</Button>
                      <Button size="sm" variant="destructive" onClick={() => handleDelete(franchise)}>Delete</Button>
                    </div>
                  </td>
                </tr>
              )) : <tr><td colSpan={6} className="py-8 text-center text-gray-500">No franchises found.</td></tr>}
            </tbody>
          </table>
        )}
      </div>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>{selectedFranchise ? "Edit Franchise" : "Add Franchise"}</DialogTitle>
          </DialogHeader>
          <form className="space-y-4" onSubmit={handleSave}>
            <div><Label>Franchise Name</Label><Input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required /></div>
            <div><Label>Email</Label><Input type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} required /></div>
            <div className="relative">
              <Label>Password</Label>
              <Input
                type={showPassword ? "text" : "password"}
                value={form.password}
                onChange={(event) => setForm({ ...form, password: event.target.value })}
                placeholder={selectedFranchise ? "Leave blank to keep current password" : "At least 8 characters; first letter uppercase"}
                minLength={8}
                required={!selectedFranchise}
                className="pr-10"
              />
              <button type="button" onClick={() => setShowPassword((value) => !value)} className="absolute right-3 top-8 text-gray-500" aria-label={showPassword ? "Hide password" : "Show password"}>
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            <div><Label>Location</Label><Input value={form.location} onChange={(event) => setForm({ ...form, location: event.target.value })} required /></div>
            <div><Label>Start Date</Label><Input type="date" value={form.start_date} onChange={(event) => setForm({ ...form, start_date: event.target.value })} required /></div>
            <div>
              <Label>Status</Label>
              <Select value={form.status} onValueChange={(value) => setForm({ ...form, status: value })}>
                <SelectTrigger><SelectValue placeholder="Select status" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="inactive">Inactive</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {error && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-700">{error}</p>}
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
              <Button type="submit" disabled={saving} className="bg-green-600 text-white">{saving ? "Saving..." : "Save"}</Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
