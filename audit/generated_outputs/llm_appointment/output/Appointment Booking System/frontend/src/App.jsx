import React, { useState, useEffect } from "react";
import "./App.css";

import AppointmentPage from "./pages/AppointmentPage.jsx";
import ServicePage from "./pages/ServicePage.jsx";
import StaffMemberPage from "./pages/StaffMemberPage.jsx";
import CustomerPage from "./pages/CustomerPage.jsx";

import {
  listAppointments,
  createAppointment,
  updateAppointment,
  deleteAppointment,
  listServices,
  createService,
  updateService,
  deleteService,
  listStaffMembers,
  createStaffMember,
  updateStaffMember,
  deleteStaffMember,
  listCustomers,
  createCustomer,
  updateCustomer,
  deleteCustomer,
} from "./api.js";

export default function App() {
  const [appointments, setAppointments] = useState([]);
  const [services, setServices] = useState([]);
  const [staffMembers, setStaffMembers] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [error, setError] = useState("");

  // Fetch all resources on mount
  useEffect(() => {
    const fetchAll = async () => {
      try {
        const [
          appts,
          svcs,
          staff,
          custs,
        ] = await Promise.all([
          listAppointments(),
          listServices(),
          listStaffMembers(),
          listCustomers(),
        ]);
        setAppointments(appts);
        setServices(svcs);
        setStaffMembers(staff);
        setCustomers(custs);
      } catch (e) {
        setError(e.message || "Failed to load data.");
      }
    };
    fetchAll();
  }, []);

  // Appointment handlers
  const handleCreateAppointment = async (item) => {
    try {
      const newItem = await createAppointment(item);
      setAppointments((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create appointment.");
    }
  };

  const handleUpdateAppointment = async (item, updates) => {
    try {
      const updated = await updateAppointment(item, updates);
      setAppointments((prev) =>
        prev.map((a) => (a.id === updated.id ? updated : a))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update appointment.");
    }
  };

  const handleDeleteAppointment = async (item) => {
    try {
      await deleteAppointment(item);
      setAppointments((prev) => prev.filter((a) => a.id !== item.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete appointment.");
    }
  };

  const handleToggleAppointment = async (item) => {
    try {
      const toggled = await updateAppointment(item, {
        status: item.status === "confirmed" ? "cancelled" : "confirmed",
      });
      setAppointments((prev) =>
        prev.map((a) => (a.id === toggled.id ? toggled : a))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to toggle appointment status.");
    }
  };

  // Service handlers
  const handleCreateService = async (item) => {
    try {
      const newItem = await createService(item);
      setServices((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create service.");
    }
  };

  const handleUpdateService = async (item, updates) => {
    try {
      const updated = await updateService(item, updates);
      setServices((prev) =>
        prev.map((s) => (s.id === updated.id ? updated : s))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update service.");
    }
  };

  const handleDeleteService = async (item) => {
    try {
      await deleteService(item);
      setServices((prev) => prev.filter((s) => s.id !== item.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete service.");
    }
  };

  // StaffMember handlers
  const handleCreateStaffMember = async (item) => {
    try {
      const newItem = await createStaffMember(item);
      setStaffMembers((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create staff member.");
    }
  };

  const handleUpdateStaffMember = async (item, updates) => {
    try {
      const updated = await updateStaffMember(item, updates);
      setStaffMembers((prev) =>
        prev.map((s) => (s.id === updated.id ? updated : s))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update staff member.");
    }
  };

  const handleDeleteStaffMember = async (item) => {
    try {
      await deleteStaffMember(item);
      setStaffMembers((prev) => prev.filter((s) => s.id !== item.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete staff member.");
    }
  };

  // Customer handlers
  const handleCreateCustomer = async (item) => {
    try {
      const newItem = await createCustomer(item);
      setCustomers((prev) => [...prev, newItem]);
      setError("");
    } catch (e) {
      setError(e.message || "Failed to create customer.");
    }
  };

  const handleUpdateCustomer = async (item, updates) => {
    try {
      const updated = await updateCustomer(item, updates);
      setCustomers((prev) =>
        prev.map((c) => (c.id === updated.id ? updated : c))
      );
      setError("");
    } catch (e) {
      setError(e.message || "Failed to update customer.");
    }
  };

  const handleDeleteCustomer = async (item) => {
    try {
      await deleteCustomer(item);
      setCustomers((prev) => prev.filter((c) => c.id !== item.id));
      setError("");
    } catch (e) {
      setError(e.message || "Failed to delete customer.");
    }
  };

  return (
    <div className="App">
      <h1>Appointment Booking System</h1>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <AppointmentPage
        items={appointments}
        onCreate={handleCreateAppointment}
        onUpdate={handleUpdateAppointment}
        onDelete={handleDeleteAppointment}
        onToggle={handleToggleAppointment}
      />
      <ServicePage
        items={services}
        onCreate={handleCreateService}
        onUpdate={handleUpdateService}
        onDelete={handleDeleteService}
        onToggle={() => {}}
      />
      <StaffMemberPage
        items={staffMembers}
        onCreate={handleCreateStaffMember}
        onUpdate={handleUpdateStaffMember}
        onDelete={handleDeleteStaffMember}
        onToggle={() => {}}
      />
      <CustomerPage
        items={customers}
        onCreate={handleCreateCustomer}
        onUpdate={handleUpdateCustomer}
        onDelete={handleDeleteCustomer}
        onToggle={() => {}}
      />
    </div>
  );
}