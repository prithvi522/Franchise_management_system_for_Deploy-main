import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { getApi } from "@/utils/api";

const formatINR = (value) =>
  `₹${Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

const listFromResponse = (data) =>
  Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];

const normalizeStudent = (student) => ({
  ...student,
  fees_paid: Number(student.fees_paid || 0),
  total_fees: Number(student.total_fees || 0),
  fees_pending: Math.max(0, Number(student.total_fees || 0) - Number(student.fees_paid || 0)),
  batch_name: student.batch_name || (student.batch ? `Batch #${student.batch}` : ""),
  course_name: student.course_name || (student.course ? `Course #${student.course}` : ""),
  franchise_name: student.franchise || "",
});

const EMPTY_FORM = {
  name: "",
  email: "",
  phone: "",
  course: "",
  batch: "",
  franchise_id: "",
  total_fees: "0",
  fees_paid: "0",
  status: "Active",
};

export default function StudentManagement() {
  const [rows, setRows] = useState([]);
  const [courses, setCourses] = useState([]);
  const [batches, setBatches] = useState([]);
  const [franchises, setFranchises] = useState([]);
  const [selectedFranchise, setSelectedFranchise] = useState("All");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingStudent, setEditingStudent] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);

  const api = getApi();

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [studentsResult, coursesResult, batchesResult, franchisesResult] =
        await Promise.allSettled([
          api.get("students/"),
          api.get("courses/"),
          api.get("batches/"),
          api.get("franchise/"),
        ]);

      if (studentsResult.status !== "fulfilled") {
        throw studentsResult.reason;
      }

      setRows(listFromResponse(studentsResult.value.data).map(normalizeStudent));
      setCourses(
        coursesResult.status === "fulfilled"
          ? listFromResponse(coursesResult.value.data)
          : []
      );
      setBatches(
        batchesResult.status === "fulfilled"
          ? listFromResponse(batchesResult.value.data)
          : []
      );
      setFranchises(
        franchisesResult.status === "fulfilled"
          ? listFromResponse(franchisesResult.value.data)
          : []
      );

      const optionalErrors = [
        coursesResult,
        batchesResult,
        franchisesResult,
      ].some((result) => result.status === "rejected");
      if (optionalErrors) {
        setError("Some assignment lists could not be loaded. Student registration is still available without course or batch assignment.");
      }
    } catch (err) {
      console.error("Failed to load student management data:", err);
      setError(
        err?.response?.data?.detail ||
          "Could not load students. Check your connection and try again."
      );
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const filteredRows = useMemo(() => {
    const query = search.trim().toLowerCase();
    return rows.filter((student) => {
      const matchesFranchise =
        selectedFranchise === "All" ||
        (selectedFranchise === "__unassigned__"
          ? !student.franchise_name
          : student.franchise_name === selectedFranchise);
      const matchesSearch =
        !query ||
        [student.name, student.email, student.phone, student.course_name, student.batch_name]
          .some((value) => String(value || "").toLowerCase().includes(query));
      return matchesFranchise && matchesSearch;
    });
  }, [rows, search, selectedFranchise]);

  const openCreate = () => {
    setEditingStudent(null);
    setForm(EMPTY_FORM);
    setError("");
    setDialogOpen(true);
  };

  const openEdit = (student) => {
    const franchise = franchises.find((item) => item.name === student.franchise_name);
    setEditingStudent(student);
    setForm({
      name: student.name || "",
      email: student.email || "",
      phone: student.phone || "",
      course: student.course ? String(student.course) : "",
      batch: student.batch ? String(student.batch) : "",
      franchise_id: franchise ? String(franchise.id) : student.franchise_name ? "__preserve__" : "",
      total_fees: String(student.total_fees ?? 0),
      fees_paid: String(student.fees_paid ?? 0),
      status: student.status || "Active",
    });
    setError("");
    setDialogOpen(true);
  };

  const handleSave = async (event) => {
    event.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.phone.trim()) {
      setError("Name, email and phone are required.");
      return;
    }

    const payload = {
      name: form.name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim(),
      course: form.course ? Number(form.course) : null,
      batch: form.batch ? Number(form.batch) : null,
      total_fees: Number(form.total_fees || 0),
      fees_paid: Number(form.fees_paid || 0),
      status: form.status,
    };

    if (form.franchise_id !== "__preserve__") {
      payload.franchise_id = form.franchise_id ? Number(form.franchise_id) : null;
    }

    if (
      !Number.isFinite(payload.total_fees) ||
      !Number.isFinite(payload.fees_paid) ||
      payload.total_fees < 0 ||
      payload.fees_paid < 0 ||
      payload.fees_paid > payload.total_fees
    ) {
      setError("Fees must be non-negative, and fees paid cannot exceed total fees.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      const response = editingStudent
        ? await api.patch(`students/${editingStudent.id}/`, payload)
        : await api.post("students/", payload);

      const saved = normalizeStudent(response.data);
      setRows((previous) =>
        editingStudent
          ? previous.map((item) => (item.id === saved.id ? saved : item))
          : [saved, ...previous]
      );
      setDialogOpen(false);
      setEditingStudent(null);
      setForm(EMPTY_FORM);
    } catch (err) {
      console.error("Failed to save student:", err);
      const details = err?.response?.data;
      setError(
        typeof details === "object"
          ? Object.entries(details)
              .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`)
              .join(" | ")
          : details || "Unable to save student. Please try again."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (student) => {
    if (!window.confirm(`Delete student "${student.name}"? This cannot be undone.`)) return;
    try {
      await api.delete(`students/${student.id}/`);
      setRows((previous) => previous.filter((item) => item.id !== student.id));
    } catch (err) {
      console.error("Failed to delete student:", err);
      setError(err?.response?.data?.detail || "Unable to delete this student.");
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-4 text-gray-900 sm:p-6">
      <main className="mx-auto max-w-7xl space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-3xl font-bold">Students Management</h2>
            <p className="mt-1 text-sm text-gray-500">
              Register students now and assign courses or batches later.
            </p>
          </div>
          <Button onClick={openCreate} className="bg-red-600 hover:bg-red-700">
            + Add Student
          </Button>
        </div>

        {error && (
          <div role="alert" className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
            {error}
          </div>
        )}

        <div className="flex flex-col gap-2 sm:flex-row sm:justify-end">
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by name, email, phone, course or batch"
            className="w-full bg-white sm:max-w-sm"
          />
          <select
            value={selectedFranchise}
            onChange={(event) => setSelectedFranchise(event.target.value)}
            className="rounded-lg border bg-white px-3 py-2 text-sm shadow-sm"
            aria-label="Filter students by franchise"
          >
            <option value="All">All Franchises</option>
            {franchises.map((franchise) => (
              <option key={franchise.id} value={franchise.name}>
                {franchise.name}
              </option>
            ))}
            <option value="__unassigned__">Unassigned Franchise</option>
          </select>
        </div>

        <Card className="mt-2 overflow-hidden rounded-2xl shadow-lg">
          <CardHeader className="border-b bg-white">
            <CardTitle className="text-2xl font-semibold">Students</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-100">
                  <tr>
                    {["Name", "Email", "Phone", "Course", "Batch", "Franchise", "Fees Paid", "Pending", "Status", "Actions"].map((heading) => (
                      <th key={heading} className="whitespace-nowrap px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 bg-white">
                  {loading ? (
                    <tr><td colSpan={10} className="py-8 text-center text-gray-500">Loading students...</td></tr>
                  ) : filteredRows.length === 0 ? (
                    <tr><td colSpan={10} className="py-8 text-center text-gray-500">No students found.</td></tr>
                  ) : (
                    filteredRows.map((student, index) => (
                      <tr key={student.id} className={index % 2 === 0 ? "bg-white hover:bg-gray-50" : "bg-gray-50 hover:bg-gray-100"}>
                        <td className="whitespace-nowrap px-4 py-3 font-medium">{student.name}</td>
                        <td className="px-4 py-3">{student.email}</td>
                        <td className="whitespace-nowrap px-4 py-3">{student.phone}</td>
                        <td className="px-4 py-3">{student.course_name || <span className="text-gray-400">Not assigned</span>}</td>
                        <td className="px-4 py-3">{student.batch_name || <span className="text-gray-400">Not assigned</span>}</td>
                        <td className="px-4 py-3">{student.franchise_name || <span className="text-gray-400">Not assigned</span>}</td>
                        <td className="whitespace-nowrap px-4 py-3">{formatINR(student.fees_paid)}</td>
                        <td className="whitespace-nowrap px-4 py-3">{formatINR(student.fees_pending)}</td>
                        <td className="px-4 py-3">
                          <Badge className={student.status === "Active" ? "bg-green-600 text-white" : "bg-gray-500 text-white"}>
                            {student.status}
                          </Badge>
                        </td>
                        <td className="whitespace-nowrap px-4 py-3">
                          <div className="flex gap-2">
                            <Button size="sm" variant="outline" onClick={() => openEdit(student)}>Edit</Button>
                            <Button size="sm" variant="destructive" onClick={() => handleDelete(student)}>Delete</Button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </main>

      {dialogOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" role="presentation">
          <div role="dialog" aria-modal="true" aria-labelledby="student-dialog-title" className="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl">
            <div className="mb-5 flex items-center justify-between gap-3">
              <h3 id="student-dialog-title" className="text-xl font-bold">
                {editingStudent ? "Edit Student" : "Register New Student"}
              </h3>
              <button type="button" onClick={() => setDialogOpen(false)} className="rounded-md px-2 py-1 text-gray-500 hover:bg-gray-100" aria-label="Close dialog">✕</button>
            </div>
            <form onSubmit={handleSave} className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="space-y-1 text-sm font-medium">Full Name
                  <Input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
                </label>
                <label className="space-y-1 text-sm font-medium">Email
                  <Input required type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
                </label>
                <label className="space-y-1 text-sm font-medium">Phone
                  <Input required type="tel" value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} />
                </label>
                <label className="space-y-1 text-sm font-medium">Status
                  <select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value })} className="w-full rounded-md border bg-white px-3 py-2">
                    <option value="Active">Active</option>
                    <option value="Inactive">Inactive</option>
                  </select>
                </label>
                <label className="space-y-1 text-sm font-medium">Course (optional)
                  <select value={form.course} onChange={(event) => setForm({ ...form, course: event.target.value })} className="w-full rounded-md border bg-white px-3 py-2">
                    <option value="">No course assigned yet</option>
                    {courses.map((course) => <option key={course.id} value={course.id}>{course.name}</option>)}
                  </select>
                </label>
                <label className="space-y-1 text-sm font-medium">Batch (optional)
                  <select value={form.batch} onChange={(event) => setForm({ ...form, batch: event.target.value })} className="w-full rounded-md border bg-white px-3 py-2">
                    <option value="">No batch assigned yet</option>
                    {batches.map((batch) => <option key={batch.id} value={batch.id}>{batch.name}</option>)}
                  </select>
                </label>
                <label className="space-y-1 text-sm font-medium">Franchise (optional)
                  <select value={form.franchise_id} onChange={(event) => setForm({ ...form, franchise_id: event.target.value })} className="w-full rounded-md border bg-white px-3 py-2">
                    <option value="">No franchise assigned yet</option>
                    {form.franchise_id === "__preserve__" && <option value="__preserve__">Keep existing: {editingStudent?.franchise_name}</option>}
                    {franchises.map((franchise) => <option key={franchise.id} value={franchise.id}>{franchise.name}</option>)}
                  </select>
                </label>
                <label className="space-y-1 text-sm font-medium">Total Fees
                  <Input type="number" min="0" step="0.01" value={form.total_fees} onChange={(event) => setForm({ ...form, total_fees: event.target.value })} />
                </label>
                <label className="space-y-1 text-sm font-medium">Fees Paid
                  <Input type="number" min="0" step="0.01" value={form.fees_paid} onChange={(event) => setForm({ ...form, fees_paid: event.target.value })} />
                </label>
              </div>
              <p className="text-xs text-gray-500">
                Course, batch and franchise can be left unassigned and updated later.
              </p>
              {error && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-700">{error}</p>}
              <div className="flex justify-end gap-2 border-t pt-4">
                <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
                <Button type="submit" disabled={saving} className="bg-red-600 hover:bg-red-700">
                  {saving ? "Saving..." : editingStudent ? "Save Changes" : "Register Student"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
