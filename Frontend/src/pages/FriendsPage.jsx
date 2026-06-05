import { useEffect, useState } from "react";
import { FiUserCheck as UserCheck, FiUserPlus as UserPlus, FiUsers as Users, FiSearch as Search } from "react-icons/fi";
import {
  getMyFriends,
  getIncomingRequests,
  getOutgoingRequests,
  acceptFriendRequest,
  rejectFriendRequest,
  sendFriendRequest,
  unfriend,
} from "../services/friendsService";

const FALLBACK_AVATAR = (uid) => `https://i.pravatar.cc/150?img=${(uid || 0) % 70}`;

export default function FriendsPage() {
  const [tab, setTab] = useState("friends");
  const [friends, setFriends] = useState([]);
  const [incoming, setIncoming] = useState([]);
  const [outgoing, setOutgoing] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [busyId, setBusyId] = useState(null);

  const reloadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [f, i, o] = await Promise.all([
        getMyFriends(),
        getIncomingRequests(),
        getOutgoingRequests(),
      ]);
      setFriends((f && f.friends) || []);
      setIncoming((i && i.incoming_requests) || []);
      setOutgoing((o && o.outgoing_requests) || []);
    } catch (e) {
      setError(e.message || "Failed to load friends.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    reloadAll();
  }, []);

  const handleAccept = async (requesterId) => {
    setBusyId(requesterId);
    try {
      await acceptFriendRequest(requesterId);
      await reloadAll();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleReject = async (requesterId) => {
    setBusyId(requesterId);
    try {
      await rejectFriendRequest(requesterId);
      setIncoming((items) => items.filter((r) => r.requester_id !== requesterId));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleUnfriend = async (friendId) => {
    if (!window.confirm("Remove this friend?")) return;
    setBusyId(friendId);
    try {
      await unfriend(friendId);
      setFriends((items) => items.filter((f) => f.id !== friendId));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyId(null);
    }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    const match = searchQuery.trim().match(/^\d+$/);
    if (!match) {
      setError("Enter a numeric user ID to send a friend request.");
      return;
    }
    const targetId = Number(searchQuery);
    setBusyId(targetId);
    try {
      await sendFriendRequest(targetId);
      await reloadAll();
      setSearchQuery("");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyId(null);
    }
  };

  const filteredFriends = friends.filter((f) =>
    (f.name || "").toLowerCase().includes(searchQuery.toLowerCase()) ||
    (f.username || "").toLowerCase().includes(searchQuery.toLowerCase())
  );
  const filteredIncoming = incoming.filter((r) =>
    (r.name || "").toLowerCase().includes(searchQuery.toLowerCase()) ||
    (r.username || "").toLowerCase().includes(searchQuery.toLowerCase())
  );
  const filteredOutgoing = outgoing.filter((r) =>
    (r.name || "").toLowerCase().includes(searchQuery.toLowerCase()) ||
    (r.username || "").toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <main className="page-shell friends-page">
      <div className="view-tabs">
        <div>
          <h1>Friends</h1>
          <form onSubmit={handleSend} className="search-bar search-bar--friends">
            <Search size={18} className="text-muted" />
            <input
              type="text"
              placeholder="Search or send a request to a user ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            {searchQuery && (
              <button type="button" onClick={() => setSearchQuery("")} style={{ color: "var(--text-muted)" }}>
                ×
              </button>
            )}
          </form>
          {error && (
            <p style={{ color: "var(--danger, #ef4444)", fontSize: "0.85rem", marginTop: "0.25rem" }}>
              {error}
            </p>
          )}
        </div>
      </div>

      <div className="friend-tabs">
        {[
          ["friends", "All friends", friends.length],
          ["sent", "Requested", outgoing.length],
          ["requests", "Requests", incoming.length],
        ].map(([id, label, count]) => (
          <button key={id} type="button" className={tab === id ? "active" : ""} onClick={() => setTab(id)}>
            {label}
            <span>{count}</span>
          </button>
        ))}
      </div>

      {loading ? (
        <p style={{ padding: "1rem", color: "var(--text-muted)" }}>Loading…</p>
      ) : (
        <>
          {tab === "friends" && (
            <div className="friends-row-layout">
              {filteredFriends.length === 0 ? (
                <p style={{ color: "var(--text-muted)" }}>No friends yet.</p>
              ) : (
                filteredFriends.map((friend) => (
                  <article className="social-profile-row" key={friend.id}>
                    <div className="profile-identity-block">
                      <img src={FALLBACK_AVATAR(friend.id)} alt={friend.name} className="social-avatar" />
                      <div className="profile-text-meta">
                        <h2>{friend.name || friend.username}</h2>
                        <p>{friend.username} • <span className="mutual-count-highlight">{friend.mutual_friends_count || 0} mutual friends</span></p>
                      </div>
                    </div>
                    <div className="profile-row-status">
                      <span className="status-badge connected">
                        <UserCheck size={14} /> Friends
                      </span>
                      <button
                        type="button"
                        className="action-ignore-btn"
                        disabled={busyId === friend.id}
                        onClick={() => handleUnfriend(friend.id)}
                        style={{ marginLeft: "0.5rem" }}
                      >
                        {busyId === friend.id ? "..." : "Unfriend"}
                      </button>
                    </div>
                  </article>
                ))
              )}
            </div>
          )}

          {tab === "sent" && (
            <div className="friends-row-layout">
              {filteredOutgoing.length === 0 ? (
                <p style={{ color: "var(--text-muted)" }}>No outgoing requests.</p>
              ) : (
                filteredOutgoing.map((request) => (
                  <article className="social-profile-row" key={request.target_id}>
                    <div className="profile-identity-block">
                      <div className="social-avatar icon-fallback-avatar">
                        <Users size={18} />
                      </div>
                      <div className="profile-text-meta">
                        <h2>{request.name || request.username}</h2>
                        <p>{request.username}</p>
                      </div>
                    </div>
                    <div className="profile-row-status">
                      <span className="status-badge pending">Pending</span>
                    </div>
                  </article>
                ))
              )}
            </div>
          )}

          {tab === "requests" && (
            <div className="friends-row-layout">
              {filteredIncoming.length === 0 ? (
                <p style={{ color: "var(--text-muted)" }}>No incoming requests.</p>
              ) : (
                filteredIncoming.map((request) => (
                  <article className="social-profile-row" key={request.requester_id}>
                    <div className="profile-identity-block">
                      <img src={FALLBACK_AVATAR(request.requester_id)} alt={request.name} className="social-avatar" />
                      <div className="profile-text-meta">
                        <h2>{request.name || request.username}</h2>
                        <p>{request.username} • <span className="mutual-count-highlight">wants to be your friend</span></p>
                      </div>
                    </div>
                    <div className="social-row-actions">
                      <button
                        type="button"
                        className="action-accept-btn"
                        disabled={busyId === request.requester_id}
                        onClick={() => handleAccept(request.requester_id)}
                      >
                        {busyId === request.requester_id ? "..." : "Accept"}
                      </button>
                      <button
                        type="button"
                        className="action-ignore-btn"
                        disabled={busyId === request.requester_id}
                        onClick={() => handleReject(request.requester_id)}
                      >
                        Reject
                      </button>
                    </div>
                  </article>
                ))
              )}
            </div>
          )}
        </>
      )}
    </main>
  );
}
