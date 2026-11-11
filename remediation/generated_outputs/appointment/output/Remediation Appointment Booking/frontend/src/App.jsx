import { useEffect, useState } from "react";

import "./App.css";
import {
  listCustomers,
  createCustomer,
  updateCustomer,
  deleteCustomer,
  listServices,
  createService,
  updateService,
  deleteService,
  listStaffMembers,
  createStaffMember,
  updateStaffMember,
  deleteStaffMember,
  listAppointments,
  createAppointment,
  updateAppointment,
  deleteAppointment,
} from "./api.js";
import CustomerPage from "./pages/CustomerPage.jsx";
import ServicePage from "./pages/ServicePage.jsx";
import StaffMemberPage from "./pages/StaffMemberPage.jsx";
import AppointmentPage from "./pages/AppointmentPage.jsx";

const loaders = {
  customer: listCustomers,
  service: listServices,
  staff_member: listStaffMembers,
  appointment: listAppointments,
};

const creators = {
  customer: createCustomer,
  service: createService,
  staff_member: createStaffMember,
  appointment: createAppointment,
};

const updaters = {
  customer: updateCustomer,
  service: updateService,
  staff_member: updateStaffMember,
  appointment: updateAppointment,
};

const deleters = {
  customer: deleteCustomer,
  service: deleteService,
  staff_member: deleteStaffMember,
  appointment: deleteAppointment,
};

const resourceNames = ["customer", "service", "staff_member", "appointment"];

export default function App() {
  const [active, setActive] = useState("customer");
  const [items, setItems] = useState({ customer: [], service: [], staff_member: [], appointment: [] });
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    Promise.all(
      resourceNames.map((name) =>
        loaders[name]().then((data) => [name, Array.isArray(data) ? data : data.results ?? []])
      )
    )
      .then((entries) => {
        if (alive) {
          setItems((current) => ({ ...current, ...Object.fromEntries(entries) }));
        }
      })
      .catch((loadError) => {
        if (alive) {
          setError(loadError.message || "Could not load records from the API.");
        }
      });
    return () => {
      alive = false;
    };
  }, []);

  async function handleCreate(resource, payload) {
    const created = await creators[resource](payload);
    setItems((current) => ({ ...current, [resource]: [created, ...current[resource]] }));
  }

  async function handleUpdate(resource, record, payload) {
    const updated = await updaters[resource](record.id, payload);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].map((entry) => (entry.id === updated.id ? updated : entry)),
    }));
  }

  async function handleDelete(resource, record) {
    await deleters[resource](record.id);
    setItems((current) => ({
      ...current,
      [resource]: current[resource].filter((entry) => entry.id !== record.id),
    }));
  }



  return (
    <main className="app">
      <header className="app__header">
        <h1>Remediation Appointment Booking</h1>
        <p className="app__subtitle">Manage customer, service, staff member, appointment in one place.</p>
        <nav className="tabs">
          <button
            key="customer"
            type="button"
            className={`tab ${active === "customer" ? "tab--active" : ""}`}
            onClick={() => setActive("customer")}
          >
            Customers
          </button>
          <button
            key="service"
            type="button"
            className={`tab ${active === "service" ? "tab--active" : ""}`}
            onClick={() => setActive("service")}
          >
            Services
          </button>
          <button
            key="staff_member"
            type="button"
            className={`tab ${active === "staff_member" ? "tab--active" : ""}`}
            onClick={() => setActive("staff_member")}
          >
            Staff_members
          </button>
          <button
            key="appointment"
            type="button"
            className={`tab ${active === "appointment" ? "tab--active" : ""}`}
            onClick={() => setActive("appointment")}
          >
            Appointments
          </button>
        </nav>
      </header>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
        {active === "customer" ? (
          <CustomerPage
            items={items.customer}
            onCreate={(payload) => handleCreate("customer", payload)}
            onUpdate={(record, payload) => handleUpdate("customer", record, payload)}
            onDelete={(record) => handleDelete("customer", record)}
          />
        ) : null}
        {active === "service" ? (
          <ServicePage
            items={items.service}
            onCreate={(payload) => handleCreate("service", payload)}
            onUpdate={(record, payload) => handleUpdate("service", record, payload)}
            onDelete={(record) => handleDelete("service", record)}
          />
        ) : null}
        {active === "staff_member" ? (
          <StaffMemberPage
            items={items.staff_member}
            onCreate={(payload) => handleCreate("staff_member", payload)}
            onUpdate={(record, payload) => handleUpdate("staff_member", record, payload)}
            onDelete={(record) => handleDelete("staff_member", record)}
          />
        ) : null}
        {active === "appointment" ? (
          <AppointmentPage
            items={items.appointment}
            onCreate={(payload) => handleCreate("appointment", payload)}
            onUpdate={(record, payload) => handleUpdate("appointment", record, payload)}
            onDelete={(record) => handleDelete("appointment", record)}
          />
        ) : null}
    </main>
  );
}
