import React, { createContext, useState, useEffect, useCallback } from "react";
import { getApi } from "@/utils/api";

export const NotificationContext = createContext();

export const NotificationProvider = ({ children }) => {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const api = getApi();

  const fetchNotifications = useCallback(async () => {
    try {
      const response = await api.get("notifications/");
      const data = Array.isArray(response.data) ? response.data : response.data?.results || [];
      setNotifications(data);
    } catch (error) {
      console.error("Error fetching notifications:", error.response?.data || error.message);
    } finally {
      setLoading(false);
    }
  }, [api]);

  const handleMarkRead = useCallback(async (id) => {
    try {
      await api.post(`notifications/${id}/mark_read/`);
      setNotifications((previous) =>
        previous.map((notification) =>
          notification.id === id ? { ...notification, is_read: true } : notification
        )
      );
    } catch (error) {
      console.error("Error marking notification as read:", error.response?.data || error.message);
    }
  }, [api]);

  const handleMarkAllRead = useCallback(async () => {
    try {
      await api.post("notifications/mark_all_read/");
      setNotifications((previous) =>
        previous.map((notification) => ({ ...notification, is_read: true }))
      );
    } catch (error) {
      console.error("Error marking all notifications as read:", error.response?.data || error.message);
    }
  }, [api]);

  useEffect(() => {
    fetchNotifications();
    const interval = setInterval(fetchNotifications, 60000);
    return () => clearInterval(interval);
  }, [fetchNotifications]);

  return (
    <NotificationContext.Provider
      value={{
        notifications,
        loading,
        fetchNotifications,
        handleMarkRead,
        handleMarkAllRead,
      }}
    >
      {children}
    </NotificationContext.Provider>
  );
};
