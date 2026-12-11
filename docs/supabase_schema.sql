-- ResumeAI: tables for user accounts and saved work.
-- Run once in Supabase: SQL Editor -> New query -> paste -> Run.

create table if not exists public.app_users (
    email         text primary key,
    name          text not null,
    password_hash text not null,          -- salted scrypt hash, never the password
    created_at    timestamptz default now(),
    last_login    timestamptz
);

create table if not exists public.workspaces (
    user_key   text primary key,          -- "password:<email>" or "google:<email>"
    data       jsonb not null default '{}'::jsonb,
    updated_at timestamptz default now()
);

-- Lock both tables: with Row Level Security on and no policies, the public
-- (publishable/anon) key can read nothing. Only the app's server-side
-- secret key can reach them.
alter table public.app_users  enable row level security;
alter table public.workspaces enable row level security;
