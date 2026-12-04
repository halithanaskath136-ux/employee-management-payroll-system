import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

const ADMIN_NAV = [
  ["/", "Dashboard"],
  ["/employees", "Employees"],
  ["/departments", "Departments"],
  ["/attendance", "Attendance"],
  ["/leaves", "Leave requests"],
  ["/salary", "Salary structures"],
  ["/payroll", "Payroll"],
  ["/performance", "Performance"],
  ["/reports", "Reports"],
];
const EMPLOYEE_NAV = [
  ["/", "Dashboard"],
  ["/employees", "My profile"],
  ["/attendance", "My attendance"],
  ["/leaves", "My leave"],
  ["/salary", "My salary"],
  ["/payroll", "My payslips"],
  ["/performance", "My reviews"],
];

export default function Layout() {
  const { user, logout, isAdmin } = useAuth();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const items = isAdmin ? ADMIN_NAV : EMPLOYEE_NAV;

  const signOut = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="shell">
      <aside className={`sidebar ${open ? "open" : ""}`} aria-label="Main navigation">
        <div className="brand">HR &amp; Payroll</div>
        <nav>
          {items.map(([to, text]) => (
            <NavLink key={to} to={to} end={to === "/"} onClick={() => setOpen(false)}>
              {text}
            </NavLink>
          ))}
        </nav>
      </aside>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <div className="main">
        <header className="topbar">
          <button className="menu-btn" onClick={() => setOpen(!open)} aria-label="Toggle navigation">
            Menu
          </button>
          <div className="who">
            <strong>{user.full_name}</strong>
            <span>{isAdmin ? "Administrator" : user.employee_id}</span>
          </div>
          <button className="btn ghost" onClick={signOut}>
            Sign out
          </button>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
