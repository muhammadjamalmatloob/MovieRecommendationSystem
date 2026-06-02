import { useState } from "react";
import { FiBell as Bell, FiFilm as Film, FiX as X } from "react-icons/fi";
import { notifications } from "../../data/social";
import ProfileAvatar from "./ProfileAvatar";
import "../../pages/Profile.css";

export default function Header({ page, setPage, profile }) {
  const [open, setOpen] = useState(false);

  return (
    <header className="sentix-header">
      <button className="brand" type="button" onClick={() => setPage("home")}>
        <span className="brand-mark">
          <Film size={18} />
        </span>
        <span>Sentix</span>
      </button>

      <nav className="main-nav" aria-label="Primary navigation">
        {[
          ["home", "Home"],
          ["friends", "Friends"],
          ["watchlist", "My Watchlist"],
        ].map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={
              page === id || (id === "home" && page === "movie") ? "active" : ""
            }
            onClick={() => setPage(id)}
          >
            {label}
          </button>
        ))}
      </nav>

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
          className={`header-avatar-btn ${page === "profile" ? "active" : ""}`}
          onClick={() => setPage("profile")}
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
