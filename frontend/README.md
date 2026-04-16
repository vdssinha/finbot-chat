# Frontend — Architecture & Code Guide

The frontend is a Next.js 15 application that provides a chat interface for FinBot and an admin panel for user/document management. It communicates with the Python backend over a REST API and enforces role visibility in the UI (though real access control is enforced server-side).

## Technology choices

| Technology | Why |
|-----------|-----|
| **Next.js 15 (App Router)** | File-based routing, React Server Components support, built-in TypeScript |
| **React 19** | Concurrent features, improved `useTransition` and form handling |
| **TypeScript** | Catches type mismatches between the API layer and component props at build time |
| **Tailwind CSS 3** | Utility classes keep styling co-located with markup; no context switching to CSS files |
| **lucide-react** | Consistent, lightweight icon set with tree-shaking |
| **react-markdown** | Renders the LLM's Markdown-formatted answers safely as HTML |

## Directory structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx          — root HTML shell, loads Inter font
│   │   ├── page.tsx            — redirect: token present → /chat, absent → /login
│   │   ├── globals.css         — Tailwind directives + custom utilities
│   │   ├── login/
│   │   │   └── page.tsx        — authentication screen
│   │   ├── chat/
│   │   │   └── page.tsx        — main Q&A interface
│   │   └── admin/
│   │       └── page.tsx        — user and document management (c_level only)
│   ├── components/
│   │   ├── Sidebar.tsx         — navigation, user info, collections display
│   │   └── ChatMessage.tsx     — renders one message (user bubble or bot card)
│   ├── lib/
│   │   └── api.ts              — typed fetch wrapper for all backend endpoints
│   └── types/
│       └── index.ts            — shared TypeScript interfaces
├── tailwind.config.ts          — brand color (#7C3AED), sidebar color (#0F1117)
├── next.config.ts              — Next.js configuration
├── tsconfig.json               — TypeScript compiler options
└── .env.local.example          — environment variable template
```

---

## `src/types/index.ts` — shared type definitions

All interfaces used across the application live here. Keeping them in one file means that when the backend response shape changes, there is a single place to update.

```typescript
interface User {
  username: string;
  role: Role;                          // "employee" | "finance" | "engineering" | "marketing" | "hr" | "c_level"
  accessible_collections: Collection[];
}

interface QueryResponse {
  answer: string;
  sources: Source[];
  route: string | null;
  collections_searched: string[] | null;
  guardrail_triggered: boolean;
  guardrail_type: string | null;       // "prompt_injection" | "rbac" | "off_topic" | ...
  output_warnings: string[];
}

interface Message {
  id: string;
  type: "user" | "bot";
  content: string;
  response?: QueryResponse;            // only present on bot messages
  timestamp: Date;
}
```

`Message` carries an optional `response` field so that `ChatMessage` can access routing metadata and sources without drilling them through separate props.

---

## `src/lib/api.ts` — typed API client

A thin wrapper around `fetch` that adds the Bearer token from `localStorage`, handles `204 No Content` responses, and throws typed errors from the `detail` field that FastAPI returns on failures.

```typescript
async function request<T>(path: string, init?: RequestInit): Promise<T>
```

All API calls are grouped under a single `api` export:

```typescript
api.login(username, password)         // POST /auth/login
api.me()                              // GET  /auth/me
api.query(query)                      // POST /query
api.admin.listUsers()                 // GET  /admin/users
api.admin.createUser(...)             // POST /admin/users
api.admin.deleteUser(username)        // DELETE /admin/users/:username
api.admin.listDocuments()             // GET  /admin/documents
api.admin.deleteDocument(dir, file)   // DELETE /admin/documents/:dir/:file
api.admin.triggerIngest()             // POST /admin/ingest
```

The `NEXT_PUBLIC_API_URL` environment variable sets the base URL (defaults to `http://localhost:8000`), so the same build can point at different backend instances.

---

## `src/app/globals.css` — global styles

Three things are defined here beyond the standard Tailwind directives:

- **Inter font** loaded via Google Fonts CSS `@import`
- **`scrollbar-thin`** utility class — applies a slim scrollbar style to the chat message list so the scrollbar does not dominate the layout
- **`prose-finbot`** — overrides Tailwind Typography's default `prose` styles to match the app's text sizing and link colours inside bot message cards

---

## `src/app/layout.tsx` — root layout

Sets the `<html lang="en">` shell and wraps all pages in the Inter font class. No global state providers are needed here because all state is managed per-page using React hooks.

---

## `src/app/page.tsx` — root redirect

A minimal client component that reads `finbot_token` from `localStorage` and immediately calls `router.replace()`. It renders `null` while redirecting so there is no flash of empty content.

---

## `src/app/login/page.tsx` — login screen

**Layout:** Two-column split on desktop (dark brand panel on the left, form on the right). On mobile the left panel is hidden and only the form is shown.

**Demo account chips:** The `DEMO_ACCOUNTS` array defines the 5 demo users with their role-specific badge colours. Clicking a chip calls `fillDemo()` which sets the form state — the user still presses "Sign in" so the token flow is exercised. This is intentional: one-click login would skip the token storage logic.

**Auth flow:**
1. `POST /auth/login` returns `{token, user}`
2. Both are written to `localStorage` (`finbot_token`, `finbot_user`)
3. Router pushes to `/chat`

The `finbot_user` cache means the chat page can render the sidebar immediately without waiting for a `/auth/me` round-trip. It then validates against the server in the background and removes the token if the session has expired.

---

## `src/app/chat/page.tsx` — chat interface

This is the core page. State managed:

| State | Type | Purpose |
|-------|------|---------|
| `user` | `User \| null` | Current authenticated user |
| `messages` | `Message[]` | Full conversation history |
| `input` | `string` | Textarea value |
| `loading` | `boolean` | Blocks double-sends, shows typing indicator |

**Auth guard:** `useEffect` on mount reads the token and calls `api.me()`. If the token is missing or rejected, it clears storage and redirects to `/login`. The `finbot_user` cache is read first to avoid a blank sidebar flash.

**Send flow:**
1. `input` is trimmed and validated
2. A user `Message` is appended to `messages` immediately (optimistic update)
3. `api.query()` is called; on response a bot `Message` is created from `QueryResponse`
4. Errors (network failures, API errors) are caught and shown as a bot message with the error text

**Auto-scroll:** A `useEffect` watching `[messages, loading]` calls `bottomRef.current?.scrollIntoView()`. This fires on new messages and when the typing indicator appears/disappears.

**Textarea auto-resize:** The `onInput` handler sets `height: auto` then immediately sets `height` to `scrollHeight`. This gives a growing textarea up to `max-h-40` (160px) before scrolling internally.

**Suggestion chips:** Shown only when `messages.length === 0`. Clicking a chip calls `send()` directly — no intermediate state update needed.

**Typing indicator:** Three `animate-bounce` dots with staggered `animationDelay` values (0s, 0.15s, 0.30s) render while `loading` is true.

---

## `src/app/admin/page.tsx` — admin panel

Accessible only to `c_level` users. A second auth check runs on mount: if the resolved role is not `c_level`, the user is pushed to `/chat`.

**Tabs:** `users` and `documents` — toggled via local state. No routing change is needed since this is a single-page admin tool.

**Toast notifications:** A `Toast[]` state array accumulates success/error messages. Each toast has a UUID and is auto-removed after 4 seconds via `setTimeout`. They render in a fixed `top-4 right-4` stack so they don't affect document layout.

**Users tab:**
- Fetches `GET /admin/users` on mount
- "New User" button toggles an inline form (username, password, role dropdown)
- Creating a user calls `POST /admin/users` and re-fetches the list on success
- Delete calls `DELETE /admin/users/:username`; the current user's own row has the delete button disabled to prevent self-lockout

**Documents tab:**
- Fetches `GET /admin/documents` on mount (returns file metadata from `data/` directory)
- "Refresh" re-fetches without page reload
- "Re-ingest All" calls `POST /admin/ingest` which returns `202 Accepted` immediately; ingestion runs as a background task on the server
- Delete removes the physical file from `data/` on the server

---

## `src/components/Sidebar.tsx` — navigation sidebar

A sticky `<aside>` that occupies the full left column. Three sections:

1. **Logo bar** — FinBot wordmark with brand icon
2. **Nav links** — `Chat` always visible; `Admin` link is conditionally rendered only when `user.role === "c_level"`. This uses `usePathname()` to apply the active link style.
3. **User info panel** — role-coloured avatar with initials, username, role label, and a tag list of `accessible_collections`. The logout button clears both localStorage entries and redirects.

The `ROLE_COLORS` map provides a distinct background colour per role (`hr` → rose, `finance` → emerald, `engineering` → blue, etc.) so users can visually confirm which account they are using.

---

## `src/components/ChatMessage.tsx` — message renderer

Handles three distinct render cases:

**1. User message** — right-aligned purple bubble, `User` icon on the right.

**2. Guardrail-blocked bot message** — detected when `response.guardrail_triggered && response.guardrail_type !== "output"`. Renders a coloured alert card (red for injection/rate-limit, amber for off-topic, slate for RBAC) with an appropriate icon. RBAC blocks use a `Lock` icon instead of `AlertTriangle` to visually distinguish access denial from safety rejection.

**3. Normal bot message** — a white card with:
- **Route badge** — colour-coded pill showing which semantic route was used (`finance` → emerald, `engineering` → blue, `marketing` → amber, `hr_general` → rose, etc.)
- **Collection tags** — show which collections were searched
- **Output warnings** — amber inline banners for citation or grounding warnings
- **Answer** — rendered through `ReactMarkdown` so the LLM's Markdown (bullet lists, bold text, inline code) displays correctly
- **Sources** — a row of document cards showing filename and page number, each with a `FileText` icon

`GUARDRAIL_META` maps each `guardrail_type` string to a human-readable label and colour scheme, keeping the render logic clean.

---

## `tailwind.config.ts` — design tokens

Two custom colours extend the default Tailwind palette:

```typescript
brand: {
  DEFAULT: "#7C3AED",  // purple-600 — buttons, active states, bot avatar
  dark:    "#6D28D9",  // purple-700 — hover states
},
sidebar: "#0F1117",    // near-black — sidebar background
```

These are used throughout via `bg-brand`, `text-brand`, `hover:bg-brand-dark`, and `bg-sidebar`. Using named tokens means a colour change only requires editing this file.

---

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend API base URL |

Copy `.env.local.example` to `.env.local` to override.

## Prerequisites

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| Node.js | 18.18.0 | 20 LTS or 22 LTS |
| npm | 9.0.0 | bundled with Node.js 20/22 |

Next.js 15 hard-requires Node.js ≥ 18.18.0. Older versions will fail at build time. Check your version with `node -v`.

## npm dependencies

**Runtime (`dependencies`):**

| Package | Version | Purpose |
|---------|---------|---------|
| `next` | ^15.3 | App Router, React Server Components, file-based routing |
| `react` | ^19.0 | UI rendering with concurrent features |
| `react-dom` | ^19.0 | DOM renderer for React 19 |
| `lucide-react` | ^0.511 | Icon set — tree-shakeable, consistent stroke weight |
| `react-markdown` | ^9.0 | Renders LLM Markdown output safely as HTML |

**Development (`devDependencies`):**

| Package | Version | Purpose |
|---------|---------|---------|
| `typescript` | ^5.0 | Static typing across components and API layer |
| `tailwindcss` | ^3.4 | Utility-first CSS — no separate stylesheet files |
| `postcss` | ^8.4 | Required by Tailwind for CSS processing |
| `autoprefixer` | ^10.4 | Adds vendor prefixes for cross-browser support |
| `@types/node` | ^22.0 | Node.js type definitions for Next.js config files |
| `@types/react` | ^19.0 | React 19 type definitions |
| `@types/react-dom` | ^19.0 | React DOM type definitions |

## Running locally

```bash
npm install
npm run dev      # development server at http://localhost:3000
npm run build    # production build (type-checks + optimises)
npm run lint     # ESLint check
```
