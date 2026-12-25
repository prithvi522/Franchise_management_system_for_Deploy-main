import React, { useEffect, useMemo, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { getApi } from "@/utils/api";

const money = (value) =>
  `₹${Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
const listFromResponse = (data) =>
  Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];

export default function PaymentBilling() {
  const [students, setStudents] = useState([]);
  const [franchises, setFranchises] = useState([]);
  const [query, setQuery] = useState("");
  const [franchiseFilter, setFranchiseFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const requests = [getApi().get("students/")];
        requests.push(getApi().get("franchise/"));
        const results = await Promise.all(requests);
        if (!active) return;
        setStudents(listFromResponse(results[0].data));
        setFranchises(listFromResponse(results[1].data));
      } catch (err) {
        console.error("Unable to load fee information:", err);
        if (active) setError(err?.response?.data?.detail || "Unable to load fee information.");
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => { active = false; };
  }, []);

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return students.filter((student) => {
      const name = String(student.name || "");
      const email = String(student.email || "");
      const franchise = String(student.franchise || "");
      const paid = Number(student.fees_paid || 0);
      const total = Number(student.total_fees || 0);
      const matchesSearch = !q || [name, email, franchise].some((v) => v.toLowerCase().includes(q));
      const matchesFranchise = franchiseFilter === "All" || franchise === franchiseFilter;
      return matchesSearch && matchesFranchise;
    }).map((student) => ({
      ...student,
      paid: Number(student.fees_paid || 0),
      total: Number(student.total_fees || 0),
      pending: Number(student.total_fees || 0) - Number(student.fees_paid || 0),
    }));
  }, [students, query, franchiseFilter]);

  const totals = rows.reduce((acc, student) => ({
    total: acc.total + student.total,
    paid: acc.paid + student.paid,
    pending: acc.pending + student.pending,
  }), { total: 0, paid: 0, pending: 0 });

  return (
    <div className="space-y-6 p-4 sm:p-6">
      <div>
        <h1 className="text-3xl font-bold">Payments & Billing</h1>
        <p className="mt-1 text-sm text-gray-500">Fee balances from registered student records.</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Card><CardHeader><CardTitle>Total Fees</CardTitle></CardHeader><CardContent className="text-2xl font-bold">{money(totals.total)}</CardContent></Card>
        <Card><CardHeader><CardTitle>Fees Paid</CardTitle></CardHeader><CardContent className="text-2xl font-bold text-green-700">{money(totals.paid)}</CardContent></Card>
        <Card><CardHeader><CardTitle>Pending Fees</CardTitle></CardHeader><CardContent className="text-2xl font-bold text-red-600">{money(totals.pending)}</CardContent></Card>
      </div>

      <div className="flex flex-col gap-3 sm:flex-row">
        <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search student, email or franchise" className="bg-white" />
        <select value={franchiseFilter} onChange={(event) => setFranchiseFilter(event.target.value)} className="rounded-md border bg-white px-3 py-2">
          <option value="All">All franchises</option>
          {franchises.map((franchise) => <option key={franchise.id} value={franchise.name}>{franchise.name}</option>)}
        </select>
      </div>

      {error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      <Card className="overflow-hidden rounded-2xl">
        <CardHeader><CardTitle>Student Fee Balances</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">
          {loading ? <p className="py-6 text-center text-gray-500">Loading fee balances...</p> : (
            <table className="min-w-[700px] w-full text-sm">
              <thead className="bg-gray-100 text-left text-gray-600">
                <tr>{["Student", "Franchise", "Total Fees", "Paid", "Pending"].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr>
              </thead>
              <tbody>
                {rows.length ? rows.map((student) => (
                  <tr key={student.id} className="border-b last:border-0 hover:bg-gray-50">
                    <td className="px-3 py-3"><div className="font-medium">{student.name}</div><div className="text-xs text-gray-500">{student.email}</div></td>
                    <td className="px-3 py-3">{student.franchise || "Unassigned"}</td>
                    <td className="px-3 py-3">{money(student.total)}</td>
                    <td className="px-3 py-3 text-green-700">{money(student.paid)}</td>
                    <td className="px-3 py-3 font-semibold text-red-600">{money(student.pending)}</td>
                  </tr>
                )) : <tr><td colSpan={5} className="py-8 text-center text-gray-500">No student fee records found.</td></tr>}
              </tbody>
              <tfoot className="bg-gray-50 font-semibold">
                <tr><td className="px-3 py-3" colSpan={2}>Filtered total</td><td className="px-3 py-3">{money(totals.total)}</td><td className="px-3 py-3">{money(totals.paid)}</td><td className="px-3 py-3">{money(totals.pending)}</td></tr>
              </tfoot>
            </table>
          )}
        </CardContent>
      </Card>

      <p className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
        This page reports the current fee totals stored on student profiles. The repository does not yet implement a payment transaction ledger, receipt generation, or online payment collection.
      </p>
    </div>
  );
}
