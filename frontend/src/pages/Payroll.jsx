import { useState } from "react";
import api, { downloadFile, parseError } from "../api";
import { useAuth } from "../auth";
import Badge from "../components/Badge";
import CrudPage from "../components/CrudPage";
import { MONTHS, formatMoney, monthName } from "../lib/format";

function ProcessPanel({ reload, notify }) {
  const now = new Date();
  const last = new Date(now.getFullYear(), now.getMonth() - 1, 1);
  const [month, setMonth] = useState(last.getMonth() + 1);
  const [year, setYear] = useState(last.getFullYear());
  const [busy, setBusy] = useState(false);

  const run = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/payroll/process/", { month: Number(month), year: Number(year) });
      const skipped = data.skipped.length ? ` Skipped ${data.skipped.length}: ${data.skipped.map((s) => `${s.employee_id} (${s.reason})`).join(", ")}` : "";
      notify(`${monthName(month)} ${year}: created ${data.created}, updated ${data.updated}.${skipped}`);
      reload();
    } catch (err) {
      notify(parseError(err).message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="inline-form">
      <select value={month} onChange={(e) => setMonth(e.target.value)} aria-label="Month">
        {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
      </select>
      <input type="number" value={year} min="2000" max="2100" onChange={(e) => setYear(e.target.value)} aria-label="Year" style={{ width: 90 }} />
      <button className="btn primary" disabled={busy} onClick={run}>{busy ? "Processing..." : "Process payroll"}</button>
    </div>
  );
}

export default function Payroll() {
  const { isAdmin } = useAuth();

  const payslip = async (row, { notify }) => {
    try {
      await downloadFile(`/payroll/${row.id}/payslip/`, `payslip_${row.employee_code}_${row.year}-${String(row.month).padStart(2, "0")}.pdf`);
    } catch (err) {
      notify(parseError(err).message, "error");
    }
  };

  const markPaid = async (row, { reload, notify }) => {
    try {
      await api.post(`/payroll/${row.id}/mark-paid/`);
      notify("Marked as paid. The employee can now download the payslip.");
      reload();
    } catch (err) {
      notify(parseError(err).message, "error");
    }
  };

  return (
    <CrudPage
      title={isAdmin ? "Payroll" : "My payslips"}
      subtitle={isAdmin ? "Process a month to calculate pay from salary structures, attendance and unpaid leave. Draft payrolls can be recalculated until marked as paid." : "Payslips appear here once HR has marked the month as paid."}
      endpoint="/payroll/"
      searchPlaceholder="Search by employee"
      headerActions={isAdmin ? (ctx) => <ProcessPanel {...ctx} /> : undefined}
      canDeleteRow={(r) => isAdmin && r.status === "DRAFT"}
      deleteLabel="Delete draft"
      emptyText={isAdmin ? "No payroll yet. Pick a month above and process it." : "No payslips yet."}
      filters={[
        { name: "status", label: "Status", type: "select", options: [{ value: "DRAFT", label: "Draft" }, { value: "PAID", label: "Paid" }] },
        { name: "month", label: "Month", type: "select", options: MONTHS.map((m, i) => ({ value: i + 1, label: m })) },
        { name: "year", label: "Year", type: "number" },
      ]}
      rowActions={(row, ctx) => (
        <>
          <button className="btn ghost small" onClick={() => payslip(row, ctx)}>Payslip PDF</button>
          {isAdmin && row.status === "DRAFT" && <button className="btn primary small" onClick={() => markPaid(row, ctx)}>Mark paid</button>}
        </>
      )}
      columns={[
        { label: "Period", render: (r) => `${monthName(r.month)} ${r.year}` },
        ...(isAdmin ? [{ label: "Employee", render: (r) => `${r.employee_code} - ${r.employee_name}` }] : []),
        { label: "Unpaid days", render: (r) => Number(r.unpaid_days), align: "right" },
        { label: "Gross", render: (r) => formatMoney(r.gross_earnings), align: "right" },
        { label: "Deductions", render: (r) => formatMoney(r.total_deductions), align: "right" },
        { label: "Net pay", render: (r) => <strong>{formatMoney(r.net_salary)}</strong>, align: "right" },
        { label: "Status", render: (r) => <Badge value={r.status} /> },
      ]}
    />
  );
}
