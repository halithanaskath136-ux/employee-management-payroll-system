import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { parseError } from "../api";
import { AuthProvider } from "../auth";
import { formatMoney, formatDate } from "../lib/format";
import Login from "../pages/Login";

describe("parseError", () => {
  it("maps field errors and non-field errors", () => {
    const err = { response: { status: 400, data: { email: ["Already used."], non_field_errors: ["Bad dates."] } } };
    const parsed = parseError(err);
    expect(parsed.fields.email).toBe("Already used.");
    expect(parsed.message).toBe("Bad dates.");
  });
  it("explains network failures", () => {
    expect(parseError({}).message).toMatch(/Cannot reach the server/);
  });
});

describe("formatting", () => {
  it("formats rupees and dates", () => {
    expect(formatMoney(73600)).toContain("73,600.00");
    expect(formatDate("2026-03-05")).toMatch(/05 Mar 2026/);
  });
});

describe("Login page", () => {
  it("requires both fields before calling the server", async () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <Login />
        </AuthProvider>
      </MemoryRouter>
    );
    await userEvent.click(await screen.findByRole("button", { name: /sign in/i }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(/enter your username and password/i));
  });
});
