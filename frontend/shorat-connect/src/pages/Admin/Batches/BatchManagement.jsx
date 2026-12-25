import React, { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { getApi } from "@/utils/api";

const EMPTY_FORM = {
  name: "",
  franchise: "",
  students: "0",
  start: "",
  end: "",
  status: "Active",
};

const listFromResponse = (data) =>
  Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];

export default function BatchManagement() {
  const [batches, setBatches] = useState([]);
  const [franchises, setFranchises] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editing, setEditing] = useState(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const api = getApi();
      const [batchResult, franchiseResult] = await Promise.all([
        api.get("batches/"),
        api.get("franchise/"),
      ]);
      setBatches(listFromResponse(batchResult.data));
      setFranchises(listFromResponse(franchiseResult.data));
    } catch (err) {
      console.error("Failed to fetch batch data:", err);
      setError(err?.response?.data?.detail || "Could not load batches or franchises.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, []);

  const openCreate = () => {
    setEditing(null);
    setForm(EMPTY_FORM);
    setError("");
    setDialogOpen(true);
  };

  const openEdit = (batch) => {
    setEditing(batch);
    setForm({
      name: batch.name || "",
      franchise: batch.franchise || "",
      students: String(batch.students ?? 0),
      start: batch.start || "",
      end: batch.end || "",
      status: batch.status || "Active",
    });
    setError("");
    setDialogOpen(true);
  };

  const handleSave = async (event) => {
    event.preventDefault();
    if (!form.name.trim() || !form.franchise || !form.start || !form.end) {
      setError("Batch name, franchise, start date and end date are required.");
      return;
    }
    if (form.end < form.start) {
      setError("End date cannot be earlier than start date.");
      return;
    }
    const students = Number(form.students);
    if (!Number.isInteger(students) || students < 0) {
      setError("Student count must be a non-negative whole number.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      const payload = { ...form, name: form.name.trim(), students };
      const api = getApi();
      if (editing) {
        await api.patch(`batches/${editing.id}/`, payload);
      } else {
        await api.post("batches/", payload);
      }
      setDialogOpen(false);
      setEditing(null);
      setForm(EMPTY_FORM);
      await loadData();
    } catch (err) {
      console.error("Failed to save batch:", err);
      const details = err?.response?.data;
      setError(
        typeof details === "object"
          ? Object.entries(details).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`).join(" | ")
          : details || "Failed to save batch."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (batch) => {
    if (!window.confirm(`Delete batch "${batch.name}"? Students linked to it will become unassigned.`)) return;
    try {
      await getApi().delete(`batches/${batch.id}/`);
      setBatches((previous) => previous.filter((item) => item.id !== batch.id));
    } catch (err) {
      console.error("Failed to delete batch:", err);
      setError(err?.response?.data?.detail || "Failed to delete batch.");
    }
  };

  return (
    <div className="space-y-6 p-4 sm:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold">Batch Management</h1>
          <p className="text-sm text-gray-500">Create and manage batches across franchises.</p>
        </div>
        <Button onClick={openCreate} className="bg-red-600 hover:bg-red-700">+ Add Batch</Button>
      </div>

      {error && !dialogOpen && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      <Card className="overflow-hidden rounded-2xl shadow-lg">
        <CardHeader><CardTitle>All Franchise Batches</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">
          {loading ? <p className="py-6 text-center text-gray-500">Loading batches...</p> : (
            <table className="w-full min-w-[850px] border-collapse text-sm">
              <thead className="bg-gray-100 text-left text-gray-600">
                <tr>{["Name", "Franchise", "Students", "Start", "End", "Status", "Actions"].map((heading) => <th key={heading} className="border px-3 py-3">{heading}</th>)}</tr>
              </thead>
              <tbody>
                {batches.length ? batches.map((batch) => (
                  <tr key={batch.id} className="hover:bg-gray-50">
                    <td className="border px-3 py-2 font-medium">{batch.name}</td>
                    <td className="border px-3 py-2">{batch.franchise}</td>
                    <td className="border px-3 py-2">{batch.students}</td>
                    <td className="border px-3 py-2">{batch.start}</td>
                    <td className="border px-3 py-2">{batch.end}</td>
                    <td className={`border px-3 py-2 font-semibold ${batch.status === "Active" ? "text-green-600" : "text-gray-500"}`}>{batch.status}</td>
                    <td className="border px-3 py-2">
                      <div className="flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => openEdit(batch)}>Edit</Button>
                        <Button size="sm" variant="destructive" onClick={() => handleDelete(batch)}>Delete</Button>
                      </div>
                    </td>
                  </tr>
                )) : <tr><td colSpan={7} className="py-8 text-center text-gray-500">No batches found.</td></tr>}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>

      {dialogOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div role="dialog" aria-modal="true" aria-labelledby="batch-dialog-title" className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <h2 id="batch-dialog-title" className="mb-4 text-xl font-bold">{editing ? "Edit Batch" : "Add New Batch"}</h2>
            <form onSubmit={handleSave} className="space-y-4">
              <label className="block space-y-1 text-sm font-medium">Batch Name
                <Input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
              </label>
              <label className="block space-y-1 text-sm font-medium">Franchise
                <select required value={form.franchise} onChange={(event) => setForm({ ...form, franchise: event.target.value })} className="w-full rounded-md border bg-white px-3 py-2">
                  <option value="">Select franchise</option>
                  {franchises.map((franchise) => <option key={franchise.id} value={franchise.name}>{franchise.name}</option>)}
                </select>
              </label>
              <label className="block space-y-1 text-sm font-medium">Student Count
                <Input required type="number" min="0" step="1" value={form.students} onChange={(event) => setForm({ ...form, students: event.target.value })} />
              </label>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block space-y-1 text-sm font-medium">Start Date
                  <Input required type="date" value={form.start} onChange={(event) => setForm({ ...form, start: event.target.value })} />
                </label>
                <label className="block space-y-1 text-sm font-medium">End Date
                  <Input required type="date" min={form.start || undefined} value={form.end} onChange={(event) => setForm({ ...form, end: event.target.value })} />
                </label>
              </div>
              <label className="block space-y-1 text-sm font-medium">Status
                <select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value })} className="w-full rounded-md border bg-white px-3 py-2">
                  <option value="Active">Active</option>
                  <option value="Inactive">Inactive</option>
                </select>
              </label>
              {error && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-700">{error}</p>}
              <div className="flex justify-end gap-2 border-t pt-4">
                <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
                <Button type="submit" disabled={saving} className="bg-red-600 hover:bg-red-700">{saving ? "Saving..." : editing ? "Save Changes" : "Create Batch"}</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
