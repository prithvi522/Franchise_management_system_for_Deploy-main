import React, { useState, useEffect, useCallback } from "react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { getApi } from "@/utils/api";
import { Eye, EyeOff } from "lucide-react";

const credentialsEmailFailureMessages = {
  staff_login_unavailable: "This email already belongs to a login account, so a second set of credentials was not sent.",
  smtp_not_configured: "SMTP is not configured. Set EMAIL_HOST_PASSWORD to a Google App Password in the backend environment.",
  smtp_authentication_failed: "Gmail SMTP authentication failed. Verify EMAIL_HOST_USER and its Google App Password.",
  smtp_connection_timeout: "The SMTP connection timed out. Check the backend host's outbound port 587 access and retry.",
  smtp_connection_failed: "The backend could not connect to Gmail SMTP. Check the SMTP host, port, and network access.",
  smtp_sender_rejected: "Gmail rejected the configured sender. Verify the official Gmail account and its Google App Password in the backend environment.",
  smtp_sender_configuration_error: "Set EMAIL_HOST_USER and DEFAULT_FROM_EMAIL to shoratinnovations@gmail.com in the backend environment.",
  smtp_recipient_rejected: "Gmail rejected the staff recipient address. Verify the staff email and try again.",
  smtp_tls_configuration_error: "Gmail SMTP requires port 587 with TLS enabled and SSL disabled.",
  smtp_backend_rejected_message: "The SMTP backend did not accept the message.",
  smtp_delivery_failed: "Check the backend logs for the SMTP failure category and try again.",
};

const getSafeStaffRequestError = (error) => {
  const data = error.response?.data;
  const allowedFields = new Set(["name", "email", "phone", "salary", "franchise", "status", "password", "send_credentials"]);
  const messages = [];

  if (typeof data?.detail === "string") messages.push(data.detail);
  if (data && typeof data === "object") {
    Object.entries(data).forEach(([field, value]) => {
      if (allowedFields.has(field)) {
        const text = Array.isArray(value) ? value.join(" ") : typeof value === "string" ? value : "";
        if (text) messages.push(`${field}: ${text}`);
      }
    });
  }

  return messages.join("\n") || "Staff could not be saved. Check the required fields and backend connection.";
};

// ===================== Staff Dialog =====================
const StaffDialog = ({ open, onClose, onSubmit, staffData, franchises, franchisesLoading, franchiseError }) => {
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    password: "",
    phone: "",
    salary: "",
    franchise: franchises?.[0]?.id || "",
    status: "Active",
  });
  const [showPassword, setShowPassword] = useState(false);
  const [sendCredentials, setSendCredentials] = useState(false);

  useEffect(() => {
    setSendCredentials(false);
    if (staffData) {
      setFormData({
        name: staffData.name || "",
        email: staffData.email?.toLowerCase() || "",
        password: "",
        phone: staffData.phone || "",
        salary: staffData.salary || "",
        franchise: staffData.franchise ?? "",
        status: staffData.status || "Active",
      });
    } else {
      setFormData({
        name: "",
        email: "",
        password: "",
        phone: "",
        salary: "",
        franchise: franchises?.[0]?.id || "",
        status: "Active",
      });
    }
  }, [staffData, franchises, open]);

  const handleChange = (e) => {
    const { name, value } = e.target;

    if (name === "phone") {
      const digitsOnly = value.replace(/\D/g, "");
      setFormData({ ...formData, [name]: digitsOnly });
    } else if (name === "email") {
      setFormData({ ...formData, [name]: value.toLowerCase() });
    } else if (name === "name") {
      // Only letters and spaces allowed
      const cleanName = value.replace(/[^A-Za-z ]/g, "");
      setFormData({ ...formData, [name]: cleanName });
    } else {
      setFormData({ ...formData, [name]: value });
    }
  };

  const handleSubmit = async () => {
    const { name, email, password, phone, salary, franchise, status } = formData;

    // Required fields
    const requiredFields = ["name", "email", "phone", "salary", "status"];
    for (let field of requiredFields) {
      if (!formData[field] || formData[field].toString().trim() === "") {
        alert(`${field.charAt(0).toUpperCase() + field.slice(1)} is required`);
        return;
      }
    }

    // Name validation
    if (name.length > 50) {
      alert("Name cannot exceed 50 characters");
      return;
    }

    // Email validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) {
      alert("Invalid email address");
      return;
    }

    // Phone validation
    const phoneRegex = /^[0-9]{10}$/;
    if (!phoneRegex.test(phone)) {
      alert("Phone number must be exactly 10 digits");
      return;
    }

    // Salary validation
    if (isNaN(salary) || Number(salary) <= 0 || salary.toString().length > 9) {
      alert("Salary must be a positive number with max 9 digits");
      return;
    }

    if (!staffData && !sendCredentials && !password.trim()) {
      alert("Password is required unless you send a one-time password setup link.");
      return;
    }

    // The checked email option creates a random server-side secret and sends a one-time setup link.
    if (!staffData && !sendCredentials && password.trim() !== "") {
      if (password.length < 8) {
        alert("Password must contain at least 8 characters");
        return;
      }
      if (password[0] !== password[0].toUpperCase()) {
        alert("Password must start with an uppercase letter");
        return;
      }
    }

    // Editing an account only validates a password when the admin entered one.
    if (staffData && password.trim() !== "") {
      if (password.length < 8) {
        alert("Password must contain at least 8 characters");
        return;
      }
      if (password[0] !== password[0].toUpperCase()) {
        alert("Password must start with an uppercase letter");
        return;
      }
    }

    try {
      const payload = {
        ...formData,
        franchise: franchise ? Number(franchise) : null,
        salary: Number(salary),
        role: "Staff",
        send_credentials: !staffData && sendCredentials,
      };

      if (!password.trim()) delete payload.password;
      if (sendCredentials) delete payload.password;
      if (staffData) delete payload.send_credentials;

      await onSubmit(payload);

      setFormData({
        name: "",
        email: "",
        password: "",
        phone: "",
        salary: "",
        franchise: franchises?.[0]?.id || "",
        status: "Active",
      });

      onClose();
    } catch (error) {
      console.error("Staff request failed with HTTP status:", error.response?.status || "network error");
      alert(getSafeStaffRequestError(error));
    }
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-2xl w-full max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{staffData ? "Edit Staff" : "Add Staff"}</DialogTitle>
        </DialogHeader>

        {franchisesLoading ? (
          <div className="space-y-3 py-6 text-center">
            <p className="text-sm text-gray-600">Loading franchise options...</p>
          </div>
        ) : (
          <>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-4">
          <div>
            <Label>Name</Label>
            <Input name="name" value={formData.name} onChange={handleChange} autoComplete="off" placeholder="Letters and spaces only" />
          </div>
          <div>
            <Label>Email</Label>
            <Input type="email" name="email" value={formData.email} onChange={handleChange} autoComplete="off" placeholder="example@mail.com" />
            {!staffData && <p className="mt-1 text-xs text-gray-500">An email already used for login is allowed; the new profile will not get a separate login.</p>}
          </div>
{(!sendCredentials || staffData) ? (
  <div className="relative">
    <Label>Password</Label>
    <Input
      type={showPassword ? "text" : "password"}
      name="password"
      value={formData.password}
      onChange={handleChange}
      autoComplete="new-password"
      placeholder={staffData ? "Leave blank to keep current password" : "8+ characters, starts uppercase"}
      className="pr-10 h-10"
    />
    <button
      type="button"
      onClick={() => setShowPassword(!showPassword)}
      className="absolute right-2 inset-y-0 flex items-center justify-center text-gray-500 mt-5"
    >
      {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
    </button>
  </div>
) : (
  <p className="self-center text-sm text-gray-600">The staff member will choose a password from a one-time setup link sent to their email.</p>
)}




          {!staffData && (
            <label className="sm:col-span-2 flex items-start gap-2 rounded-lg border bg-gray-50 p-3 text-sm">
              <input
                type="checkbox"
                checked={sendCredentials}
                onChange={(event) => setSendCredentials(event.target.checked)}
                className="mt-1"
              />
              <span>
                <span className="block font-medium">Send password setup link by email (optional)</span>
                <span className="text-xs text-gray-500">
                  Sends a one-time password setup link from shoratinnovations@gmail.com. If this email already has a login, no separate login or setup email is created.
                </span>
              </span>
            </label>
          )}
          <div>
            <Label>Phone</Label>
            <Input
              name="phone"
              value={formData.phone}
              onChange={handleChange}
              autoComplete="off"
              maxLength={10}
              placeholder="10 digits only"
            />
          </div>
          <div>
            <Label>Salary</Label>
            <Input type="number" name="salary" value={formData.salary} onChange={handleChange} placeholder="Positive number" />
          </div>
          <div>
            <Label>Status</Label>
            <select name="status" value={formData.status} onChange={handleChange} className="w-full border rounded-md p-2">
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
            </select>
          </div>
          <div>
            <Label>Franchise (optional)</Label>
            <select name="franchise" value={formData.franchise} onChange={handleChange} className="w-full border rounded-md p-2">
              <option value="">No franchise</option>
              {franchises.map((f) => (
                <option key={f.id} value={f.id}>{f.name}</option>
              ))}
            </select>
            {franchiseError && <p className="mt-1 text-xs text-amber-700">{franchiseError}</p>}
          </div>
        </div>


          </>
        )}

        <DialogFooter className="flex flex-col sm:flex-row gap-2 justify-end mt-4">
          {!franchisesLoading ? (
            <>
              <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
              <Button type="button" onClick={handleSubmit}>{staffData ? "Update Staff" : "Add Staff"}</Button>
            </>
          ) : (
            <Button type="button" variant="outline" onClick={onClose}>Close</Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// ===================== Staff Management =====================
const StaffManagement = () => {
  const [staffList, setStaffList] = useState([]);
  const [statusFilter, setStatusFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingStaff, setEditingStaff] = useState(null);
  const [franchises, setFranchises] = useState([]);
  const [emailNotice, setEmailNotice] = useState("");
  const [franchisesLoading, setFranchisesLoading] = useState(true);
  const [franchiseError, setFranchiseError] = useState("");
  const [staffLoading, setStaffLoading] = useState(true);

  const api = getApi();
  const toArray = (data) =>
    Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [];

  const loadStaffData = useCallback(async () => {
    setFranchisesLoading(true);
    setStaffLoading(true);
    setFranchiseError("");

    const [franchiseResult, staffResult] = await Promise.allSettled([
      api.get("franchise/"),
      api.get("staff/"),
    ]);

    if (franchiseResult.status === "fulfilled") {
      const loadedFranchises = toArray(franchiseResult.value.data);
      setFranchises(loadedFranchises);
      if (!loadedFranchises.length) {
        setFranchiseError("No franchises are available. Staff can still be added without one.");
      }
    } else {
      console.error("Unable to load franchises:", franchiseResult.reason);
      setFranchises([]);
      setFranchiseError(
        franchiseResult.reason?.response?.data?.detail ||
        "Franchise options could not be loaded. Staff can still be added without one."
      );
    }

    if (staffResult.status === "fulfilled") {
      setStaffList(toArray(staffResult.value.data));
    } else {
      console.error("Unable to load staff:", staffResult.reason);
      setStaffList([]);
    }

    setFranchisesLoading(false);
    setStaffLoading(false);
  }, [api]);

  useEffect(() => {
    loadStaffData();
  }, [loadStaffData]);

  const handleAddStaff = async (staffData) => {
    const res = await api.post("staff/", staffData);
    setStaffList((prev) => [...prev, res.data]);

    if (!res.data.login_account_created) {
      setEmailNotice("Staff profile created. This email already belongs to a login, so no separate staff login was created.");
    } else if (staffData.send_credentials && res.data.credentials_email_status === "sent") {
      setEmailNotice("Staff created. The one-time password setup email was accepted by the mail server.");
    } else if (staffData.send_credentials && res.data.credentials_email_status === "failed") {
      const reason = credentialsEmailFailureMessages[res.data.credentials_email_error_code] || "Check the backend logs for the SMTP failure category and try again.";
      setEmailNotice(`Staff created, but the credentials email failed. ${reason}`);
    } else {
      setEmailNotice("Staff account created. No credentials email was requested.");
    }
    return res.data;
  };

  const handleUpdateStaff = async (staffData) => {
    const res = await api.put(`staff/${editingStaff.id}/`, staffData);
    setStaffList((prev) => prev.map((s) => (s.id === editingStaff.id ? res.data : s)));
    if (res.data.login_email && res.data.login_email.toLowerCase() !== res.data.email.toLowerCase()) {
      setEmailNotice(`Staff contact email updated. The login still uses ${res.data.login_email} because the new address already has an account.`);
    }
    setEditingStaff(null);
  };

  const handleDeleteStaff = async (staff) => {
    if (!window.confirm(`Are you sure you want to delete ${staff.name}?`)) return;
    await api.delete(`staff/${staff.id}/`);
    setStaffList((prev) => prev.filter((s) => s.id !== staff.id));
  };

  const handleResendCredentials = async (staff) => {
    try {
      const res = await api.post(`staff/${staff.id}/resend-credentials/`);
      setStaffList((prev) => prev.map((item) => item.id === staff.id ? res.data : item));
      if (res.data.credentials_email_status === "sent") {
        setEmailNotice("The one-time password setup email was accepted by the mail server.");
      } else {
        const reason = credentialsEmailFailureMessages[res.data.credentials_email_error_code] || "Check backend logs for the safe failure category.";
        setEmailNotice(`Staff account remains available, but the credentials email failed. ${reason}`);
      }
    } catch (error) {
      setEmailNotice(getSafeStaffRequestError(error));
    }
  };

  const filteredStaff = staffList.filter((staff) => {
    const matchesStatus = statusFilter === "All" || staff.status === statusFilter;
    const matchesSearch = staff.name.toLowerCase().includes(search.toLowerCase());
    return matchesStatus && matchesSearch;
  });

  return (
    <Card className="p-4 shadow-lg w-full">
      <CardHeader className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 sm:gap-0">
        <CardTitle className="text-3xl font-bold">Staff Management</CardTitle>
        <Button onClick={() => { setEditingStaff(null); setDialogOpen(true); }}>
          + Add Staff
        </Button>
      </CardHeader>

      <CardContent>
        {emailNotice && (
          <div role="status" className="mb-4 rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-sm text-blue-900">
            {emailNotice}
          </div>
        )}
        <div className="flex flex-col sm:flex-row gap-4 mb-4 items-start sm:items-center">
          <Input
            placeholder="Search by name..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="max-w-sm w-full sm:w-auto"
          />
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Filter by status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="All">All</SelectItem>
              <SelectItem value="Active">Active</SelectItem>
              <SelectItem value="Inactive">Inactive</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="overflow-x-auto">
          {staffLoading ? (
            <p className="py-6 text-center text-gray-500">Loading staff...</p>
          ) : (
          <table className="min-w-full border rounded-lg table-auto">
            <thead className="bg-gray-100">
              <tr>
                <th className="p-2 text-left">Name</th>
                <th className="p-2 text-left">Phone</th>
                <th className="p-2 text-left">Salary</th>
                <th className="p-2 text-left">Status</th>
                <th className="p-2 text-left">Franchise</th>
                <th className="p-2 text-left">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredStaff.map((staff) => (
                <tr key={staff.id} className="border-b hover:bg-gray-50">
                  <td className="p-2">{staff.name}</td>
                  <td className="p-2">{staff.phone}</td>
                  <td className="p-2">₹{staff.salary}</td>
                  <td className="p-2">
                    <Badge className={staff.status === "Active" ? "bg-green-500" : "bg-red-500"}>
                      {staff.status}
                    </Badge>
                  </td>
                  <td className="p-2">{staff.franchise_name || staff.franchise?.name || "Unassigned"}</td>
                  <td className="p-2 flex flex-col sm:flex-row gap-2">
                    <Button size="sm" variant="outline" onClick={() => { setEditingStaff(staff); setDialogOpen(true); }}>
                      Edit
                    </Button>
                    {staff.login_account_created && staff.credentials_email_status === "failed" && (
                      <Button size="sm" variant="outline" onClick={() => handleResendCredentials(staff)}>
                        Resend credentials
                      </Button>
                    )}
                    <Button size="sm" variant="destructive" onClick={() => handleDeleteStaff(staff)}>
                      Delete
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          )}
        </div>
      </CardContent>

      <StaffDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        onSubmit={editingStaff ? handleUpdateStaff : handleAddStaff}
        staffData={editingStaff}
        franchises={franchises}
        franchisesLoading={franchisesLoading}
        franchiseError={franchiseError}
      />
    </Card>
  );
};

export default StaffManagement;
