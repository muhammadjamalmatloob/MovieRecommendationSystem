import { useState, useEffect } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { FiBell as Bell, FiFilm as Film, FiX as X, FiLoader as Loader } from "react-icons/fi";
import ProfileAvatar from "./ProfileAvatar";
import Navbar from "../Navbar";
import { getIncomingRequests } from "../../services/friendsService";
import { getMyRecommendations } from "../../services/recommendationService";
import "../../pages/Profile.css";

function timeAgo(dateString) {
  if (!dateString) return "";
  const date = new Date(dateString);
  const seconds = Math.floor((new Date() - date) / 1000);
  if (seconds < 60) return `${Math.max(1, seconds)}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

export default function Header({ profile }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open) return;
    
    let isMounted = true;
    setLoading(true);

    Promise.all([
      getIncomingRequests().catch(() => ({ incoming_requests: [] })),
      getMyRecommendations().catch(() => ({ recommendations_received: [] }))
    ]).then(([friendsRes, recsRes]) => {
      if (!isMounted) return;

      const friendReqs = (friendsRes.incoming_requests || []).map(req => ({
        id: `fr_${req.requester_id}`,
        type: "friend_request",
        text: `${req.name || req.username} sent you a friend request.`,
        timestamp: req.timestamp,
        date: new Date(req.timestamp),
        link: "/friends"
      }));

      const recs = (recsRes.recommendations_received || []).map(rec => ({
        id: `rec_${rec.movie.id}_${rec.sender.id}`,
        type: "recommendation",
        text: `${rec.sender.name || rec.sender.username} recommended ${rec.movie.title} to you.`,
        timestamp: rec.recommended_at,
        date: new Date(rec.recommended_at),
        link: `/movie/${rec.movie.id}`
      }));

      const combined = [...friendReqs, ...recs].sort((a, b) => b.date - a.date);
      setNotifications(combined);
      setLoading(false);
    });

    return () => { isMounted = false; };
  }, [open]);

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
            {/* Show dot if we have some assumed unread, for now just show if we have data or mock unread */}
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
              
              <div className="notification-list">
                {loading ? (
                  <div className="notification-loading">
                    <Loader size={16} className="spin" /> Loading...
                  </div>
                ) : notifications.length === 0 ? (
                  <div className="notification-empty">
                    No new notifications
                  </div>
                ) : (
                  notifications.map((item) => (
                    <div
                      className="notification-item"
                      key={item.id}
                      onClick={() => {
                        setOpen(false);
                        navigate(item.link);
                      }}
                      style={{ cursor: "pointer" }}
                    >
                      <p>{item.text}</p>
                      <span>{timeAgo(item.timestamp)}</span>
                    </div>
                  ))
                )}
              </div>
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
