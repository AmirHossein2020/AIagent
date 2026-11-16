import { useState } from "react";

import "./App.css";
import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";
import { useResources } from "./crud.js";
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

// The generated CRUD controller owns record state, record identity and every
// API call. App.jsx only wires the generated pages to that controller, so an
// edit or delete updates the list from the server response immediately.
// The page labels and subtitle come from ./appConfig.js, so application copy
// can change without a second shell implementation.
const resources = {
  customer: { list: listCustomers, create: createCustomer, update: updateCustomer, remove: deleteCustomer },
  service: { list: listServices, create: createService, update: updateService, remove: deleteService },
  staff_member: { list: listStaffMembers, create: createStaffMember, update: updateStaffMember, remove: deleteStaffMember },
  appointment: { list: listAppointments, create: createAppointment, update: updateAppointment, remove: deleteAppointment },
};

export default function App() {
  const [active, setActive] = useState("customer");
  const { items, error, create, update, remove } = useResources(resources);

  return (
    <main className="app">
      <header className="app__header">
        <h1>F20 Appointment Booking</h1>
        <p className="app__subtitle">
          {APP_SUBTITLE || "Manage customer, service, staff member, appointment in one place."}
        </p>
        <nav className="tabs" aria-label="Sections">
          <button
            key="customer"
            type="button"
            className={`tab ${active === "customer" ? "tab--active" : ""}`}
            aria-current={active === "customer" ? "page" : undefined}
            onClick={() => setActive("customer")}
          >
            {PAGE_LABELS["customer"] ?? "Customers"}
          </button>
          <button
            key="service"
            type="button"
            className={`tab ${active === "service" ? "tab--active" : ""}`}
            aria-current={active === "service" ? "page" : undefined}
            onClick={() => setActive("service")}
          >
            {PAGE_LABELS["service"] ?? "Services"}
          </button>
          <button
            key="staff_member"
            type="button"
            className={`tab ${active === "staff_member" ? "tab--active" : ""}`}
            aria-current={active === "staff_member" ? "page" : undefined}
            onClick={() => setActive("staff_member")}
          >
            {PAGE_LABELS["staff_member"] ?? "Staff_members"}
          </button>
          <button
            key="appointment"
            type="button"
            className={`tab ${active === "appointment" ? "tab--active" : ""}`}
            aria-current={active === "appointment" ? "page" : undefined}
            onClick={() => setActive("appointment")}
          >
            {PAGE_LABELS["appointment"] ?? "Appointments"}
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
            onCreate={(payload) => create("customer", payload)}
            onUpdate={(record, changes) => update("customer", record, changes)}
            onDelete={(record) => remove("customer", record)}
          />
        ) : null}
        {active === "service" ? (
          <ServicePage
            items={items.service}
            onCreate={(payload) => create("service", payload)}
            onUpdate={(record, changes) => update("service", record, changes)}
            onDelete={(record) => remove("service", record)}
          />
        ) : null}
        {active === "staff_member" ? (
          <StaffMemberPage
            items={items.staff_member}
            onCreate={(payload) => create("staff_member", payload)}
            onUpdate={(record, changes) => update("staff_member", record, changes)}
            onDelete={(record) => remove("staff_member", record)}
          />
        ) : null}
        {active === "appointment" ? (
          <AppointmentPage
            items={items.appointment}
            onCreate={(payload) => create("appointment", payload)}
            onUpdate={(record, changes) => update("appointment", record, changes)}
            onDelete={(record) => remove("appointment", record)}
          />
        ) : null}
    </main>
  );
}
