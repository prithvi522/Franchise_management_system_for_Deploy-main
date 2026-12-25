import React, { useEffect, useMemo, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { getApi } from "@/utils/api";

const listFromResponse = (data) =>
  Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];

export default function EventsDashboard() {
  const [events, setEvents] = useState([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const response = await getApi().get("events/");
        if (active) setEvents(listFromResponse(response.data));
      } catch (err) {
        console.error("Unable to load events:", err);
        if (active) setError("Unable to load events. Please retry.");
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => { active = false; };
  }, []);

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();
    return events.filter((event) =>
      (status === "All" || event.status === status) &&
      (!query || event.name.toLowerCase().includes(query) ||
        event.location.toLowerCase().includes(query))
    );
  }, [events, search, status]);

  return (
    <div className="space-y-6 p-4 sm:p-6">
      <div>
        <h2 className="text-3xl font-bold">Events & Workshops</h2>
        <p className="mt-1 text-sm text-gray-500">Events published by your organisation.</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Card><CardHeader><CardTitle>Total Events</CardTitle></CardHeader><CardContent className="text-3xl font-bold">{events.length}</CardContent></Card>
        <Card><CardHeader><CardTitle>Upcoming</CardTitle></CardHeader><CardContent className="text-3xl font-bold">{events.filter((event) => event.status === "upcoming").length}</CardContent></Card>
        <Card><CardHeader><CardTitle>Completed</CardTitle></CardHeader><CardContent className="text-3xl font-bold">{events.filter((event) => event.status === "completed").length}</CardContent></Card>
      </div>

      <div className="flex flex-col gap-3 sm:flex-row">
        <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search events by name or location" className="bg-white" />
        <select value={status} onChange={(event) => setStatus(event.target.value)} className="rounded-md border bg-white px-3 py-2">
          <option value="All">All statuses</option>
          <option value="upcoming">Upcoming</option>
          <option value="completed">Completed</option>
        </select>
      </div>

      {error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      <Card className="overflow-hidden rounded-2xl">
        <CardHeader><CardTitle>Event Calendar</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">
          {loading ? <p className="py-6 text-center text-gray-500">Loading events...</p> : (
            <table className="min-w-[650px] w-full text-sm">
              <thead className="bg-gray-100 text-left text-gray-600">
                <tr>{["Event", "Location", "Start", "End", "Status"].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr>
              </thead>
              <tbody>
                {filtered.length ? filtered.map((event) => (
                  <tr key={event.id} className="border-b last:border-0 hover:bg-gray-50">
                    <td className="px-3 py-3 font-medium">{event.name}</td>
                    <td className="px-3 py-3">{event.location}</td>
                    <td className="px-3 py-3">{event.start_date}</td>
                    <td className="px-3 py-3">{event.end_date}</td>
                    <td className="px-3 py-3"><Badge variant="secondary">{event.status}</Badge></td>
                  </tr>
                )) : <tr><td colSpan={5} className="py-8 text-center text-gray-500">No events found.</td></tr>}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
