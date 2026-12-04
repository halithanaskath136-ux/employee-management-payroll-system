import { useState } from "react";
import api, { parseError } from "../api";
import { useAuth } from "../auth";
import Badge from "../components/Badge";
import CrudPage from "../components/CrudPage";
import { formatDate, formatTime } from "../lib/format";

const STATUSES = [
  { value: "PRESENT", label: "Present" },
  { value: "ABSENT", label: "Absent" },
  { value: "HALF_DAY", label: "Half day" },
  { value: "ON_LEAVE", label: "On leave" },
];

function CheckButtons({ reload, notify }) {
  const [busy, setBusy] = useState(false);
  const act = async (path, okText) => {
    setBusy(true);
    try {
      await api.post(`/attendance/${path}/`);
      notify(okText);
      reload();
    } catch (err) {
      notify(parseError(err).message, "error");
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <button className="btn primary" disabled={busy} onClick={() => act("check-in", "Checked in for today.")}>Check in</button>
      <button className="btn ghost" disabled={busy} onClick={() => act("check-out", "Checked out for today.")}>Check out</button>
    </>
  );
}

export default function Attendance() {
  const { isAdmin, user } = useAuth();
  const employeeOptions = { optionsEndpoint: "/employees/?page_size=100&status=ACTIVE", optionLabel: (e) => `${e.employee_id} - ${e.full_name}` };

  const fields = [
    ...(isAdmin ? [{ name: "employee", label: "Employee", type: "select", required: true, ...employeeOptions }] : []),
    { name: "date", label: "Date", type: "date", required: true },
    { name: "status", label: "Status", type: "select", required: true, options: STATUSES },
    { name: "check_in", label: "Check-in time", type: "time" },
    { name: "check_out", label: "Check-out time", type: "time" },
    { name: "notes", label: "Notes", wide: true },
  ];

  return (
    <CrudPage
      title={isAdmin ? "Attendance" : "My attendance"}
      subtitle={isAdmin ? "One record per employee per day." : `Employee ${user.employee_id || ""}`}
      endpoint="/attendance/"
      searchPlaceholder="Search by employee"
      addLabel="Add record"
      canCreate={isAdmin}
      canEditRow={() => isAdmin}
      canDeleteRow={() => isAdmin}
      fields={fields}
      headerActions={!isAdmin ? (api2) => <CheckButtons {...api2} /> : undefined}
      filters={[
        ...(isAdmin ? [{ name: "employee", label: "Employee", ...employeeOptions }] : []),
        { name: "status", label: "Status", type: "select", options: STATUSES },
        { name: "date_from", label: "From date", type: "date" },
        { name: "date_to", label: "To date", type: "date" },
      ]}
      columns={[
        { label: "Date", render: (r) => formatDate(r.date) },
        ...(isAdmin ? [{ label: "Employee", render: (r) => `${r.employee_code} - ${r.employee_name}` }] : []),
        { label: "Status", render: (r) => <Badge value={r.status} /> },
        { label: "Check-in", render: (r) => formatTime(r.check_in) },
        { label: "Check-out", render: (r) => formatTime(r.check_out) },
        { key: "notes", label: "Notes" },
      ]}
    />
  );
}
