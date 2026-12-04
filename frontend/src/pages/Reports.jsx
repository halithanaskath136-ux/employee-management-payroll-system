import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { parseError } from "../api";
import { MONTHS, formatMoney, label } from "../lib/format";

const COLORS = { teal: "#0f766e", amber: "#c2710c", slate: "#64748b", ink: "#1d2740" };
const thisYear = new Date().getFullYear();

function useReport(path, params) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const key = JSON.stringify(params);
  useEffect(() => {
    setError("");
    api.get(path, { params }).then((r) => setData(r.data)).catch((e) => setError(parseError(e).message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, key]);
  return { data, error };
}

const Err = ({ text }) => (text ? <div className="banner error">{text}</div> : null);

export default function Reports() {
  const [year, setYear] = useState(thisYear);
  const [month, setMonth] = useState(new Date().getMonth() + 1);

  const headcount = useReport("/reports/headcount/", {});
  const attendance = useReport("/reports/attendance/", { month, year });
  const payroll = useReport("/reports/payroll/", { year });
  const leaves = useReport("/reports/leaves/", { year });

  return (
    <section>
      <div className="page-head">
        <div><h1>Reports</h1><p className="muted">Pick a year and month; every section updates.</p></div>
        <div className="inline-form">
          <select value={month} onChange={(e) => setMonth(Number(e.target.value))} aria-label="Month">
            {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
          </select>
          <input type="number" min="2000" max="2100" value={year} style={{ width: 90 }} aria-label="Year"
            onChange={(e) => e.target.value && setYear(Number(e.target.value))} />
        </div>
      </div>

      <div className="panel">
        <h2>Payroll cost by month, {year}</h2>
        <Err text={payroll.error} />
        {payroll.data && (
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={payroll.data.monthly.map((m) => ({ ...m, name: MONTHS[m.month - 1].slice(0, 3) }))}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" /><YAxis tickFormatter={(v) => `${Math.round(v / 1000)}k`} />
                <Tooltip formatter={(v) => formatMoney(v)} /><Legend />
                <Bar dataKey="gross" name="Gross" fill={COLORS.slate} />
                <Bar dataKey="deductions" name="Deductions" fill={COLORS.amber} />
                <Bar dataKey="net" name="Net pay" fill={COLORS.teal} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
        {payroll.data?.by_department.length > 0 && (
          <div className="table-wrap"><table>
            <thead><tr><th>Department</th><th className="right">Net pay paid or drafted in {year}</th></tr></thead>
            <tbody>{payroll.data.by_department.map((d) => (
              <tr key={d.department}><td>{d.department}</td><td className="right">{formatMoney(d.net)}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </div>

      <div className="grid-2">
        <div className="panel">
          <h2>Headcount by department</h2>
          <Err text={headcount.error} />
          {headcount.data && (
            <div className="chart"><ResponsiveContainer width="100%" height="100%">
              <BarChart data={headcount.data.by_department} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" allowDecimals={false} /><YAxis type="category" dataKey="name" width={110} /><Tooltip />
                <Bar dataKey="count" name="Employees" fill={COLORS.teal} radius={[0, 3, 3, 0]} />
              </BarChart>
            </ResponsiveContainer></div>
          )}
        </div>
        <div className="panel">
          <h2>Leave requests, {year}</h2>
          <Err text={leaves.error} />
          {leaves.data && (
            <>
              <div className="chart small"><ResponsiveContainer width="100%" height="100%">
                <BarChart data={leaves.data.by_type.map((x) => ({ ...x, name: label(x.leave_type) }))}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip />
                  <Bar dataKey="count" name="Requests" fill={COLORS.ink} radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer></div>
              <p className="muted">
                {leaves.data.by_status.length === 0 ? "No leave requests this year." :
                  leaves.data.by_status.map((s) => `${label(s.status)}: ${s.count}`).join(" - ")}
              </p>
            </>
          )}
        </div>
      </div>

      <div className="panel">
        <h2>Attendance summary, {MONTHS[month - 1]} {year}</h2>
        <Err text={attendance.error} />
        <div className="table-wrap"><table>
          <thead><tr><th>ID</th><th>Name</th><th>Department</th><th className="right">Present</th><th className="right">Half day</th><th className="right">On leave</th><th className="right">Absent</th></tr></thead>
          <tbody>
            {attendance.data?.rows.length === 0 && <tr><td colSpan={7} className="empty">No active employees.</td></tr>}
            {attendance.data?.rows.map((r) => (
              <tr key={r.employee_id}>
                <td>{r.employee_id}</td><td>{r.name}</td><td>{r.department}</td>
                <td className="right">{r.present}</td><td className="right">{r.half_day}</td>
                <td className="right">{r.on_leave}</td><td className="right">{r.absent}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </div>
    </section>
  );
}
