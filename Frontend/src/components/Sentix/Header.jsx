import { useState } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { FiBell as Bell, FiFilm as Film, FiX as X } from "react-icons/fi";
import { notifications } from "../../data/social";
import ProfileAvatar from "./ProfileAvatar";
import Navbar from "../Navbar";
import "../../pages/Profile.css";

export default function Header({ profile }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);

  return (
    <header className="sentix-header">
      <button className="brand" type="button" onClick={() => navigate("/home")}>
        <span className="brand-mark">
          <Film size={18} />
        </span>
        <span>Sentix</span>
      </button>

      <Navbar />

      <div className="header-actions">
        <div className="notification-wrap">
          <button
            className="icon-button"
            type="button"
            onClick={() => setOpen((value) => !value)}
            aria-label="Notifications"
          >
            <Bell size={18} />
            <span className="notify-dot" />
          </button>
          {open && (
            <div className="notification-panel">
              <div className="panel-title">
                <strong>Notifications</strong>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  aria-label="Close notifications"
                >
                  <X size={15} />
                </button>
              </div>
              {notifications.map((item) => (
                <div
                  className={`notification-item ${item.unread ? "unread" : ""}`}
                  key={item.id}
                >
                  <p>{item.text}</p>
                  <span>{item.time}</span>
                </div>
              ))}
            </div>
          )}
        </div>
        <button
          type="button"
          className={`header-avatar-btn ${pathname === "/profile" ? "active" : ""}`}
          onClick={() => navigate("/profile")}
          aria-label="Open profile settings"
        >
          <ProfileAvatar
            username={profile?.username}
            firstName={profile?.firstName}
            lastName={profile?.lastName}
            avatarUrl={profile?.avatarUrl}
            size="md"
          />
        </button>
      </div>
    </header>
  );
}
