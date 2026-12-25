import React, { useCallback, useEffect, useState } from "react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Search, UserPlus, Edit, Trash2 } from "lucide-react";
import { getApi } from "@/utils/api";

const formatINR = (value) => `₹${Number(value || 0).toLocaleString("en-IN")}`;
const listFromResponse = (data) =>
  Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];

const StatusBadge = ({ status }) => (
  <Badge
    variant={status === "Active" ? "default" : "secondary"}
    className={status === "Active" ? "bg-green-600 hover:bg-green-600" : "bg-gray-400 hover:bg-gray-400"}
  >
    {status}
  </Badge>
);

const EMPTY_FORM = {
  name: "",
  email: "",
  phone: "",
  course: "",
  batch: "",
  fees_paid: "0",
  total_fees: "0",
  status: "Active",
};

function StudentDialog({ onSave, courses, batches, student }) {
  const [open, setOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState(EMPTY_FORM);
  const isEdit = Boolean(student);

  useEffect(() => {
    if (!open) return;
    setError("");
    if (student) {
      setForm({
        name: student.name || "",
        email: student.email || "",
        phone: student.phone || "",
        course: student.course ? String(student.course) : "",
        batch: student.batch ? String(student.batch) : "",
        fees_paid: String(student.fees_paid ?? 0),
        total_fees: String(student.total_fees ?? 0),
        status: student.status || "Active",
      });
    } else {
      setForm(EMPTY_FORM);
    }
  }, [open, student]);

  const handleSave = async (event) => {
    event.preventDefault();
    if (!form.name.trim() || !form.email.trim() || !form.phone.trim()) {
      setError("Name, email and phone are required.");
      return;
    }

    const totalFees = Number(form.total_fees || 0);
    const feesPaid = Number(form.fees_paid || 0);
    if (!Number.isFinite(totalFees) || !Number.isFinite(feesPaid) || totalFees < 0 || feesPaid < 0 || feesPaid > totalFees) {
      setError("Fees must be non-negative, and fees paid cannot exceed total fees.");
      return;
    }

    const payload = {
      name: form.name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim(),
      course: form.course ? Number(form.course) : null,
      batch: form.batch ? Number(form.batch) : null,
      fees_paid: feesPaid,
      total_fees: totalFees,
      status: form.status,
    };

    setSaving(true);
    setError("");
    try {
      const api = getApi();
      const response = isEdit
        ? await api.patch(`students/${student.id}/`, payload)
        : await api.post("students/", payload);
      onSave(response.data);
      setOpen(false);
    } catch (err) {
      console.error("Failed to save student:", err);
      const details = err?.response?.data;
      setError(
        typeof details === "object"
          ? Object.entries(details).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`).join(" | ")
          : details || "Unable to save student. Please try again."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          size="sm"
          className={isEdit ? "flex items-center gap-1 rounded-xl bg-gray-200 text-gray-800 hover:bg-gray-300" : "flex items-center gap-1 rounded-xl bg-red-600 text-white hover:bg-red-700"}
        >
          {isEdit ? <Edit className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />}
          {isEdit ? "Edit" : "Add Student"}
        </Button>
      </DialogTrigger>

      <DialogContent className="max-h-[90vh] overflow-y-auto rounded-2xl sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{isEdit ? "Edit Student" : "Register New Student"}</DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSave} className="grid gap-4 py-2">
          {["name", "email", "phone"].map((field) => (
            <div key={field} className="grid grid-cols-1 items-center gap-2 sm:grid-cols-4">
              <Label className="capitalize sm:text-right">{field}</Label>
              <Input
                required
                type={field === "email" ? "email" : field === "phone" ? "tel" : "text"}
                className="sm:col-span-3"
                value={form[field]}
                onChange={(event) => setForm({ ...form, [field]: event.target.value })}
              />
            </div>
          ))}

          <div className="grid grid-cols-1 items-center gap-2 sm:grid-cols-4">
            <Label className="sm:text-right">Course (optional)</Label>
            <select
              value={form.course}
              onChange={(event) => setForm({ ...form, course: event.target.value })}
              className="rounded-md border bg-white px-3 py-2 sm:col-span-3"
            >
              <option value="">No course assigned yet</option>
              {courses.map((course) => <option key={course.id} value={course.id}>{course.name}</option>)}
            </select>
          </div>

          <div className="grid grid-cols-1 items-center gap-2 sm:grid-cols-4">
            <Label className="sm:text-right">Batch (optional)</Label>
            <select
              value={form.batch}
              onChange={(event) => setForm({ ...form, batch: event.target.value })}
              className="rounded-md border bg-white px-3 py-2 sm:col-span-3"
            >
              <option value="">No batch assigned yet</option>
              {batches.map((batch) => <option key={batch.id} value={batch.id}>{batch.name}</option>)}
            </select>
          </div>

          <div className="grid grid-cols-1 items-center gap-2 sm:grid-cols-4">
            <Label className="sm:text-right">Status</Label>
            <select
              value={form.status}
              onChange={(event) => setForm({ ...form, status: event.target.value })}
              className="rounded-md border bg-white px-3 py-2 sm:col-span-3"
            >
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
            </select>
          </div>

          {["total_fees", "fees_paid"].map((field) => (
            <div key={field} className="grid grid-cols-1 items-center gap-2 sm:grid-cols-4">
              <Label className="capitalize sm:text-right">{field.replace(/_/g, " ")}</Label>
              <Input
                type="number"
                min="0"
                step="0.01"
                className="sm:col-span-3"
                value={form[field]}
                onChange={(event) => setForm({ ...form, [field]: event.target.value })}
              />
            </div>
          ))}

          <p className="text-xs text-gray-500">
            Course and batch can be left unassigned and selected later.
          </p>
          {error && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-700">{error}</p>}
          <div className="mt-2 flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={saving} className="rounded-2xl bg-red-600 hover:bg-red-700">
              {saving ? "Saving..." : "Save"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export default function StudentManagement() {
  const [rows, setRows] = useState([]);
  const [batches, setBatches] = useState([]);
  const [courses, setCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const api = getApi();
      const [studentsResult, batchesResult, coursesResult] = await Promise.allSettled([
        api.get("students/"),
        api.get("batches/"),
        api.get("courses/"),
      ]);
      if (studentsResult.status !== "fulfilled") throw studentsResult.reason;

      setRows(listFromResponse(studentsResult.value.data));
      setBatches(batchesResult.status === "fulfilled" ? listFromResponse(batchesResult.value.data) : []);
      setCourses(coursesResult.status === "fulfilled" ? listFromResponse(coursesResult.value.data) : []);

      if (batchesResult.status === "rejected" || coursesResult.status === "rejected") {
        setError("Course or batch options could not be loaded. You can still register a student without either assignment.");
      }
    } catch (err) {
      console.error("Failed to fetch student data:", err);
      setError(err?.response?.data?.detail || "Unable to load students. Please try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleDelete = async (id) => {
    if (!window.confirm("Are you sure you want to delete this student?")) return;
    try {
      await getApi().delete(`students/${id}/`);
      setRows((previous) => previous.filter((row) => row.id !== id));
    } catch (err) {
      console.error("Failed to delete student:", err);
      setError(err?.response?.data?.detail || "Unable to delete student.");
    }
  };

  const filtered = rows.filter((student) => {
    const query = search.trim().toLowerCase();
    return !query || [student.name, student.email, student.phone]
      .some((value) => String(value || "").toLowerCase().includes(query));
  });

  const saveRow = (saved) => {
    setRows((previous) => [
      saved,
      ...previous.filter((row) => row.id !== saved.id),
    ]);
  };

  return (
    <div className="min-h-screen bg-white text-gray-900">
      <header className="sticky top-0 z-10 border-b bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-col items-center gap-3 px-4 py-4 sm:flex-row">
          <div>
            <h1 className="text-3xl font-bold">Student Management</h1>
            <p className="text-sm text-gray-500">Register students before assigning a course or batch.</p>
          </div>
          <div className="ml-auto flex w-full flex-col items-center gap-2 sm:w-auto sm:flex-row">
            <StudentDialog onSave={saveRow} batches={batches} courses={courses} />
            <div className="relative w-full sm:w-64">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <Input
                placeholder="Search by name or email"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                className="rounded-2xl pl-8"
              />
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl p-4">
        {error && <div role="alert" className="mb-4 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">{error}</div>}
        <Card className="rounded-2xl shadow-sm">
          <CardHeader><CardTitle className="text-lg sm:text-xl">Student List</CardTitle></CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="min-w-[850px] w-full border-collapse text-sm">
                <thead className="text-left text-gray-500">
                  <tr className="border-b text-xs sm:text-sm">
                    {["Name", "Course", "Batch", "Fees Paid", "Total Fees", "Remaining", "Status", "Actions"].map((heading) => (
                      <th key={heading} className="p-2">{heading}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr><td colSpan={8} className="py-6 text-center text-gray-500">Loading students...</td></tr>
                  ) : filtered.length === 0 ? (
                    <tr><td colSpan={8} className="py-6 text-center text-gray-500">No students yet</td></tr>
                  ) : filtered.map((student) => (
                    <tr key={student.id} className="border-b text-xs hover:bg-gray-50 sm:text-sm">
                      <td className="p-2">{student.name}<br /><span className="text-gray-500">{student.email}</span></td>
                      <td className="p-2">{student.course_name || (student.course ? `Course #${student.course}` : <span className="text-gray-400">Not assigned</span>)}</td>
                      <td className="p-2">{student.batch_name || (student.batch ? `Batch #${student.batch}` : <span className="text-gray-400">Not assigned</span>)}</td>
                      <td className="p-2">{formatINR(student.fees_paid)}</td>
                      <td className="p-2">{formatINR(student.total_fees)}</td>
                      <td className="p-2">{formatINR(Number(student.total_fees || 0) - Number(student.fees_paid || 0))}</td>
                      <td className="p-2"><StatusBadge status={student.status} /></td>
                      <td className="p-2">
                        <div className="flex flex-wrap gap-2">
                          <StudentDialog student={student} onSave={saveRow} batches={batches} courses={courses} />
                          <Button variant="destructive" size="sm" className="flex items-center gap-1" onClick={() => handleDelete(student.id)}>
                            <Trash2 className="h-4 w-4" /> Delete
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
