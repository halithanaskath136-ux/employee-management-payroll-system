import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { parseError } from "../api";
import { useAuth } from "../auth";
import StatCard from "../components/StatCard";
import { formatMoney } from "../lib/format";

export const COLORS = { teal: "#0f766e", amber: "#c2710c", slate: "#64748b", red: "#b42318", ink: "#1d2740" };

function Chart({ title, children }) {
  return (
    <div className="panel">
      <h2>{title}</h2>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { user, isAdmin } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/dashboard/").then((r) => setData(r.data)).catch((e) => setError(parseError(e).message));
  }, []);

  if (error) return <div className="banner error">{error}</div>;
  if (!data) return <p className="center-note">Loading dashboard...</p>;

  if (!isAdmin) {
    return (
      <section>
        <div className="page-head"><div><h1>Hello, {user.full_name}</h1><p className="muted">Your month at a glance.</p></div></div>
        {data.has_profile === false ? (
          <div className="banner error">This account has no employee profile yet. Ask HR to set it up.</div>
        ) : (
          <div className="stats">
            <StatCard title="Days present this month" value={data.days_present_this_month} />
            <StatCard title="Days absent this month" value={data.days_absent_this_month} />
            <StatCard title="Leave requests pending" value={data.pending_leaves} />
            <StatCard title="Latest net pay" value={data.latest_net_salary === null ? "-" : formatMoney(data.latest_net_salary)} note={data.latest_net_salary_period} />
            <StatCard title="Latest review rating" value={data.latest_rating ? `${data.latest_rating} / 5` : "-"} />
          </div>
        )}
      </section>
    );
  }

  const trend = data.attendance_trend.map((d) => ({ ...d, day: d.date.slice(5) }));
  return (
    <section>
      <div className="page-head"><div><h1>Dashboard</h1><p className="muted">Today across the whole company.</p></div></div>
      <div className="stats">
        <StatCard title="Active employees" value={data.total_employees} />
        <StatCard title="Departments" value={data.total_departments} />
        <StatCard title="Present today" value={data.present_today} />
        <StatCard title="On leave today" value={data.on_leave_today} />
        <StatCard title="Leave requests pending" value={data.pending_leaves} />
        <StatCard title="Payroll this month" value={formatMoney(data.payroll_this_month)} note="Net pay, all employees" />
      </div>
      <div className="grid-2">
        <Chart title="Employees by department">
          <BarChart data={data.department_headcount}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip />
            <Bar dataKey="count" name="Employees" fill={COLORS.teal} radius={[3, 3, 0, 0]} />
          </BarChart>
        </Chart>
        <Chart title="Attendance, last 7 days">
          <BarChart data={trend}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="day" /><YAxis allowDecimals={false} /><Tooltip /><Legend />
            <Bar dataKey="present" name="Present" stackId="a" fill={COLORS.teal} />
            <Bar dataKey="on_leave" name="On leave" stackId="a" fill={COLORS.slate} />
            <Bar dataKey="absent" name="Absent" stackId="a" fill={COLORS.red} />
          </BarChart>
        </Chart>
        <Chart title="Net payroll, last 6 months">
          <LineChart data={data.payroll_trend}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="label" /><YAxis tickFormatter={(v) => `${Math.round(v / 1000)}k`} />
            <Tooltip formatter={(v) => formatMoney(v)} />
            <Line type="monotone" dataKey="net" name="Net pay" stroke={COLORS.ink} strokeWidth={2} dot />
          </LineChart>
        </Chart>
      </div>
    </section>
  );
}
