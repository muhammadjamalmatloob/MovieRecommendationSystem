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
  getFriendSuggestions,
  searchUsers,
} from "../services/friendsService";
import { avatarUrlFromName } from "../components/Sentix/AvatarPickerGrid";

const FALLBACK_AVATAR = (uid) => `https://i.pravatar.cc/150?img=${(uid || 0) % 70}`;

export default function FriendsPage() {
  const [tab, setTab] = useState("friends");
  const [friends, setFriends] = useState([]);
  const [incoming, setIncoming] = useState([]);
  const [outgoing, setOutgoing] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [suggestionsLoading, setSuggestionsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [busyId, setBusyId] = useState(null);

  // Find People tab state
  const [findQuery, setFindQuery] = useState("");
  const [findResults, setFindResults] = useState([]);
  const [findLoading, setFindLoading] = useState(false);

  useEffect(() => {
    if (tab !== "find") {
      setFindResults([]);
      return;
    }
    if (!findQuery.trim()) {
      setFindResults([]);
      return;
    }
    setFindLoading(true);
    const handle = setTimeout(() => {
      searchUsers(findQuery.trim())
        .then((list) => {
          // Hide users that are already friends, requested, or have a pending
          // incoming request from us (so the user doesn't see themselves or
          // existing relationships as "add" candidates).
          const existing = new Set([
            ...friends.map((f) => f.id),
            ...incoming.map((r) => r.requester_id),
            ...outgoing.map((r) => r.target_id),
          ]);
          // hydrate_users returns [{user: {...}, mutual_friends, score}]
          // Unwrap the nested user object and merge mutual_friends data
          const unwrapped = (list || []).map((item) => {
            if (item.user) {
              return {
                ...item.user,
                name: item.user.first_name && item.user.second_name
                  ? `${item.user.first_name} ${item.user.second_name}`.trim()
                  : item.user.first_name || item.user.second_name || item.user.username,
                mutual_friends: item.mutual_friends || [],
                mutual_friends_count: item.mutual_friends ? item.mutual_friends.length : 0,
              };
            }
            return item;
          });
          setFindResults(unwrapped.filter((u) => !existing.has(u.id)));
        })
        .catch(() => setFindResults([]))
        .finally(() => setFindLoading(false));
    }, 350);
    return () => clearTimeout(handle);
  }, [tab, findQuery, friends, incoming, outgoing]);

  const reloadAll = async () => {
    setLoading(true);
    setSuggestionsLoading(true);
    setError(null);
    try {
      const [f, i, o, s] = await Promise.all([
        getMyFriends().catch(() => ({ friends: [] })),
        getIncomingRequests().catch(() => ({ incoming_requests: [] })),
        getOutgoingRequests().catch(() => ({ outgoing_requests: [] })),
        getFriendSuggestions().catch(() => []),
      ]);
      setFriends((f && f.friends) || []);
      setIncoming((i && i.incoming_requests) || []);
      setOutgoing((o && o.outgoing_requests) || []);
      setSuggestions(
        (s || []).map((item) => ({
          ...item.user,
          mutual_friends: item.mutual_friends || [],
          mutual_friends_count: item.mutual_friends ? item.mutual_friends.length : 0,
        }))
      );
    } catch (e) {
      setError(e.message || "Failed to load friends data.");
    } finally {
      setLoading(false);
      setSuggestionsLoading(false);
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
      <div className="friends-page-layout">
        {/* Left Column: Main Friends Content */}
        <div className="friends-main-column">
          <div className="view-tabs">
            <div>
              <h1>{tab === "find" ? "Find Friends" : "Friends"}</h1>
              {tab !== "find" && (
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
              )}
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
              ["find", "Find people", 0],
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
                          <img src={avatarUrlFromName(friend.profile) || FALLBACK_AVATAR(friend.id)} alt={friend.name} className="social-avatar" />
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
                          <img src={avatarUrlFromName(request.profile) || FALLBACK_AVATAR(request.target_id)} alt={request.name} className="social-avatar" />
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

              {tab === "find" && (
                <div className="friends-row-layout">
                  <div className="search-bar search-bar--friends" style={{ marginBottom: "1rem" }}>
                    <Search size={18} className="text-muted" />
                    <input
                      type="text"
                      placeholder="Search users by username or name..."
                      value={findQuery}
                      onChange={(e) => setFindQuery(e.target.value)}
                    />
                    {findQuery && (
                      <button type="button" onClick={() => setFindQuery("")} style={{ color: "var(--text-muted)" }}>
                        ×
                      </button>
                    )}
                  </div>
                  {findLoading ? (
                    <p style={{ color: "var(--text-muted)" }}>Searching…</p>
                  ) : !findQuery.trim() ? (
                    <p style={{ color: "var(--text-muted)" }}>Type a username or name to find people on Sentix.</p>
                  ) : findResults.length === 0 ? (
                    <p style={{ color: "var(--text-muted)" }}>No matching users found.</p>
                  ) : (
                    findResults.map((u) => (
                      <article className="social-profile-row" key={u.id}>
                        <div className="profile-identity-block">
                          <img
                            src={avatarUrlFromName(u.profile) || FALLBACK_AVATAR(u.id)}
                            alt={u.name || u.username}
                            className="social-avatar"
                          />
                          <div className="profile-text-meta">
                            <h2>{u.name || u.username}</h2>
                            <p>{u.username} {u.mutual_friends_count > 0 && (<>• <span className="mutual-count-highlight">{u.mutual_friends_count} mutual friends</span></>)}</p>
                          </div>
                        </div>
                        <div className="profile-row-status">
                          <button
                            type="button"
                            className="action-accept-btn"
                            disabled={busyId === u.id}
                            onClick={async () => {
                              setBusyId(u.id);
                              try {
                                await sendFriendRequest(u.id);
                                await reloadAll();
                              } catch (e) {
                                setError(e.message);
                              } finally {
                                setBusyId(null);
                              }
                            }}
                            style={{ marginLeft: "0.5rem" }}
                          >
                            {busyId === u.id ? "..." : "Add"}
                          </button>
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
                          <img src={avatarUrlFromName(request.profile) || FALLBACK_AVATAR(request.requester_id)} alt={request.name} className="social-avatar" />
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
        </div>

        {/* Right Column: Recommended Friends Sidebar */}
        <aside className="friends-sidebar-column">
          <h3>People you may know</h3>
          {suggestionsLoading ? (
            <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>Finding suggestions...</p>
          ) : suggestions.length === 0 ? (
            <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>No suggestions available right now.</p>
          ) : (
            <div className="suggestions-list">
              {suggestions.map((user) => (
                <div className="suggestion-card" key={user.id}>
                  <div className="suggestion-info">
                    <img 
                      src={avatarUrlFromName(user.profile) || FALLBACK_AVATAR(user.id)} 
                      alt={user.name || user.username} 
                    />
                    <div className="suggestion-text">
                      <strong>{user.name || user.username}</strong>
                      {user.mutual_friends_count > 0 ? (
                        <span>{user.mutual_friends_count} mutual friends</span>
                      ) : (
                        <span>{user.username}</span>
                      )}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="action-accept-btn"
                    disabled={busyId === user.id}
                    onClick={async () => {
                      setBusyId(user.id);
                      try {
                        await sendFriendRequest(user.id);
                        await reloadAll();
                      } catch (e) {
                        setError(e.message);
                      } finally {
                        setBusyId(null);
                      }
                    }}
                  >
                    {busyId === user.id ? "..." : "Add"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </aside>
      </div>
    </main>
  );
}
