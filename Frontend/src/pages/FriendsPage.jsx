import { useState } from "react";
import { FiUserCheck as UserCheck, FiUserPlus as UserPlus, FiUsers as Users, FiSearch as Search } from "react-icons/fi";
import { friendRequests, friends, sentRequests } from "../data/social";

export default function FriendsPage({ onSelect }) {
  const [tab, setTab] = useState("friends");
  const [accepted, setAccepted] = useState([]);
  const [ignored, setIgnored] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    // Handle specific searching trigger or filtering here if needed
    console.log("Searching for friend:", searchQuery);
  };

  return (
    <main className="page-shell friends-page">
      <div className="view-tabs">
        <div>
          <h1>Friends</h1>
          
          {/* Replaced description text with constrained Search Box */}
          <form onSubmit={handleSearchSubmit} className="search-bar search-bar--friends">
            <Search size={18} className="text-muted" />
            <input
              type="text"
              placeholder="Search people and send network requests..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            {searchQuery && (
              <button type="button" onClick={() => setSearchQuery("")} style={{ color: "var(--text-muted)" }}>
                ×
              </button>
            )}
          </form>
        </div>
      </div>

      <div className="friend-tabs">
        {[
          ["friends", "All friends", friends.length],
          ["sent", "Requested", sentRequests.length],
          ["requests", "Requests", friendRequests.length - ignored.length],
        ].map(([id, label, count]) => (
          <button key={id} type="button" className={tab === id ? "active" : ""} onClick={() => setTab(id)}>
            {label}
            <span>{count}</span>
          </button>
        ))}
      </div>

      {tab === "friends" && (
        <div className="friends-row-layout">
          {friends
            .filter((f) => f.name.toLowerCase().includes(searchQuery.toLowerCase()))
            .map((friend) => (
              <article className="social-profile-row" key={friend.id}>
                <div className="profile-identity-block">
                  <img src={friend.avatar || "https://i.pravatar.cc/150"} alt={friend.name} className="social-avatar" />
                  <div className="profile-text-meta">
                    <h2>{friend.name}</h2>
                    <p>{friend.handle} • <span className="mutual-count-highlight">{friend.mutuals || 0} mutual friends</span></p>
                  </div>
                </div>
                <div className="profile-row-status">
                  <span className="status-badge connected">
                    <UserCheck size={14} /> Friends
                  </span>
                </div>
              </article>
            ))}
        </div>
      )}

      {tab === "sent" && (
        <div className="friends-row-layout">
          {sentRequests
            .filter((r) => r.name.toLowerCase().includes(searchQuery.toLowerCase()))
            .map((request) => (
              <article className="social-profile-row" key={request.id}>
                <div className="profile-identity-block">
                  <div className="social-avatar icon-fallback-avatar">
                    <Users size={18} />
                  </div>
                  <div className="profile-text-meta">
                    <h2>{request.name}</h2>
                    <p>{request.handle}</p>
                  </div>
                </div>
                <div className="profile-row-status">
                  <span className="status-badge pending">{request.status || "Pending"}</span>
                </div>
              </article>
            ))}
        </div>
      )}

      {tab === "requests" && (
        <div className="friends-row-layout">
          {friendRequests
            .filter((request) => !ignored.includes(request.id))
            .filter((request) => request.name.toLowerCase().includes(searchQuery.toLowerCase()))
            .map((request) => (
              <article className="social-profile-row" key={request.id}>
                <div className="profile-identity-block">
                  <img src={request.avatar || "https://i.pravatar.cc/150"} alt={request.name} className="social-avatar" />
                  <div className="profile-text-meta">
                    <h2>{request.name}</h2>
                    <p>{request.handle} • <span className="mutual-count-highlight">{request.mutuals || 0} mutual friends</span></p>
                  </div>
                </div>
                
                {accepted.includes(request.id) ? (
                  <div className="profile-row-status">
                    <span className="status-badge connected">Connected</span>
                  </div>
                ) : (
                  <div className="social-row-actions">
                    <button 
                      type="button" 
                      className="action-accept-btn"
                      onClick={() => setAccepted((items) => [...items, request.id])}
                    >
                      Accept
                    </button>
                    <button 
                      type="button" 
                      className="action-ignore-btn"
                      onClick={() => setIgnored((items) => [...items, request.id])}
                    >
                      Ignore
                    </button>
                  </div>
                )}
              </article>
            ))}
        </div>
      )}
    </main>
  );
}