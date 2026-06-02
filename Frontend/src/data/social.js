export const friends = [
  {
    id: 1,
    name: "Hassan Raza",
    handle: "@hassanraza",
    avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=200&q=80",
    recommended: [1, 6, 10],
  },
  {
    id: 2,
    name: "Umer Hashmi",
    handle: "@umerhashmi",
    avatar: "https://images.unsplash.com/photo-1542909168-82c3e7fdca5c?w=200&q=80",
    recommended: [2, 5],
  },
  {
    id: 3,
    name: "Alex Chen",
    handle: "@alexchen",
    avatar: "https://images.unsplash.com/photo-1521146764736-56c929d59c83?w=200&q=80",
    recommended: [3, 8, 9],
  },
  {
    id: 4,
    name: "Sarah Mitchell",
    handle: "@sarahm",
    avatar: "https://images.unsplash.com/photo-1590702841774-45166f031529?w=200&q=80",
    recommended: [4, 7],
  },
];

export const sentRequests = [
  { id: 11, name: "Maya Patel", handle: "@mayap", status: "Waiting for response" },
  { id: 12, name: "Daniel Reeve", handle: "@danreeve", status: "Sent yesterday" },
];

export const friendRequests = [
  { id: 21, name: "Kenji Watanabe", handle: "@kenjilm", mutuals: 4 },
  { id: 22, name: "Lena Kovacs", handle: "@lenakovacs", mutuals: 2 },
  { id: 23, name: "Omar Faruk", handle: "@omarfaruk", mutuals: 6 },
];

export const notifications = [
  { id: 1, text: "Hassan Raza recommended Echoes of the Void to you.", time: "2m ago", unread: true },
  { id: 2, text: "Umer Hashmi recommended The Last Algorithm to you.", time: "15m ago", unread: true },
  { id: 3, text: "Alex Chen sent you a friend request.", time: "1h ago", unread: false },
  { id: 4, text: "Sarah Mitchell recommended The Silence Between to you.", time: "3h ago", unread: false },
];
