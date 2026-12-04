import api, { parseError } from "../api";
import { useAuth } from "../auth";
import Badge from "../components/Badge";
import CrudPage from "../components/CrudPage";
import { formatDate, label } from "../lib/format";

const TYPES = [
  { value: "ANNUAL", label: "Annual leave" },
  { value: "SICK", label: "Sick leave" },
  { value: "CASUAL", label: "Casual leave" },
  { value: "UNPAID", label: "Unpaid leave (reduces salary)" },
];

export default function Leaves() {
  const { isAdmin } = useAuth();

  const review = async (row, action, { reload, notify }) => {
    const comment = window.prompt(`Optional comment for the employee (${action}):`, "");
    if (comment === null) return;
    try {
      await api.post(`/leaves/${row.id}/${action}/`, { admin_comment: comment });
      notify(`Request ${action === "approve" ? "approved" : "rejected"}.`);
      reload();
    } catch (err) {
      notify(parseError(err).message, "error");
    }
  };

  const fields = [
    ...(isAdmin
      ? [{ name: "employee", label: "Employee", type: "select", required: true, showWhen: "create", optionsEndpoint: "/employees/?page_size=100&status=ACTIVE", optionLabel: (e) => `${e.employee_id} - ${e.full_name}` }]
      : []),
    { name: "leave_type", label: "Leave type", type: "select", required: true, options: TYPES },
    { name: "start_date", label: "From", type: "date", required: true },
    { name: "end_date", label: "To", type: "date", required: true },
    { name: "reason", label: "Reason", type: "textarea", required: true, wide: true },
  ];

  return (
    <CrudPage
      title={isAdmin ? "Leave requests" : "My leave"}
      subtitle={isAdmin ? "Approving a request marks those weekdays as 'On leave' in attendance." : "Apply for leave and track the decision."}
      endpoint="/leaves/"
      searchPlaceholder="Search by employee or reason"
      addLabel={isAdmin ? "Add request" : "Apply for leave"}
      canCreate
      canEditRow={(r) => r.status === "PENDING"}
      canDeleteRow={(r) => r.status === "PENDING"}
      deleteLabel="Cancel"
      fields={fields}
      filters={[
        { name: "status", label: "Status", type: "select", options: [{ value: "PENDING", label: "Pending" }, { value: "APPROVED", label: "Approved" }, { value: "REJECTED", label: "Rejected" }] },
        { name: "leave_type", label: "Type", type: "select", options: TYPES },
      ]}
      rowActions={
        isAdmin
          ? (row, ctx) =>
              row.status === "PENDING" && (
                <>
                  <button className="btn primary small" onClick={() => review(row, "approve", ctx)}>Approve</button>
                  <button className="btn danger small" onClick={() => review(row, "reject", ctx)}>Reject</button>
                </>
              )
          : undefined
      }
      columns={[
        ...(isAdmin ? [{ label: "Employee", render: (r) => `${r.employee_code} - ${r.employee_name}` }] : []),
        { label: "Type", render: (r) => label(r.leave_type) },
        { label: "Dates", render: (r) => `${formatDate(r.start_date)} to ${formatDate(r.end_date)} (${r.total_days}d)` },
        { key: "reason", label: "Reason" },
        { label: "Status", render: (r) => <Badge value={r.status} /> },
        { label: "Reviewer note", render: (r) => r.admin_comment || "-" },
      ]}
    />
  );
}
